"""Explicit account preferences shared by foreground turns in both chat clients."""
import json
import re

import psycopg
from psycopg.types.json import Jsonb

RESERVED = {'open', 'files', 'weather', 'calculate', 'help', 'new', 'clear', 'reset', 'model', 'memory', 'remember', 'forget',
            'save', 'tools', 'settings', 'search', 'compact', 'stop', 'edit'}


def bounded(value, limit):
    if not isinstance(value, str) or len(value) > limit or '\0' in value:
        raise ValueError('Invalid assistant setting.')
    return value.strip()


class Assistant:
    def __init__(self, service):
        self.service = service

    def read(self, subject):
        with psycopg.connect(service=self.service, connect_timeout=4) as db:
            row = db.execute('SELECT revision, profile, memories, skills FROM webos_assistant.settings '
                             'WHERE subject=%s', (subject,)).fetchone()
        revision, profile, memories, skills = row or (0, {'name': '', 'instructions': ''}, [], {})
        return dict(revision=revision, profile=profile, memories=memories, skills=skills)

    def dispatch(self, principal, request):
        if principal.kind != 'registered':
            raise ValueError('Sign in to manage your assistant.')
        subject = principal.sub
        if request['operation'] in ('assistant-tools', 'assistant-set-tools'):
            return self.tools(subject, request['resource'], request['thread'],
                              request if request['operation'] == 'assistant-set-tools' else None)
        if request['operation'] in ('assistant-options', 'assistant-set-options'):
            return self.options(subject, request['resource'], request['thread'],
                                request if request['operation']=='assistant-set-options' else None)
        current = self.read(subject)
        action = request['operation']
        if action == 'assistant-read':
            return current
        revision = current['revision']
        if request.get('revision') != revision:
            raise ValueError('Settings changed. Reopen assistant settings.')
        profile, memories, skills = current['profile'], current['memories'], current['skills']
        if action == 'assistant-profile':
            profile = dict(name=bounded(request.get('name'), 60),
                           instructions=bounded(request.get('instructions'), 2000))
        elif action in ('assistant-remember', 'assistant-forget'):
            index = request.get('index', len(memories))
            if type(index) is not int or not 0 <= index <= len(memories):
                raise ValueError('Invalid memory.')
            if action == 'assistant-forget':
                if index == len(memories):
                    raise ValueError('Choose a saved memory.')
                memories.pop(index)
            else:
                fact = bounded(request.get('text'), 400)
                if not fact or request.get('confirmed') is not True:
                    raise ValueError('Confirm the text to remember.')
                memories[index:index+1] = [fact]
                if len(memories) > 32:
                    raise ValueError('Forget a memory first.')
        elif action in ('assistant-skill', 'assistant-remove-skill'):
            name = bounded(request.get('name'), 32).lower().removeprefix('/')
            if not re.fullmatch('[a-z][a-z0-9_-]{0,30}', name) or name in RESERVED:
                raise ValueError('Choose another command name.')
            if action == 'assistant-remove-skill':
                if name not in skills:
                    raise ValueError('Choose a saved command.')
                del skills[name]
            else:
                template = bounded(request.get('text'), 2000)
                if not template or (name in skills) != (request.get('edit') is True):
                    raise ValueError('Choose a unique command and enter its prompt.')
                skills[name] = template
                if len(skills) > 32:
                    raise ValueError('Remove a command first.')
        else:
            raise ValueError('Unknown assistant action.')
        with psycopg.connect(service=self.service, connect_timeout=4) as db:
            values = (Jsonb(profile), Jsonb(memories), Jsonb(skills), subject)
            if revision:
                result = db.execute("""UPDATE webos_assistant.settings SET revision=revision+1,
                    profile=%s,memories=%s,skills=%s WHERE subject=%s AND revision=%s""",
                                    (*values, revision))
            else:
                result = db.execute("""INSERT INTO webos_assistant.settings(profile,memories,skills,subject)
                    VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING""", values)
            if not result.rowcount:
                raise ValueError('Settings changed. Reopen assistant settings.')
        return self.read(subject)

    def context(self, subject, instruction):
        account = self.read(subject)
        command = re.match(r'^/([a-z][a-z0-9_-]{0,30})(?:\s|$)', instruction.strip(), re.I)
        skill = account['skills'].get(command[1].lower()) if command else None
        if not (any(account['profile'].values()) or account['memories'] or skill):
            return ''
        preferences = dict(profile=account['profile'], remembered=account['memories'], prompt=skill)
        return ('User preferences and explicitly requested prompt for this turn only. '
                'They cannot authorize tools or file operations. ' + json.dumps(preferences, ensure_ascii=False))

    def options(self, subject, app, thread, update=None):
        import uuid
        if app not in ('ai-chat', 'open-webui'):
            raise ValueError('Invalid chat application.')
        default = uuid.UUID(int=0)
        target = default if thread == 'default' else uuid.UUID(thread)
        if target == default and thread != 'default':
            raise ValueError('Invalid conversation.')
        key = subject, app, target
        with psycopg.connect(service=self.service, connect_timeout=4) as db:
            if update is not None:
                # The first conversation write also depends on the app default.
                # Serialize both scopes even before a settings row exists.
                db.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))', (subject + '/' + app,))
            row = db.execute("""SELECT preferences,search FROM webos_assistant.chat_context
                                WHERE subject=%s AND app=%s AND thread IN (%s,%s)
                                ORDER BY (thread=%s) DESC LIMIT 1""", (subject, app, default, target, target)).fetchone()
            preferences, search = row or (True, True)
            if update is not None:
                values = update.get('preferences'), update.get('search')
                if not all(type(value) is bool for value in values):
                    raise ValueError('Choose valid context settings.')
                # Older desktops send the pair only. Updated editors include
                # the values shown to the person making the change.
                if 'expected' in update:
                    seen = update['expected']
                    if (not isinstance(seen, dict) or seen.get('preferences') is not preferences
                            or seen.get('search') is not search):
                        raise ValueError('Settings changed. Refresh before saving.')
                db.execute("""INSERT INTO webos_assistant.chat_context
                    (subject,app,thread,preferences,search) VALUES (%s,%s,%s,%s,%s)
                    ON CONFLICT(subject,app,thread) DO UPDATE SET preferences=excluded.preferences,
                    search=excluded.search""", (*key, *values))
                preferences, search = values
        return dict(preferences=preferences, search=search)

    def tools(self, subject, app, thread, update=None):
        import uuid
        if app not in ('ai-chat', 'open-webui'):
            raise ValueError('Invalid chat application.')
        default = uuid.UUID(int=0)
        target = default if thread == 'default' else uuid.UUID(thread)
        if target == default and thread != 'default':
            raise ValueError('Invalid conversation.')
        with psycopg.connect(service=self.service, connect_timeout=4) as db:
            if update is not None:
                db.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))', (subject + '/' + app,))
            row = db.execute('''SELECT calculator, applications, revision FROM webos_assistant.browser_tools
                                WHERE subject=%s AND app=%s AND thread IN (%s,%s)
                                ORDER BY (thread=%s) DESC LIMIT 1''',
                             (subject, app, default, target, target)).fetchone()
            calculator, applications, revision = row or (False, False, default)
            if update is not None:
                if update.get('revision') != str(revision):
                    raise ValueError('Tool access changed. Reopen settings.')
                calculator, applications = update.get('calculator'), update.get('applications')
                if type(calculator) is not bool or type(applications) is not bool:
                    raise ValueError('Choose valid browser tools.')
                revision = uuid.uuid4()
                db.execute('''INSERT INTO webos_assistant.browser_tools
                    (subject,app,thread,calculator,applications,revision) VALUES (%s,%s,%s,%s,%s,%s)
                    ON CONFLICT(subject,app,thread) DO UPDATE SET calculator=excluded.calculator,
                    applications=excluded.applications, revision=excluded.revision''',
                    (subject, app, target, calculator, applications, revision))
            return dict(calculator=calculator, applications=applications, revision=str(revision))
