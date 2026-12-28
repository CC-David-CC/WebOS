#!/usr/bin/env python3
"""One loopback development process: Accounts, signed file grants, Storage and built assets."""
import argparse
import asyncio
from datetime import datetime, timezone
import fcntl
import io
import json
import os
from pathlib import Path
import re
import signal
import socket
import stat
import time
import subprocess
import sys
from importlib.util import module_from_spec, spec_from_file_location
import uuid
from urllib.parse import urlsplit
from aiohttp import web
from app_previews import ACTIVATE, AppPreviews, configured_apps
from signed_postings import SignedPostings
from webos_weather import install as install_weather
from webos_inference import configured as configured_inference
from webos_inference.store import InferenceError
from webos_accounts import AccountsService, Config
from webos_accounts.file_authority import FileAuthority
from webos_storage import UserStore, DEFAULT_ACCOUNT_FOLDERS, FileGateway, initialize_ledger, initialize_transfers
from webos_storage.transfers import Quotas


def load_app(name, slug):
    packaged = Path(__file__).resolve().parent / name
    source = Path(__file__).resolve().parents[1] / 'apps' / slug / 'server'
    folder = packaged if packaged.is_dir() else source
    spec = spec_from_file_location(name, folder / '__init__.py', submodule_search_locations=[str(folder)])
    package = module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)

def gateway_inference():
    """A separate public API is the sole owner of recovery on a shared database."""
    mode = os.environ.get('WEBOS_INFERENCE_ACCOUNTS_ONLY', '0')
    if mode == '0':
        api = configured_inference()
        return api, api
    service = os.environ.get('WEBOS_INFERENCE_PGSERVICE')
    if mode != '1' or not service:
        raise ValueError('Account-only inference requires the existing PostgreSQL service')
    # Account Management and the chat bridges use only the store. Creating a
    # second API lifecycle here could interrupt another process's active jobs.
    from types import SimpleNamespace
    from webos_inference.store import Store
    return SimpleNamespace(store=Store(service)), None


def relay_sessions(accounts):
    if getattr(accounts, 'pg_service', None):
        from webos_accounts.directory import registered_directory
        def active(subject, sid):
            with registered_directory(accounts) as directory:
                return directory.active_session(subject, sid)
        return active
    from remote_desktop_backend.sessions import active_session
    return lambda subject, sid: active_session(accounts, subject, sid)


def monitor_for(origin, accounts):
    value = os.environ.get('WEBOS_REMOTE_DESKTOP_PROFILE')
    if value is None:
        return None, None
    path = Path(value)
    info = path.lstat()
    if not path.is_absolute() or not stat.S_ISREG(info.st_mode) or info.st_mode & 0o022:
        raise ValueError('A protected monitor profile file is required')
    profile = json.loads(path.read_text())
    if set(profile) not in ({'owner', 'command'}, {'owner', 'command', 'workspace'}):
        raise ValueError('Exact monitor profile required')
    load_app('remote_desktop_backend', 'remote-desktop')
    from remote_desktop_backend.relay import OwnerRelay, PATH
    monitor = OwnerRelay(origin, profile['owner'], profile['command'], relay_sessions(accounts),
                         workspace=profile.get('workspace'))
    return PATH, monitor


def ledger_for(directory, accounts, postgres_service=None, compute_service=None):
    billing = os.environ.get('WEBOS_GPU_BILLING', 'legacy')
    if compute_service and (not postgres_service or billing == 'legacy'):
        raise ValueError('A compute credit service requires a PostgreSQL ledger and paid queue')
    if os.environ.get('WEBOS_LEDGER') != '1':
        return None
    if postgres_service:
        from webos_accounts import jose
        from webos_ledger.postgres import PostgresLedgerGateway
        if (directory / 'ledger').exists():
            raise ValueError('Use the SQL gateway volume paired with the migrated ledger')
        if billing != 'legacy' and not compute_service:
            raise ValueError('Configure a separate PostgreSQL compute credit service')
        return PostgresLedgerGateway(postgres_service, accounts.c.origin, jose.thumbprint(accounts.jwk),
                                     transfers=os.environ.get('WEBOS_LEDGER_TRANSFERS') == '1', compute_service=compute_service)
    from webos_ledger import Ledger
    from webos_ledger.gateway import LedgerGateway

    from webos_accounts.directory import registered_directory
    from webos_ledger import LedgerError

    class AccountLedger:
        account_timing = None

        def __init__(self):
            self.ledger = Ledger(directory / 'ledger')
            self.transfers = os.environ.get('WEBOS_LEDGER_TRANSFERS') == '1'
            if self.transfers:
                self.ledger.install_transfers()

        def dispatch(self, principal, request):
            if principal.kind != 'registered':
                raise LedgerError('Sign in to use Ledger.')
            with registered_directory(accounts) as users:
                gateway = LedgerGateway(self.ledger, users.has_subject, users.active_session,
                                        self.account_timing, users.subject_for_username, transfers=self.transfers)
                return gateway.dispatch(principal, request)

    return AccountLedger()


def scheduler_properties(unit, *keys):
    try:
        output = subprocess.check_output(
            ('/usr/bin/systemctl', '--timestamp=utc', 'show', '--property=LoadState',
             *(f'--property={key}' for key in keys), unit),
            text=True, stderr=subprocess.DEVNULL, timeout=1, env={**os.environ, 'LC_ALL': 'C', 'TZ': 'UTC'},
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    properties = dict(line.split('=', 1) for line in output.splitlines() if '=' in line)
    return properties if properties.get('LoadState') == 'loaded' else {}


def schedule_state(properties):
    return {'active': 'scheduled', 'inactive': 'paused'}.get(properties.get('ActiveState'), 'unavailable')


def renewal_schedule(timer):
    return schedule_state(scheduler_properties(timer, 'ActiveState')) if timer else 'scheduled'


def scheduler_time(value):
    if value:
        try:
            return int(datetime.strptime(value, '%a %Y-%m-%d %H:%M:%S UTC')
                       .replace(tzinfo=timezone.utc).timestamp())
        except ValueError:
            pass
    return None


def renewal_status(timer):
    properties = scheduler_properties(timer, 'ActiveState', 'NextElapseUSecRealtime', 'Unit') if timer else {}
    state = schedule_state(properties)
    next_run = scheduler_time(properties.get('NextElapseUSecRealtime')) if state == 'scheduled' else None
    last_run = None
    service = properties.get('Unit', '')
    if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.@-]*\.service', service):
        run = scheduler_properties(service, 'ExecMainExitTimestamp', 'ExecMainStatus', 'Result')
        finished = scheduler_time(run.get('ExecMainExitTimestamp'))
        if finished is not None and run.get('Result'):
            if run.get('ExecMainStatus') == '75':
                outcome = 'retry-needed'
            else:
                outcome = 'completed' if run['Result'] == 'success' else 'failed'
            last_run = {'finishedAt': finished, 'outcome': outcome}
    return {'scheduleState': state, 'nextRun': next_run, 'lastRun': last_run}


def compute_gateway_type(directory, monitor, chat=None, mail=None, management=None, mail_control=None, ledger=None, contracts=None, property_maintenance=None, *, cardboard=None, moodle=None, ai_chat=None, accounting=None, records=None, surveys=None, wiki=None, assets=None, hiring=None, shifts=None, fleet=None, crm=None, helpdesk=None, legal=None, time_tracking=None, invoicing=None, expenses=None, childcare=None, field_service=None, turnover=None, earthcraft=None, town_clerk=None, cap_table=None, point_of_sale=None, inventory=None, posting_delivery=None, accounts=None, previews=None, branch_workspace=None, compute_queue_service=None, inference=None):
    render_enabled = bool(os.environ.get('WEBOS_IMAGE_RENDER_COMMAND'))
    text_enabled = bool(os.environ.get('WEBOS_TEXT_RENDER_COMMAND'))
    monitor_enabled = os.environ.get('WEBOS_GPU_MONITOR') == '1'
    billing = os.environ.get('WEBOS_GPU_BILLING', 'legacy')
    if billing not in ('legacy', 'enabled', 'paused') or (billing != 'legacy' and ledger is None):
        raise ValueError('GPU billing requires enabled or paused mode and an initialized Ledger')
    if compute_queue_service and (billing == 'legacy' or ledger is None):
        raise ValueError('The PostgreSQL compute queue requires bound credit billing')
    if text_enabled and billing == 'legacy':
        raise ValueError('The text worker requires an explicit GPU billing mode')
    # Keep the signed resource explicit even in a Files-only development
    # stack. Absence of the PostgreSQL app migrations must never open a
    # second store or look like an empty project list.
    class ProjectGateway(FileGateway):
        def _dispatch(self, principal, request):
            if request.get('resource') == 'cardboard-studio':
                if cardboard is None:
                    raise web.HTTPServiceUnavailable(text='Cardboard Studio requires PostgreSQL project storage')
                return cardboard(self.store, principal, request)
            return super()._dispatch(principal, request)

    if not (inference or moodle or monitor_enabled or render_enabled or text_enabled or monitor or chat or mail or management or ledger or contracts or property_maintenance or accounting or records or surveys or wiki or assets or hiring or shifts or fleet or crm or helpdesk or legal or time_tracking or invoicing or expenses or childcare or field_service or turnover or earthcraft or town_clerk or cap_table or point_of_sale or inventory or previews or branch_workspace):
        return ProjectGateway
    from webos_compute.jobs import ComputeUnavailable, Jobs, QueueUnavailable
    queue_type = Jobs
    queue_options = {}
    if compute_queue_service:
        from webos_compute.postgres import PostgresJobs
        queue_type = PostgresJobs
        queue_options['service'] = compute_queue_service
    from webos_storage.policy import Denied

    render_image = render_text = None
    if render_enabled:
        load_app('image_studio_backend','image-studio')
        from image_studio_backend.gateway import render_image, validate as validate_image
    if text_enabled:
        from webos_compute.text import render_text, validate as validate_text
    if monitor_enabled:
        load_app('gpu_monitor_backend','gpu-monitor')
        from gpu_monitor_backend.fleet import FleetCache

    class ComputeGateway(ProjectGateway):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            from functools import partial
            from webos_compute.ai_chat import render as render_ai_chat
            self.jobs = queue_type(directory, render_image, text_render=render_text,
                             ledger=ledger.ledger if billing != 'legacy' else None, billing=billing,
                             worker=os.environ.get('WEBOS_IMAGE_WORKER_ID', 'llm-49/nvidia:0'),
                             text_worker=os.environ.get('WEBOS_TEXT_WORKER_ID'), chat_render=partial(render_ai_chat, wordcraft=ai_chat.wordcraft) if ai_chat else None, **queue_options) if (
                                 render_enabled or text_enabled or billing != 'legacy') else None
            self.fleet = FleetCache(self.queue_counts) if monitor_enabled else None

        def queue_counts(self):
            if self.jobs:
                try:
                    counts = self.jobs.counts()
                except QueueUnavailable as exc:
                    raise web.HTTPServiceUnavailable(text=str(exc)) from None
                return {**counts,'workers':{'llm-49':{'nvidia:0':counts}}}
            return {'waiting':0,'running':0,'uncertain':0,'workers':{}}

        def _dispatch(self,principal,request):
            resource = request.get('resource')
            if resource == 'qcodex' and getattr(self, 'qcodex', None) is not None:
                return self.qcodex.dispatch(principal,request)
            if previews and isinstance(resource, str):
                if resource == 'app-previews':
                    return previews.dispatch(principal, request)
                if resource in previews.apps:
                    previews.require(principal, resource)
            if resource in ('fleet', 'fleet-loading-scan') and fleet is not None:
                return fleet(self.store, principal, request)
            if resource == 'crm' and crm is not None:
                return crm(self.store, principal, request)
            if resource == 'help-desk' and helpdesk is not None:
                return helpdesk(self.store, principal, request)
            if resource == 'legal-case-management' and legal is not None:
                return legal(self.store, principal, request)
            if resource == 'time-tracking' and time_tracking is not None:
                operation = request.get('operation')
                if operation in ('payroll-quote', 'payroll-pay'):
                    result = time_tracking(self.store, principal, request, transfers=bool(
                        getattr(ledger, 'party_wallets', False) and getattr(ledger, 'transfers', False)))
                else:
                    result = time_tracking(self.store, principal, request)
                if posting_delivery and operation in ('approve-work', 'payroll-approve', 'payroll-pay', 'payroll-link-expense'):
                    posting_delivery.notify(principal)
                return result
            if resource == 'invoicing' and invoicing is not None:
                result = invoicing(self.store, principal, request)
                if posting_delivery and request['operation'] in ('route-time', 'time-status', 'ledger-route', 'ledger-status'):
                    posting_delivery.notify(principal)
                return result
            if resource == 'expenses' and expenses is not None:
                operation = request.get('operation')
                if isinstance(operation, str) and operation.startswith('reimbursement-'):
                    result = expenses(self.store, principal, request, transfers=bool(
                        getattr(ledger, 'party_wallets', False) and getattr(ledger, 'transfers', False)))
                else:
                    result = expenses(self.store, principal, request)
                if posting_delivery and operation in ('ledger-route', 'ledger-status', 'reimbursement-pay'):
                    posting_delivery.notify(principal)
                return result
            if resource == 'childcare' and childcare is not None:
                return childcare(self.store, principal, request)
            if resource == 'town-clerk' and town_clerk is not None:
                return town_clerk(self.store, principal, request)
            if resource == 'turnover' and turnover is not None:
                return turnover(self.store, principal, request)
            if resource == 'earthcraft' and earthcraft is not None:
                return earthcraft(self.store, principal, request)
            if resource in ('field-service', 'field-service-completion') and field_service is not None:
                return field_service(self.store, principal, request)
            if resource == 'cap-table' and cap_table is not None:
                result = cap_table(self.store, principal, request)
                if posting_delivery and request['operation'] in ('connect-accounting', 'approve-funding', 'reverse-funding', 'funding-history'):
                    posting_delivery.notify(principal)
                return result
            if resource == 'point-of-sale' and point_of_sale is not None:
                result = point_of_sale(self.store, principal, request)
                if posting_delivery and request['operation'] in ('till-connect', 'till-status', 'team-submit'):
                    posting_delivery.notify(principal)
                return result
            if resource == 'inventory' and inventory is not None:
                result = inventory(self.store, principal, request)
                if posting_delivery and request['operation'] in ('stock-connect', 'stock-status', 'team-submit'):
                    posting_delivery.notify(principal)
                return result
            if resource == 'shifts' and shifts is not None:
                return shifts(self.store, principal, request)
            if resource == 'hiring' and hiring is not None:
                return hiring(self.store, principal, request)
            if resource == 'asset-register' and assets is not None:
                return assets(self.store, principal, request)
            if resource == 'workspace-wiki' and wiki is not None:
                return wiki(self.store, principal, request)
            if resource == 'surveys' and surveys is not None:
                return surveys(self.store, principal, request)
            if resource == 'records' and records is not None:
                return records(self.store, principal, request)
            if resource == 'accounting' and accounting is not None:
                return accounting(self.store, principal, request)
            if resource == 'branch-workspace' and branch_workspace is not None:
                return branch_workspace(self.store, principal, request)
            if resource == 'property-management' and property_maintenance is not None:
                return property_maintenance(self.store, principal, request)
            if resource == 'contracts' and contracts is not None:
                return contracts(self.store, principal, request)
            if resource == 'ledger' and ledger is not None:
                from webos_ledger import LedgerError, LedgerUnavailable
                try:
                    return ledger.dispatch(principal, request)
                except LedgerUnavailable as exc:
                    raise web.HTTPServiceUnavailable(text=str(exc)) from None
                except LedgerError as exc:
                    if getattr(exc, 'status', None) == 409:
                        raise web.HTTPConflict(text=str(exc)) from None
                    if getattr(exc, 'status', None) == 422:
                        raise web.HTTPUnprocessableEntity(text=str(exc)) from None
                    raise web.HTTPForbidden(text=str(exc)) from None
            if resource == 'api-inference' and inference is not None:
                from webos_accounts.directory import registered_directory
                if principal.kind != 'registered' or principal.deadline <= time.time():
                    raise web.HTTPForbidden(text='Sign in to manage API access.')
                with registered_directory(accounts) as users:
                    if not users.active_session(principal.sub, principal.sid):
                        raise web.HTTPForbidden(text='This WebOS session has ended.')
                    try:
                        return inference.store.manage(principal.sub, request.get('operation'), request)
                    except InferenceError as exc:
                        error = {400: web.HTTPBadRequest, 404: web.HTTPNotFound, 429: web.HTTPTooManyRequests,
                                 503: web.HTTPServiceUnavailable}[exc.status]
                        raise error(text=str(exc)) from None
            if resource == 'account-management' and management is not None:
                from webos_accounts.management import ManagementError
                try:
                    if request.get('operation') == 'billing-review':
                        if set(request) != {'resource', 'operation', 'review'} or not isinstance(request['review'], dict):
                            raise web.HTTPBadRequest(text='Invalid billing request.')
                        if not hasattr(management, 'service'):
                            raise web.HTTPServiceUnavailable(text='Billing review is unavailable.')
                        import psycopg
                        try:
                            with management.transaction() as db:
                                management.authorize(db, principal)
                                return db.execute(
                                    'SELECT webos_management.billing_review(?,?::uuid,?::jsonb)',
                                    (principal.sub, principal.sid, json.dumps(request['review'], allow_nan=False))
                                ).fetchone()[0]
                        except psycopg.errors.InsufficientPrivilege:
                            raise web.HTTPForbidden(text='Permission denied') from None
                        except psycopg.Error as exc:
                            if exc.sqlstate in {'P0001', 'P0002', 'P0003', 'P4801', 'P4802', '23505', '22P02', '22003'}:
                                raise web.HTTPConflict(text='This bill cannot be changed with that decision. Refresh and review the evidence.') from None
                            raise web.HTTPServiceUnavailable(text='Billing review is unavailable.') from None
                    result = management.dispatch(principal, request)
                    if request.get('operation') == 'self' and hasattr(management, 'service'):
                        result['billingReview'] = True
                    if request.get('operation') == 'mail' and mail_control:
                        if mail_control.try_reconcile(force=True):
                            return management.dispatch(principal, {
                                'resource': 'account-management', 'operation': 'inspect',
                                'target': request['target'],
                            })
                    return result
                except ManagementError as exc:
                    if getattr(exc, 'status', None) == 409:
                        raise web.HTTPConflict(text=str(exc)) from None
                    if getattr(exc, 'status', None) == 422:
                        raise web.HTTPUnprocessableEntity(text=str(exc)) from None
                    raise web.HTTPForbidden(text=str(exc)) from None
            if resource == 'moodle' and moodle is not None:
                return moodle.launch(principal, request)
            if (resource in ('ai-chat', 'open-webui') and ai_chat is not None
                    and str(request.get('operation')).startswith('assistant-')):
                if not ai_chat.assistant:
                    raise Denied('Shared assistant settings are unavailable.')
                return ai_chat.assistant.dispatch(principal, request)
            if resource == 'open-webui' and ai_chat is not None and hasattr(ai_chat, 'open_webui'):
                return ai_chat.open_webui.issue(principal, request)
            if resource == 'ai-chat' and ai_chat is not None:
                if (ai_chat.wordcraft and ai_chat.wordcraft.access and request.get('operation') in
                        ('list-chat-files','pause-chat-files','share-chat-file','change-chat-access','open-chat-report','open-chat-source')):
                    return ai_chat.wordcraft.access.dispatch(principal, request, self.store)
                if request.get('operation') == 'select-wordcraft-file' and ai_chat.wordcraft:
                    return ai_chat.wordcraft.select(principal, request, self.store)
                if request.get('operation') == 'save-wordcraft' and ai_chat.wordcraft:
                    if set(request) != {'operation','resource','ticket'} or not isinstance(request['ticket'], str):
                        raise Denied('Invalid WordCraft save.')
                    return ai_chat.wordcraft.commit(principal, request['ticket'], self.store)
                return ai_chat.issue(principal, request)
            if resource == 'mailcraft' and mail is not None:
                return mail.issue(principal, request)
            if resource == 'chat' and chat is not None:
                if request.get('operation') == 'listen':
                    return chat.issue(principal, request)
                return chat.store.dispatch(principal, request)
            if resource == 'remote-desktop' and monitor:
                return monitor.issue(principal, request)
            if resource not in ('gpu-monitor','compute','image-studio','gpu-text'):
                return super()._dispatch(principal,request)
            if principal.kind != 'registered' or not principal.sub:
                raise Denied('Sign in to use compute services')
            op = request.get('operation')
            if resource=='gpu-monitor' and self.fleet and op=='snapshot' and set(request)=={'operation','resource'}:
                return self.fleet.snapshot()
            if self.jobs:
                if billing != 'legacy':
                    from webos_accounts.directory import registered_directory
                    from webos_ledger import LedgerUnavailable
                    with registered_directory(accounts) as users:
                        if not users.active_session(principal.sub, principal.sid):
                            raise web.HTTPForbidden(text='Sign in again to use compute.')
                        try:
                            return self._dispatch_job(principal, request, resource, op)
                        except LedgerUnavailable as exc:
                            raise web.HTTPServiceUnavailable(text=str(exc)) from None
                return self._dispatch_job(principal, request, resource, op)
            raise Denied('Compute operation unavailable')

        def _dispatch_job(self, principal, request, resource, op):
            try:
                if resource=='compute' and op=='compute-status' and set(request)=={'operation','resource','job'} and isinstance(request['job'],str):
                    try:
                        return self.jobs.status(principal.sub,request['job'])
                    except Denied:
                        raise web.HTTPNotFound(text='Job unavailable.') from None
                if resource=='compute' and op=='compute-price' and set(request)=={'operation','resource','kind'} and isinstance(request['kind'],str):
                    quote = self.jobs.quote(principal.sub, request['kind'])
                    if billing != 'legacy' and ledger.account_timing:
                        timing = ledger.account_timing(principal.sub)
                        if not timing['retained']:
                            quote['renewalPrice'] = str(timing['renewalPrice'])
                    return quote
                image = resource == 'image-studio' and op == 'image-render' and render_enabled
                text = resource == 'gpu-text' and op == 'text-render' and text_enabled
                if image or text:
                    payload = {k:v for k,v in request.items() if k not in ('operation','resource','requestId')}
                    (validate_image if image else validate_text)(payload)
                    return self.jobs.submit(principal.sub, payload, request_id=request.get('requestId'),
                                            kind='image' if image else 'llm')
            except (ComputeUnavailable, QueueUnavailable) as exc:
                raise web.HTTPServiceUnavailable(text=str(exc)) from None
            raise Denied('Compute operation unavailable')

    return ComputeGateway


def validate_origin(value):
    parsed = urlsplit(value)
    if (not parsed.hostname or parsed.username is not None or parsed.password is not None
            or parsed.path or parsed.query or parsed.fragment or parsed.geturl() != value
            or any(char.isspace() for char in value)):
        raise ValueError('Canonical origin without credentials, path or query required')
    try:
        parsed.port
    except ValueError as error:
        raise ValueError('Valid origin port required') from error
    if parsed.scheme != 'https' and not (parsed.scheme == 'http' and parsed.hostname in ('127.0.0.1', 'localhost', '::1')):
        raise ValueError('HTTPS origin required outside loopback')
    return value


def private_directory(path):
    path = Path(path).absolute()
    if '..' in path.parts or any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('Direct private directories required')
    info = path.stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise ValueError('Owned private directory (0700) required')
    return path


async def create_application(public_root, private_root, origin, *, account_transfers=8, shared_transfers=16, agent_operations=False, guest_network_policy=None, postgres_guest_network_reader=None, postgres_service=None, postgres_issuer_dir=None, postgres_management_service=None, postgres_ledger_service=None, postgres_compute_credit_service=None, postgres_compute_queue_service=None, postgres_chat_service=None, postgres_mail_service=None, postgres_homes_service=None, postgres_file_tree=False, postgres_admission=False):
    if type(account_transfers) is not int or not 1 <= account_transfers <= 8 or type(shared_transfers) is not int or not account_transfers <= shared_transfers <= 32:
        raise ValueError('Bounded account/shared transfer limits required')
    origin = validate_origin(origin)
    network = None
    if postgres_guest_network_reader is not None and not (postgres_service and guest_network_policy):
        raise ValueError('PostgreSQL guest networking requires its protected policy and PostgreSQL issuer')
    if guest_network_policy is not None and postgres_guest_network_reader is None:
        from guest_service.viewer import ViewerNetwork
        network = ViewerNetwork.installed(origin, guest_network_policy)
    address = urlsplit(origin)
    if agent_operations and (address.scheme != 'http' or address.hostname not in ('127.0.0.1', 'localhost', '::1')):
        raise ValueError('Development agent operations require a direct loopback origin')
    if agent_operations:
        from webos_accounts.delegation import CHALLENGE as AGENT_CHALLENGE, PATHS as AGENT_PATHS, MAX_TRANSPORT_BYTES, DelegationAuthority
    public_root = Path(public_root).absolute()
    private_root = Path(private_root).absolute()
    source_root = Path(__file__).resolve().parent.parent
    if private_root.is_relative_to(source_root) or source_root.is_relative_to(private_root):
        raise ValueError('Account state must be outside the source checkout')
    if public_root.is_relative_to(private_root) or private_root.is_relative_to(public_root):
        raise ValueError('Public assets and private account state must be disjoint')
    if not (public_root / 'index.html').is_file() or any(p.is_symlink() for p in (public_root, *public_root.parents)):
        raise ValueError('Direct built public asset root with index.html required')
    preview_apps = configured_apps(public_root, os.environ.get('WEBOS_ACCOUNT_CANARIES', ''))
    if preview_apps and not postgres_admission:
        raise ValueError('Designated-account previews require the PostgreSQL signed gateway')
    issuer_type = AccountsService
    issuer_options = {}
    identity_root = private_root / 'identity'
    registry = 'sqlite'
    if (postgres_service is None) != (postgres_issuer_dir is None):
        raise ValueError('PostgreSQL requires both its libpq service and bound issuer directory')
    manage_accounts = os.environ.get('WEBOS_ACCOUNT_MANAGEMENT') == '1'
    if postgres_admission and not postgres_file_tree:
        raise ValueError('PostgreSQL gateway admission requires the PostgreSQL file tree')
    if postgres_file_tree and not postgres_homes_service:
        raise ValueError('PostgreSQL file revisions require the PostgreSQL home service')
    if postgres_homes_service and not postgres_service:
        raise ValueError('PostgreSQL Files requires the PostgreSQL issuer')
    if postgres_management_service and not (postgres_service and manage_accounts):
        raise ValueError('PostgreSQL management requires the PostgreSQL issuer and enabled Account Management')
    registered_chat = os.environ.get('WEBOS_REGISTERED_CHAT') == '1'
    managed_mail = os.environ.get('WEBOS_MAILCRAFT_MANAGED_POLICY') == '1'
    if postgres_mail_service and not (postgres_service and managed_mail):
        raise ValueError('PostgreSQL mail control requires a PostgreSQL issuer and managed mail policy')
    if postgres_service and managed_mail and not postgres_mail_service:
        raise ValueError('Configure the PostgreSQL mail control service')
    if postgres_chat_service and not (postgres_service and registered_chat):
        raise ValueError('The PostgreSQL Chat service requires the PostgreSQL issuer and enabled Chat')
    if postgres_service is not None:
        if registered_chat and not postgres_chat_service:
            raise ValueError('Configure a separate PostgreSQL registered Chat service')
        if manage_accounts and not postgres_management_service:
            raise ValueError('Configure a separate PostgreSQL management service')
        from webos_accounts.postgres import PostgresAccountsService
        identity_root = private_directory(postgres_issuer_dir)
        for other in (source_root, public_root, private_root):
            if identity_root.is_relative_to(other) or other.is_relative_to(identity_root):
                raise ValueError('Use a separately provisioned private PostgreSQL issuer directory')
        if (identity_root / 'accounts.sqlite3').exists():
            raise ValueError('The PostgreSQL issuer directory must contain only its retained key material')
        issuer_type = PostgresAccountsService
        issuer_options['pg_service'] = postgres_service
        registry = 'postgresql'
    new = not private_root.exists()
    if new:
        private_root.mkdir(mode=0o700)
    private_directory(private_root)
    lock = os.open(private_root / '.development.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    gateway = None
    posting_delivery = None
    posting_commands = []
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        marker = private_root / 'development.json'
        if not new:
            if marker.is_symlink() or not marker.is_file():
                raise ValueError('Unknown or incomplete development state; preserve it for review')
            metadata = json.loads(marker.read_text())
            if metadata.get('accountRegistry', 'sqlite') != registry:
                raise ValueError('Retained gateway state requires its original account registry')
            if metadata.get('schema') != 'webos-development-state/2' or metadata.get('status') != 'ready' or metadata.get('origin') != origin:
                raise ValueError('Unsupported or incomplete development state')
        else:
            metadata = {'schema': 'webos-development-state/2', 'status': 'initializing', 'instanceId': str(uuid.uuid4()), 'origin': origin, 'accountRegistry': registry}
            marker.write_text(json.dumps(metadata) + '\n'); marker.chmod(0o600)
        folders = ('storage-state', 'account-files') if postgres_service else ('identity', 'storage-state', 'account-files')
        for name in folders:
            folder = private_root / name
            if new:
                folder.mkdir(mode=0o700)
            private_directory(folder)
        credit_lifetime = None

        class DevelopmentAccounts(issuer_type):
            def account(self, data):
                # The registration trigger also protects issuer entry points outside this gateway.
                import sqlite3
                from webos_accounts import Failure
                try:
                    identity = super().account(data)
                except sqlite3.IntegrityError as exc:
                    if str(exc) == 'reserved WebOS username':
                        raise Failure(400, 'Username unavailable') from None
                    raise
                if credit_lifetime is not None:
                    try:
                        credit_lifetime.finish_signup(identity[0])
                    except (OSError, ValueError, sqlite3.Error):
                        raise Failure(503, 'Credits are temporarily unavailable. Try signing in again.') from None
                return identity

            def config(self):
                value = super().config()
                value['gateway'] = {'version': 'codi-user-files/1', 'basePath': '/gateway', 'fileBytes': 128 * 1024 * 1024,
                                    'concurrentTransfers': account_transfers, 'sharedConcurrentTransfers': shared_transfers}
                if network is not None:
                    network.configure(value)
                if agent_operations:
                    value['agentOperations'] = {'version': 'webos-agent-operations/1'}
                if credit_lifetime is not None:
                    from webos_ledger.ledger import SIGNUP_AMOUNT
                    value['codiCoin'] = {'signupAmount': str(SIGNUP_AMOUNT)}
                    if hasattr(credit_lifetime, 'public_offer') and (offer := credit_lifetime.public_offer()):
                        # The accepted PostgreSQL offer is authoritative, including
                        # during a staged rollout with an earlier offer still active.
                        value['codiCoin'] = {'signupAmount': offer['welcome'], 'signupTerms': offer}
                return value
        accounts = DevelopmentAccounts(Config(identity_root, public_root, origin=origin, rate_per_minute=1000), **issuer_options)
        if postgres_guest_network_reader is not None:
            from guest_service.usage_postgres import PostgresPermissions
            from guest_service.viewer import ViewerNetwork
            with accounts.transaction() as issuer_db:
                database, = issuer_db.execute('SELECT current_database()').fetchone()
            network = ViewerNetwork.installed(origin, guest_network_policy,
                permissions=PostgresPermissions(database, postgres_guest_network_reader))
        if registry == 'postgresql':
            from webos_accounts import jose
            thumbprint = jose.thumbprint(accounts.jwk)
            if not new and metadata.get('issuerThumbprint') != thumbprint:
                raise ValueError('Retained gateway state belongs to a different account issuer')
            metadata['issuerThumbprint'] = thumbprint
        if postgres_ledger_service and (not postgres_service or os.environ.get('WEBOS_LEDGER') != '1'):
            raise ValueError('The SQL Ledger service requires the registered PostgreSQL issuer and enabled Ledger')
        if os.environ.get('WEBOS_LEDGER') == '1':
            expected = 'postgresql' if postgres_ledger_service else 'sqlite'
            if not new and metadata.get('creditLedger','sqlite') != expected:
                raise ValueError('Gateway volume requires its accepted credit ledger backend')
            metadata['creditLedger'] = expected
        if metadata.get('computeQueue') == 'postgresql' and not postgres_compute_queue_service:
            raise ValueError('Gateway volume requires its accepted PostgreSQL compute queue')
        if postgres_compute_queue_service:
            if not postgres_compute_credit_service:
                raise ValueError('A PostgreSQL compute queue requires its scoped credit service')
            metadata['computeQueue'] = 'postgresql'
        ledger = ledger_for(private_root, accounts, postgres_ledger_service, postgres_compute_credit_service)
        renew_credit = os.environ.get('WEBOS_CREDIT_RENEWAL') == '1'
        renewal_timer = None
        if metadata.get('accountCreditRenewal') == 'postgresql' and not renew_credit:
            raise ValueError('Gateway volume requires the accepted PostgreSQL account credit policy')
        if renew_credit:
            if ledger is None:
                raise ValueError('Credit renewal requires the Ledger service')
            if postgres_service:
                if not postgres_ledger_service:
                    raise ValueError('Account renewal requires identity and credits in the same PostgreSQL database')
                from webos_accounts.postgres_lifetime import PostgresCreditLifetime
                credit_lifetime = PostgresCreditLifetime(accounts, ledger)
                metadata.update(accountCreditRenewal='postgresql', creditPolicyDatabase=ledger.database[0])
            else:
                from webos_accounts.credit_lifetime import CreditLifetime
                credit_lifetime = CreditLifetime(accounts.db, ledger.ledger, accounts.now)
                credit_lifetime.install()
            renewal_timer = os.environ.get('WEBOS_CREDIT_RENEWAL_TIMER')
            if renewal_timer is not None and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.@-]*\.timer', renewal_timer):
                raise ValueError('Invalid CodiCoin renewal timer name')

            def account_timing(subject, *, available=None):
                return credit_lifetime.timing(subject, available=available, schedule_state=renewal_schedule(renewal_timer))

            ledger.account_timing = account_timing
        authority = FileAuthority(accounts)
        if agent_operations:
            authority = DelegationAuthority(accounts, authority)
        if network is not None:
            authority = network.authority(accounts, authority)
        store_paths = (private_root / 'storage-state', private_root / 'account-files')
        quota_type = Quotas
        gateway_options = {}
        if postgres_homes_service:
            from webos_storage.postgres_homes import PostgresHomeStore
            personal_store = PostgresHomeStore
            if postgres_file_tree:
                from webos_storage.postgres_tree import PostgresTreeStore
                personal_store = PostgresTreeStore
            if postgres_admission:
                from webos_storage.postgres_admission import PostgresAdmissionStore, PostgresGatekeeper, PostgresQuotas
                personal_store = PostgresAdmissionStore
                quota_type = PostgresQuotas
                gateway_options['gatekeeper_type'] = PostgresGatekeeper
            store = personal_store(*store_paths, issuer=accounts, service=postgres_homes_service,
                                      instance_id=metadata['instanceId'], new_volume=new, initial_folders=DEFAULT_ACCOUNT_FOLDERS)
        else:
            store = UserStore(*store_paths, initial_folders=DEFAULT_ACCOUNT_FOLDERS)
        if new and not postgres_admission:
            # Only explicitly new development state is initialized. Retained
            # state is validated by FileGateway and never silently repaired.
            initialize_ledger(store); initialize_transfers(store)
        quotas = quota_type(store, concurrent_uses=account_transfers, shared_concurrent_uses=shared_transfers)
        monitor_path, monitor = monitor_for(origin, accounts)
        chat = None
        if registered_chat:
            load_app('webos_chat_backend', 'webos-chat')
            from webos_chat_backend.live import LiveChat, PATH as chat_stream
            if postgres_chat_service:
                from webos_chat_backend.postgres import PostgresChatStore
                if (private_root / 'chat-state').exists() or (
                    (private_root / 'chat-before-postgres').exists() and not metadata.get('registeredChatDigest')
                ):
                    raise ValueError('Activate the retained Chat snapshot before serving PostgreSQL Chat')
                chat_store = PostgresChatStore(postgres_chat_service, accounts, metadata.get('registeredChatDigest'))
                metadata['registeredChat'] = 'postgresql'
            else:
                from webos_chat_backend.chat import ChatStore
                if metadata.get('registeredChat') == 'postgresql' or (private_root / 'chat-before-postgres').exists():
                    raise ValueError('The gateway requires its PostgreSQL Chat backend')
                chat_store = ChatStore(private_root / 'chat-state', accounts.db)
            chat = LiveChat(chat_store, origin)
        mail = None
        mail_control = None
        mail_billing = None
        mail_observer = None
        if metadata.get('managedMail') == 'postgresql' and not postgres_mail_service:
            raise ValueError('The retained volume requires its PostgreSQL mail control service')
        if managed_mail:
            from mail_control import MailControl, PostgresMailControl
            credential = Path(os.environ['CREDENTIALS_DIRECTORY']) / 'mail-lifecycle-operator'
            auto = os.environ.get('WEBOS_MAILCRAFT_AUTO_PROVISION') == '1'
            provision_key = credential.with_name('mail-provision-key')
            key = provision_key if provision_key.exists() else None
            options = dict(auto_provision=auto, legacy_queue=os.environ.get('WEBOS_MAILCRAFT_LEGACY_QUEUE'))
            if postgres_mail_service:
                mail_control = PostgresMailControl(postgres_mail_service, accounts, credential, key, **options)
                metadata['managedMail'] = 'postgresql'
            else:
                mail_control = MailControl(accounts.db, credential, key, **options)
            await asyncio.to_thread(mail_control.initialize)
        if os.environ.get('WEBOS_MAILCRAFT_SSO') == '1':
            from mailcraft_sso import MailGateway
            binding_file = Path(os.environ['CREDENTIALS_DIRECTORY']) / 'mailcraft-bindings'
            mail_worker_service = os.environ.get('WEBOS_MAIL_BILLING_WORKER_SERVICE')
            if mail_worker_service:
                if not postgres_mail_service or not mail_control or not mail_control.provision_key:
                    raise ValueError('Mail billing requires the PostgreSQL mailbox controller and provisioning key.')
                from mail_billing import MailBilling
                mail_billing = MailBilling(mail_control,mail_worker_service,mail_control.provision_key)
                mail_observer = json.loads(binding_file.with_name('mail-delivery-observer').read_bytes())
            mail = MailGateway(origin,binding_file,relay_sessions(accounts),control=mail_control,billing=mail_billing)
        management = None
        if postgres_management_service:
            from webos_accounts.postgres_management import PostgresAccountManagement
            management = PostgresAccountManagement(
                accounts, postgres_management_service, chat.store if chat else None, mail_control,
                renewal_status=(lambda: renewal_status(renewal_timer)) if renew_credit else None,
            )
        elif manage_accounts:
            from webos_accounts.management import AccountManagement
            management = AccountManagement(accounts, chat.store if chat else None, mail_control)
        contracts = None
        if os.environ.get('WEBOS_CONTRACT_REVIEWS') == '1':
            if not postgres_admission:
                raise ValueError('Lease reviews require PostgreSQL Files, identity and admission')
            load_app('webos_contracts_backend', 'contracts')
            from webos_contracts_backend import dispatch as contracts
        native_projects = contract_books = accounting_delivery = records_projects = survey_projects = wiki_projects = asset_projects = hiring_projects = shifts_projects = fleet_projects = crm_projects = helpdesk_projects = legal_projects = time_projects = invoice_projects = expense_projects = childcare_projects = field_service_projects = turnover_projects = clerk_cases = cap_table_projects = pos_projects = inventory_projects = False
        if postgres_admission:
            with store.connection() as db:
                native_projects, contract_books, accounting_delivery, records_projects, survey_projects, wiki_projects, asset_projects, hiring_projects, shifts_projects, fleet_projects, crm_projects, helpdesk_projects, legal_projects, time_projects, invoice_projects, expense_projects, childcare_projects, field_service_projects, turnover_projects, clerk_cases, cap_table_projects, pos_projects, inventory_projects = db.execute("""
                    SELECT to_regprocedure('webos_property.open_native(text[],uuid,bigint)') IS NOT NULL,
                           to_regprocedure('webos_contracts.open_book(text[],uuid,bigint)') IS NOT NULL,
                           to_regprocedure('webos_accounting.advance()') IS NOT NULL,
                           to_regprocedure('webos_records.open_native(text[],uuid,bigint)') IS NOT NULL,
                           to_regprocedure('webos_surveys.open_native(text[],uuid,bigint)') IS NOT NULL,
                           to_regprocedure('webos_wiki.open_native(text[],uuid,bigint)') IS NOT NULL,
                           to_regprocedure('webos_assets.open_native(text[],uuid,bigint)') IS NOT NULL,
                           to_regprocedure('webos_hiring.open_native(text[],uuid,bigint)') IS NOT NULL,
                           to_regprocedure('webos_shifts.open_native(text[],uuid,bigint)') IS NOT NULL,
                           EXISTS (SELECT FROM pg_catalog.pg_views WHERE schemaname='webos_fleet' AND viewname='native_editions'),
                           EXISTS (SELECT FROM pg_catalog.pg_views WHERE schemaname='webos_crm' AND viewname='native_editions'),
                           EXISTS (SELECT FROM pg_catalog.pg_views WHERE schemaname='webos_helpdesk' AND viewname='native_editions'),
                           EXISTS (SELECT FROM pg_catalog.pg_views WHERE schemaname='webos_legal' AND viewname='native_editions'),
                           EXISTS (SELECT FROM pg_catalog.pg_views WHERE schemaname='webos_time' AND viewname='native_editions'),
                           to_regprocedure('webos_invoice.advance_time()') IS NOT NULL,
                           to_regprocedure('webos_expense.ledger_status(uuid,text[])') IS NOT NULL,
                           to_regprocedure('webos_childcare.pickup_status(text[],text,date)') IS NOT NULL,
                           to_regprocedure('webos_field_service.my_visits()') IS NOT NULL,
                           to_regprocedure('webos_turnover.list_reports()') IS NOT NULL,
                           to_regprocedure('webos_clerk.dashboard()') IS NOT NULL,
                           to_regprocedure('webos_cap_table.finance_history(uuid,uuid,text)') IS NOT NULL,
                           to_regprocedure('webos_pos.till_status(uuid,text[])') IS NOT NULL,
                           to_regprocedure('webos_inventory.advance()') IS NOT NULL
                """).fetchone()
        if os.environ.get('WEBOS_PROPERTY_PROJECTS') == '1' and not native_projects:
            raise ValueError('Native Property Management requires its PostgreSQL Files migrations')
        cardboard = None
        if postgres_admission:
            with store.connection() as db:
                installed = db.execute("SELECT to_regprocedure('webos_cardboard.admit()') IS NOT NULL").fetchone()[0]
            if installed:
                load_app('webos_cardboard_backend', 'cardboard-studio')
                from webos_cardboard_backend import dispatch as cardboard
        accounting = None
        project_readers = []
        if native_projects:
            load_app('webos_property_backend', 'property-management')
            from webos_property_backend import read_native_project
            project_readers.append(read_native_project)
        if contract_books:
            load_app('webos_contracts_backend', 'contracts')
            from webos_contracts_backend import read_native_project as read_contract_book
            project_readers.append(read_contract_book)
        if accounting_delivery:
            load_app('webos_accounting_backend', 'accounting')
            from webos_accounting_backend import read_native_project as read_accounting_book
            with store.connection() as db:
                if db.execute("SELECT to_regprocedure('webos_accounting.statement_bound(text[],text)') IS NOT NULL").fetchone()[0]:
                    from webos_accounting_backend import dispatch as accounting
            project_readers.append(read_accounting_book)
            posting_commands.append('SELECT webos_accounting.advance()')
        records = None
        if records_projects:
            load_app('webos_records_backend', 'records')
            from webos_records_backend import read_native_project as read_records_base
            project_readers.append(read_records_base)
            with store.connection() as db:
                if db.execute("SELECT to_regprocedure('webos_records.document_deliveries(uuid)') IS NOT NULL").fetchone()[0]:
                    from webos_records_backend import dispatch as records
        surveys = None
        if survey_projects:
            load_app('webos_surveys_backend', 'surveys')
            from webos_surveys_backend import read_native_project as read_survey
            project_readers.append(read_survey)
            with store.connection() as db:
                if db.execute("SELECT to_regclass('webos_surveys.team_edition') IS NOT NULL").fetchone()[0]:
                    from webos_surveys_backend import dispatch as surveys
        wiki = None
        if wiki_projects:
            load_app('webos_wiki_backend', 'workspace-wiki')
            from webos_wiki_backend import read_native_project as read_wiki
            project_readers.append(read_wiki)
            with store.connection() as db:
                if db.execute("SELECT to_regprocedure('webos_wiki.procedure_status(uuid,text[],text)') IS NOT NULL").fetchone()[0]:
                    from webos_wiki_backend import dispatch as wiki
        assets = None
        if asset_projects:
            load_app('webos_assets_backend', 'asset-register')
            from webos_assets_backend import read_native_project as read_assets
            project_readers.append(read_assets)
            with store.connection() as db:
                if db.execute("SELECT to_regclass('webos_assets.team_edition') IS NOT NULL").fetchone()[0]:
                    from webos_assets_backend import dispatch as assets
        hiring = None
        if hiring_projects:
            load_app('webos_hiring_backend', 'hiring')
            from webos_hiring_backend import read_native_project as read_hiring
            project_readers.append(read_hiring)
            with store.connection() as db:
                if db.execute("SELECT to_regprocedure('webos_hiring.complete_task(uuid,uuid,text)') IS NOT NULL").fetchone()[0]:
                    from webos_hiring_backend import dispatch as hiring
        fleet = None
        if fleet_projects:
            load_app('webos_fleet_backend', 'fleet')
            from webos_fleet_backend import dispatch as fleet
        crm = None
        if crm_projects:
            load_app('webos_crm_backend', 'crm')
            from webos_crm_backend import dispatch as crm
        helpdesk = None
        if helpdesk_projects:
            load_app('webos_helpdesk_backend', 'help-desk')
            from webos_helpdesk_backend import dispatch as helpdesk
        legal = None
        if legal_projects:
            load_app('webos_legal_backend', 'legal-case-management')
            from webos_legal_backend import dispatch as legal
        time_tracking = None
        if time_projects:
            load_app('webos_time_backend', 'time-tracking')
            from webos_time_backend import dispatch as time_tracking
        invoicing = None
        if invoice_projects:
            load_app('webos_invoice_backend', 'invoicing')
            from webos_invoice_backend import dispatch as invoicing
            posting_commands.append('SELECT webos_invoice.advance_time()')
        expenses = None
        if expense_projects:
            load_app('webos_expense_backend', 'expenses')
            from webos_expense_backend import dispatch as expenses
        childcare = None
        if childcare_projects:
            load_app('webos_childcare_backend', 'childcare')
            from webos_childcare_backend import dispatch as childcare
        town_clerk = None
        if clerk_cases:
            load_app('webos_clerk_backend', 'town-clerk')
            from webos_clerk_backend import dispatch as town_clerk
        turnover = None
        if turnover_projects:
            load_app('webos_turnover_backend', 'turnover')
            from webos_turnover_backend import dispatch as turnover
        field_service = None
        if field_service_projects:
            load_app('webos_field_service_backend', 'field-service')
            from webos_field_service_backend import dispatch as field_service
        cap_table = None
        if cap_table_projects:
            load_app('webos_cap_table_backend', 'cap-table')
            from webos_cap_table_backend import dispatch as cap_table
        point_of_sale = None
        if pos_projects:
            load_app('webos_pos_backend', 'point-of-sale')
            from webos_pos_backend import dispatch as point_of_sale
        inventory = None
        if inventory_projects:
            load_app('webos_inventory_backend', 'inventory')
            from webos_inventory_backend import dispatch as inventory
            posting_commands.append('SELECT webos_inventory.advance()')
        if posting_commands:
            posting_delivery = SignedPostings(store, posting_commands)
            store.on_project_activity = posting_delivery.notify
        shifts = None
        if shifts_projects:
            load_app('webos_shifts_backend', 'shifts')
            from webos_shifts_backend import read_native_project as read_shifts
            project_readers.append(read_shifts)
            with store.connection() as db:
                if db.execute("SELECT to_regprocedure('webos_shifts.my_crew()') IS NOT NULL").fetchone()[0]:
                    from webos_shifts_backend import dispatch as shifts
        if project_readers:
            def read_registered_project(db, names, item, ordinal):
                for reader in project_readers:
                    model = reader(db, names, item, ordinal)
                    if model is not None:
                        return model
                return None
            store.native_project_reader = read_registered_project
        property_maintenance = None
        if os.environ.get('WEBOS_PROPERTY_MAINTENANCE') == '1':
            if not postgres_admission:
                raise ValueError('Property maintenance requires PostgreSQL Files, identity and admission')
            load_app('webos_property_backend', 'property-management')
            from webos_property_backend import dispatch as property_maintenance
        previews = AppPreviews(preview_apps, store, origin) if preview_apps else None
        if previews:
            with store.connection() as db:
                if db.execute("SELECT has_function_privilege(current_user, 'webos_files.preview_available(text)', 'EXECUTE')").fetchone() != (True,):
                    raise ValueError('The gateway requires the scoped app enrollment check')
        branch_workspace = None
        earthcraft = None
        if postgres_admission:
            with store.connection() as db:
                if db.execute("SELECT to_regprocedure('webos_earthcraft.managed_sites()') IS NOT NULL").fetchone()[0]:
                    load_app('webos_earthcraft_backend', 'earthcraft')
                    from webos_earthcraft_backend import dispatch as earthcraft
                if db.execute("SELECT to_regprocedure('webos_files.branch_locations(text)') IS NOT NULL").fetchone()[0]:
                    from webos_storage.branch_workspace import dispatch as branch_workspace
        ai_chat = None
        if os.environ.get('WEBOS_AI_CHAT') == '1':
            from ai_chat_sso import AIChat
            ai_chat = AIChat(accounts, origin, Path(os.environ['CREDENTIALS_DIRECTORY']) / 'ai-chat-key')
        if ai_chat and ai_chat.wordcraft and ai_chat.wordcraft.access:
            ai_chat.wordcraft.access.store = store
        moodle = None
        if os.environ.get('WEBOS_MOODLE') == '1':
            from moodle_bridge import MoodleBridge
            moodle = MoodleBridge(accounts, store,
                                  Path(os.environ['CREDENTIALS_DIRECTORY']) / 'moodle-bridge-key')
        inference, local_api = gateway_inference()
        gateway_type = compute_gateway_type(private_root, monitor, chat, mail, management, mail_control,
                                            ledger, contracts, property_maintenance, cardboard=cardboard, moodle=moodle, ai_chat=ai_chat, accounting=accounting, records=records, surveys=surveys, wiki=wiki, assets=assets, hiring=hiring, shifts=shifts, fleet=fleet, crm=crm, helpdesk=helpdesk, legal=legal, time_tracking=time_tracking, invoicing=invoicing, expenses=expenses, childcare=childcare, field_service=field_service, turnover=turnover, earthcraft=earthcraft, town_clerk=town_clerk, cap_table=cap_table, point_of_sale=point_of_sale, inventory=inventory, posting_delivery=posting_delivery, accounts=accounts, previews=previews, branch_workspace=branch_workspace, compute_queue_service=postgres_compute_queue_service, inference=inference)
        gateway = gateway_type(store, accounts.config()['identity'], quotas=quotas, max_requests_per_minute=4096, **gateway_options)
        app = web.Application(client_max_size=192 * 1024 * 1024)
        if moodle:
            app.cleanup_ctx.append(moodle.serve)
        if ai_chat:
            ai_chat.register(app, gateway.jobs)
            if inference is not None and os.getenv('WEBOS_OPEN_WEBUI_ORIGIN'):
                from open_webui_sso import OpenWebUI
                ai_chat.open_webui = OpenWebUI(accounts, os.environ['WEBOS_OPEN_WEBUI_ORIGIN'],
                    Path(os.environ['CREDENTIALS_DIRECTORY'])/'open-webui-key', inference.store)
                app.router.add_post('/internal-open-webui/session', ai_chat.open_webui.exchange)
                if ai_chat.open_webui.retrieval:
                    app.router.add_post('/internal-open-webui/context', ai_chat.open_webui.context)
        if local_api:
            local_api.register(app)
        if os.environ.get('WEBOS_QCODEX') == '1':
            if not inference or not postgres_service:
                raise ValueError('qcodex requires registered PostgreSQL accounts and metered inference.')
            load_app('webos_qcodex','qcodex')
            from webos_qcodex import Qcodex
            qcodex_options = {}
            if os.environ.get('WEBOS_QCODEX_MEMORY') == '1':
                from webos_qcodex.openviking import configured_memory
                qcodex_options['memory'] = configured_memory()
            gateway.qcodex = Qcodex(relay_sessions(accounts), origin, inference.store,
                                     (Path(os.environ['CREDENTIALS_DIRECTORY']) / 'qcodex-key').read_bytes(),
                                     statement=ledger.ledger.statement if ledger and ledger.ledger else None,
                                     **qcodex_options)
            await asyncio.to_thread(gateway.qcodex.check_ready)
            gateway.qcodex.register(app)
        install_weather(app)
        app.add_subapp('/gateway', gateway.app())
        if monitor is not None:
            app.router.add_get(monitor_path, monitor.websocket)
        if chat is not None:
            app.router.add_post(chat_stream, chat.stream)
            app.on_shutdown.append(chat.shutdown)
        async def account_request(request):
            for name in ('Host',):
                if len(request.headers.getall(name, [])) != 1:
                    raise web.HTTPBadRequest(text='Unique request headers required')
            body = b''
            if request.method == 'POST':
                for name in ('Origin', 'Content-Type', 'Content-Length'):
                    if len(request.headers.getall(name, [])) != 1:
                        raise web.HTTPBadRequest(text='Unique request headers required')
                is_agent_request = agent_operations and (request.path == AGENT_CHALLENGE or request.path in AGENT_PATHS)
                limit = MAX_TRANSPORT_BYTES if is_agent_request else 65536
                if is_agent_request and request.headers.get('Content-Encoding'):
                    raise web.HTTPBadRequest(text='Plain JSON request required')
                if request.headers.get('Transfer-Encoding') or request.content_length is None or not 0 < request.content_length <= limit:
                    raise web.HTTPRequestEntityTooLarge(max_size=limit, actual_size=request.content_length or 0)
                body = await request.read()
            if len(request.headers.getall('Authorization', [])) > 1:
                raise web.HTTPBadRequest(text='Unique authorization required')
            env = {'REQUEST_METHOD': request.method, 'PATH_INFO': request.path, 'QUERY_STRING': request.query_string,
                   'CONTENT_LENGTH': str(len(body)), 'CONTENT_TYPE': request.headers.get('Content-Type', ''),
                   'HTTP_HOST': request.headers.get('Host', ''), 'HTTP_ORIGIN': request.headers.get('Origin', ''),
                   'HTTP_AUTHORIZATION': request.headers.get('Authorization', ''), 'REMOTE_ADDR': request.remote or 'unknown',
                   'wsgi.input': io.BytesIO(body), 'wsgi.url_scheme': urlsplit(origin).scheme, 'SERVER_PROTOCOL': 'HTTP/1.1'}
            def invoke():
                response = {}
                def start(status, headers, exc_info=None):
                    response['status'] = int(status.split()[0]); response['headers'] = headers
                stream = authority(env, start)
                try:
                    data = b''.join(stream)
                finally:
                    if hasattr(stream, 'close'): stream.close()
                return web.Response(status=response['status'], headers=response['headers'], body=data)
            response = await asyncio.to_thread(invoke)
            if network is not None:
                network.account_response(request, response)
            return response
        if network is not None:
            app.router.add_get('/guest-network', network.relay)
        if mail is not None:
            mail.register(app)
            if mail_billing is not None:
                from configure_relay import HOST
                from mail_transport import attach_transport
                attach_transport(app,mail_billing,mail_observer,HOST)
        if mail_control is not None:
            app.cleanup_ctx.append(mail_control.retry_pending)
        if management:
            from account_management_http import install as install_account_management
            install_account_management(app, management, origin)
        if previews:
            app.router.add_post(ACTIVATE, previews.activate)
        if accounting is not None:
            with store.connection() as db:
                public_accounts, = db.execute(
                    "SELECT to_regprocedure('webos_accounting.town_accounts_published(uuid,uuid)') IS NOT NULL"
                ).fetchone()
            if public_accounts:
                async def town_accounts(request):
                    if len(request.query) > 1 or any(key not in ('id', 'after') for key in request.query):
                        raise web.HTTPBadRequest(text='Choose a statement or a page reference')
                    params = []
                    for key in ('id', 'after'):
                        value = request.query.get(key)
                        try:
                            parsed = None if value is None else uuid.UUID(value)
                            if value is not None and str(parsed) != value:
                                raise ValueError('Noncanonical statement identifier')
                        except ValueError:
                            raise web.HTTPBadRequest(text='Invalid statement reference') from None
                        params.append(parsed)

                    def load():
                        with store.connection() as db:
                            result, = db.execute('SELECT webos_accounting.town_accounts_published(%s,%s)', params).fetchone()
                            return result

                    result = await asyncio.to_thread(load)
                    if result is None:
                        raise web.HTTPNotFound(text='Published statement unavailable')
                    cache = 'public, max-age=3600' if params[0] is not None else 'no-cache'
                    return web.json_response(result, headers={'Cache-Control': cache,
                                                               'X-Content-Type-Options': 'nosniff'})

                app.router.add_get('/api/town-accounts', town_accounts)
        app.router.add_route('*', '/api/{tail:.*}', account_request)
        app.router.add_get('/config.json', account_request)
        app.router.add_get('/.well-known/codi-issuer.json', account_request)
        app.router.add_get('/healthz', lambda request: web.json_response({'status': 'ok', 'scope': 'development', 'instanceId': metadata['instanceId']}))
        async def asset(request):
            name = request.match_info.get('tail') or 'index.html'
            if not re.fullmatch(r'(?:[A-Za-z0-9_@+-][A-Za-z0-9_@+.-]*/)*[A-Za-z0-9_@+-][A-Za-z0-9_@+.-]*', name):
                raise web.HTTPNotFound()
            if previews:
                name = await previews.asset(request, name)
            current = public_root
            for part in name.split('/'):
                current = current / part
                if current.is_symlink(): raise web.HTTPNotFound()
            if not current.is_file(): raise web.HTTPNotFound()
            # WordCraft prints its generated PDF in a same-origin blob frame. Keep
            # that permission off the desktop/other apps and keep object-src disabled.
            csp = "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; worker-src 'self' blob:; frame-src 'self'; object-src 'none'; base-uri 'none'"
            if re.fullmatch(r'assets/desktop/apps/(?:scene-viewer|splat-studio)/[0-9a-f]{64}/(?:upstream/)?index\.html', name):
                # WebOS grants model bytes to the iframe. Native loaders read
                # the resulting local blob and data URLs on this origin.
                csp = csp.replace("connect-src 'self'", "connect-src 'self' blob: data:")
                if name.startswith('assets/desktop/apps/scene-viewer/'):
                    csp += "; font-src 'self' data:"
            if name == 'pcbcraft/index.html':
                # glTF embedded connector textures are decoded from local blobs.
                csp = csp.replace("connect-src 'self'", "connect-src 'self' blob:")
            if name == 'bimcraft/index.html':
                # The pinned edition needs one inline import map. Executable startup scripts are external files.
                csp = csp.replace("script-src 'self'", "script-src 'self' 'sha256-n0xCAsgiOktMvZb6iSMbMZc5kgHwbm52ubgEHp8geRE='")
            if name == 'index.html' or re.fullmatch(r'assets/desktop/apps/narrator/[0-9a-f]{64}/index\.html', name):
                csp = csp.replace("default-src 'self';", "default-src 'self'; media-src 'self' blob:;")
            if name == 'index.html' and (public_root / 'assets/desktop/apps/robot-workbench').is_dir():
                # Robot Workbench mounts in the desktop and reads embedded GLB
                # textures through local blob URLs owned by its glTF loader.
                csp = csp.replace("connect-src 'self'", "connect-src 'self' blob:")
            if name == 'index.html':
                csp = csp.replace("connect-src 'self'", "connect-src 'self' https://noaa-gfs-bdp-pds.s3.amazonaws.com https://noaa-gefs-pds.s3.amazonaws.com https://noaa-cfs-pds.s3.amazonaws.com https://data.ecmwf.int https://opengeo.ncep.noaa.gov https://nowcoast.noaa.gov https://mapservices.weather.noaa.gov https://gibs.earthdata.nasa.gov https://api.weather.gov https://tiles.openfreemap.org https://www.gdacs.org https://mesonet.agron.iastate.edu https://eonet.gsfc.nasa.gov").replace("img-src 'self' data: blob:", "img-src 'self' data: blob: https://radar.weather.gov https://opengeo.ncep.noaa.gov https://nowcoast.noaa.gov https://tiles.openfreemap.org https://gibs.earthdata.nasa.gov https://mapservices.weather.noaa.gov")
            preview_headers = {'Referrer-Policy': 'no-referrer'} if request.path.startswith('/app-previews/') else {}
            # Only this edition can be embedded by the stateless Cardboard
            # site. Its two document frames also check the entire ancestor chain.
            if name in ('cardboard.html', 'vectorcraft/index.html') or re.fullmatch(
                    r'assets/desktop/apps/cardboard-studio/[0-9a-f]{64}/workshop/index\.html', name):
                if name == 'cardboard.html':
                    preview_headers['Cross-Origin-Resource-Policy'] = ('cross-origin' if address.hostname == '127.0.0.1' else 'same-site')
                ancestors = "'self'"
                if origin == 'https://ksu.codes':
                    ancestors += ' https://cardboard.ksu.codes'
                elif address.hostname == '127.0.0.1' and address.scheme == 'http' and address.port and address.port < 65535:
                    ancestors += f' http://127.0.0.1:{address.port + 1}'
                csp += '; frame-ancestors ' + ancestors
            return web.FileResponse(current, headers={**preview_headers, 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff',
                'Cross-Origin-Opener-Policy': 'same-origin', 'Cross-Origin-Embedder-Policy': 'require-corp',
                'Content-Security-Policy': csp.replace("frame-src 'self'", "frame-src 'self' blob:") if name == 'wordcraft/index.html' else csp})
        app.router.add_get('/{tail:.*}', asset)
        metadata['status'] = 'ready'; marker.write_text(json.dumps(metadata) + '\n')
        async def release(_app):
            try:
                if jobs := getattr(gateway, 'jobs', None):
                    jobs.close()
                    await asyncio.to_thread(jobs.thread.join)
            finally:
                os.close(lock)
        if posting_delivery:
            async def close_postings(_app):
                posting_delivery.close()
                await asyncio.to_thread(posting_delivery.thread.join)
            app.on_shutdown.append(close_postings)
            posting_delivery.thread.start()
        app.on_cleanup.append(release)
        return app
    except BaseException:
        try:
            if jobs := getattr(gateway, 'jobs', None):
                jobs.close()
                await asyncio.to_thread(jobs.thread.join)
        finally:
            os.close(lock)
        raise


async def run(args):
    os.umask(0o077)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # Retained state binds its issuer origin, including port. Allow a stopped
    # listener to restart while prior connections remain in TIME_WAIT.
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('127.0.0.1', args.port)); sock.listen(128); sock.setblocking(False)
    origin = validate_origin(args.origin) if args.origin else 'http://127.0.0.1:' + str(sock.getsockname()[1])
    try:
        app = await create_application(args.public_root, args.private_root, origin, account_transfers=args.account_transfers,
                                       shared_transfers=args.shared_transfers, agent_operations=args.agent_operations,
                                       guest_network_policy=args.guest_network_policy,
                                       postgres_guest_network_reader=args.postgres_guest_network_reader,
                                       postgres_service=args.postgres_service,
                                       postgres_issuer_dir=args.postgres_issuer_dir,
                                       postgres_management_service=args.postgres_management_service,
                                       postgres_ledger_service=args.postgres_ledger_service, postgres_compute_credit_service=args.postgres_compute_credit_service,
                                       postgres_compute_queue_service=args.postgres_compute_queue_service,
                                       postgres_chat_service=args.postgres_chat_service,
                                       postgres_mail_service=args.postgres_mail_service,
                                       postgres_homes_service=args.postgres_homes_service, postgres_file_tree=args.postgres_file_tree,
                                       postgres_admission=args.postgres_admission)
        runner = web.AppRunner(app, access_log=None); await runner.setup()
        await web.SockSite(runner, sock).start()
        print(json.dumps({'origin': origin, 'scope': 'development-only'}), flush=True)
        stop = asyncio.Event()
        for sig in (signal.SIGTERM, signal.SIGINT):
            asyncio.get_running_loop().add_signal_handler(sig, stop.set)
        try:
            await stop.wait()
        finally:
            await runner.cleanup()
    finally:
        sock.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--public-root', type=Path, required=True)
    parser.add_argument('--private-root', type=Path, required=True)
    parser.add_argument('--port', type=int, default=18140)
    parser.add_argument('--origin', help='Explicit HTTPS test-site origin behind a trusted local proxy; listener remains loopback')
    parser.add_argument('--account-transfers', type=int, default=8, help='Concurrent file transfers per account (1–8)')
    parser.add_argument('--shared-transfers', type=int, default=16, help='Concurrent file transfers across the test service (account limit–32)')
    parser.add_argument('--agent-operations', action='store_true', help='Enable scoped operation grants for direct loopback testing')
    parser.add_argument('--guest-network-policy', type=Path, help='Protected egress policy for the optional guest worker')
    parser.add_argument('--postgres-guest-network-reader', help='Local peer login for registered guest-network policy')
    parser.add_argument('--postgres-admission', action='store_true', help='Use the PostgreSQL challenge, spent-grant and transfer-quota store')
    parser.add_argument('--postgres-file-tree', action='store_true', help='Serve names, revisions and exact file bytes from PostgreSQL')
    parser.add_argument('--postgres-homes-service', help='Scoped libpq service for personal Files ownership and permissions')
    parser.add_argument('--postgres-compute-credit-service', help='Scoped libpq service for paid compute jobs')
    parser.add_argument('--postgres-compute-queue-service', help='Scoped libpq service for the compute queue')
    parser.add_argument('--postgres-chat-service', help='Scoped libpq service for registered Chat')
    parser.add_argument('--postgres-mail-service', help='Scoped libpq service for managed mailbox bindings and applied policy')
    parser.add_argument('--postgres-ledger-service', help='Scoped libpq service for the accepted credit ledger')
    parser.add_argument('--postgres-service', help='Use a provisioned libpq service for registered identity')
    parser.add_argument('--postgres-issuer-dir', type=Path, help='Owned private key directory bound to the PostgreSQL registry')
    parser.add_argument('--postgres-management-service', help='Scoped libpq service for the enabled Account Management app')
    asyncio.run(run(parser.parse_args()))
