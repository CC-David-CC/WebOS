"""Accept queue and delivery observations from the private Stalwart listeners."""
import asyncio
from base64 import b64encode
from contextlib import suppress
import hmac
import logging
from pathlib import Path
import re

from aiohttp import web

from mail_billing import BillingError, address, message_identifier, parse_json


DELIVERY_EVENTS = ('delivery.rcpt-to','delivery.rcpt-to-rejected','delivery.delivered',
                   'delivery.dsn-success','delivery.failed')
UNATTEMPTED = 'Message expired without any delivery attempts made.'


def queue_reference(context):
    queue = context['queue']['id']
    if not isinstance(queue,str) or not re.fullmatch(r'[0-9a-f]{1,16}',queue):
        raise ValueError
    return str(int(queue,16))


def queue_identity(body):
    try:
        context = body['context']
        if context['stage']!='data' or context['server']['port']!=0 or context['protocol']['version']!=1:
            raise ValueError
        login = context['sasl']['login']
        address(login)
        fields = body['message']['headers']
        if not isinstance(fields,list):
            raise ValueError
        identifier = message_identifier([field[1] for field in fields if isinstance(field,list) and len(field)==2
                                        and isinstance(field[0],str) and field[0].lower()=='message-id'])
        recipients = [entry['address'] for entry in body['envelope']['to']]
        if not identifier or not 1<=len(recipients)<=100:
            raise ValueError
        return queue_reference(context),login,identifier,recipients
    except (KeyError,TypeError,ValueError) as error:
        raise BillingError('No authorized WebOS message matches this queue entry.',403) from error


def ingress_identity(body, port):
    try:
        context = body['context']
        if (context['stage']!='data' or context['server']['port']!=port or context.get('sasl') is not None
                or context['protocol']['version']!=1):
            raise ValueError
        envelope = body['envelope']
        sender = envelope['from']['address']
        recipients = [entry['address'] for entry in envelope['to']]
        if not isinstance(sender,str) or not 1<=len(recipients)<=100 or any(not isinstance(row,str) for row in recipients):
            raise ValueError
        return queue_reference(context),sender,recipients
    except (KeyError,TypeError,ValueError) as error:
        raise BillingError('No eligible outside mail delivery matches this queue entry.',403) from error


def delivery_observation(kind, info, evidence, relay_host):
    queue,recipient,code = (info.get(field) for field in ('queueId','to','code'))
    if type(queue) is not int or not 0<queue<2**64 or not isinstance(recipient,str):
        return None
    host = info.get('hostname')
    if kind=='delivery.failed' and info.get('reason')==UNATTEMPTED:
        outcome = 'rejected-before-relay'
    elif type(code) is not int:
        return None
    elif kind=='delivery.dsn-success' and host=='localhost' and info.get('queueName')=='local' and 200<=code<300:
        outcome = 'local-delivery'
    elif isinstance(host,str) and host.lower()==relay_host:
        if kind=='delivery.rcpt-to' and 200<=code<300:
            outcome = 'relay-attempted'
        elif kind=='delivery.rcpt-to-rejected' and 400<=code<600:
            outcome = 'relay-rejected'
        elif kind=='delivery.delivered' and 200<=code<300:
            outcome = 'relay-accepted'
        else:
            return None
    else:
        return None
    return str(queue),recipient,outcome,evidence


def delivery_observations(body, relay_host):
    events = body.get('events')
    if not isinstance(events,list):
        raise BillingError('Expected a batch of Stalwart delivery events.')
    for event in events:
        if not isinstance(event,dict) or not isinstance(event.get('data'),dict):
            continue
        identity = event.get('id')
        if isinstance(identity,str) and re.fullmatch(r'[0-9]{1,32}',identity):
            observation = delivery_observation(event.get('type'),event['data'],'stalwart:'+identity,relay_host)
            if observation:
                yield observation


def transport_app(billing, hook_token, signature_key, relay_host, *, inbound_port=None):
    if len(hook_token)<32 or not hook_token.isascii() or len(signature_key)<32:
        raise ValueError('Use independent credentials for the private Stalwart hook and delivery webhook.')
    relay_host = relay_host.lower()
    expected = 'Bearer '+hook_token

    def authenticate_hook(request):
        supplied = request.headers.getall('Authorization',[])
        if len(supplied)!=1 or not supplied[0].isascii() or not hmac.compare_digest(supplied[0],expected):
            raise web.HTTPForbidden()

    async def queue(request):
        authenticate_hook(request)
        try:
            entry = queue_identity(parse_json(await request.read()))
            await asyncio.to_thread(billing.bind_queue,*entry)
        except BillingError as error:
            if error.status==503:
                raise web.HTTPServiceUnavailable() from None
            return web.json_response({'action':'reject','response':{'status':550,
                'message':'The message has no matching WebOS delivery approval.'}})
        return web.json_response({'action':'accept'})

    async def inbound(request):
        authenticate_hook(request)
        try:
            entry = ingress_identity(parse_json(await request.read()),inbound_port)
            if not await asyncio.to_thread(billing.admit_inbound,*entry):
                return web.json_response({'action':'reject','response':{'status':452,
                    'message':'Outside mail is temporarily unavailable for a recipient.'}})
        except (BillingError,OSError) as error:
            if isinstance(error,OSError) or error.status==503:
                raise web.HTTPServiceUnavailable() from None
            return web.json_response({'action':'reject','response':{'status':550,
                'message':'Outside mail is unavailable for a recipient.'}})
        return web.json_response({'action':'accept'})

    async def events(request):
        supplied = request.headers.getall('X-Signature',[])
        if len(supplied)!=1 or not supplied[0].isascii():
            raise web.HTTPForbidden()
        raw = await request.read()
        signature = b64encode(hmac.digest(signature_key,raw,'sha256')).decode('ascii')
        if not hmac.compare_digest(supplied[0],signature):
            raise web.HTTPForbidden()
        try:
            for observed in delivery_observations(parse_json(raw),relay_host):
                await asyncio.to_thread(billing.observe_queue,*observed)
        except BillingError:
            raise web.HTTPServiceUnavailable() from None
        return web.Response(status=204)

    app = web.Application(client_max_size=80*1024*1024)
    app.router.add_post('/queue',queue)
    app.router.add_post('/events',events)
    if inbound_port is not None:
        if type(inbound_port) is not int or not 1<=inbound_port<=65535:
            raise ValueError('Choose the outside SMTP listener port.')
        app.router.add_post('/inbound',inbound)
    return app


def attach_transport(parent, billing, settings, relay_host):
    from mail_recovery import TraceReplay

    port = settings['port']
    if type(port) is not int or not 1024<=port<=65535:
        raise ValueError('Choose a loopback port for Stalwart delivery observations.')
    private = transport_app(billing,settings['queueToken'],settings['eventSignature'].encode('ascii'),relay_host,
                            inbound_port=settings.get('inboundPort'))
    history = TraceReplay(Path(settings['traceDirectory']),settings['traceOwnerUid'],billing,relay_host)

    async def replay_trace():
        log = logging.getLogger(__name__)
        while True:
            try:
                await asyncio.to_thread(history.replay)
            except (OSError,BillingError) as error:
                # Do not expose message details or recipients in service logging.
                log.warning('Mail delivery trace replay will retry (%s).',type(error).__name__)
            await asyncio.sleep(5)

    async def listener(_app):
        runner = web.AppRunner(private,access_log=None)
        await runner.setup()
        try:
            await web.TCPSite(runner,'127.0.0.1',port).start()
            replay = asyncio.create_task(replay_trace())
            try:
                yield
            finally:
                replay.cancel()
                with suppress(asyncio.CancelledError):
                    await replay
        finally:
            await runner.cleanup()

    parent.cleanup_ctx.append(listener)
