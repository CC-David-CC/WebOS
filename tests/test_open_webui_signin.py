"""Exercise the packaged WebOS sign-in route without a chat service."""
import ast
import os
from pathlib import Path
import secrets
import sys
from tempfile import TemporaryDirectory
import time
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from contextlib import nullcontext

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'


def module(name, **values):
    item = ModuleType(name)
    vars(item).update(values)
    return item


class SignInTest(unittest.IsolatedAsyncioTestCase):
    async def test_private_exchange(self):
        directory = Mock()
        directory.active_session.side_effect = lambda sub, sid: (sub, sid) == ('member', 'current')
        directory.subject_for_username.side_effect = lambda name: 'member' if name == 'testqa' else None
        modules = {
            'webos_accounts.directory': module('directory', registered_directory=lambda _: nullcontext(directory)),
            'webos_storage.policy': module('policy', Denied=PermissionError),
            'webos_storage.transfers': module('transfers', AllowanceExceeded=Exception),
            'webos_compute.ai_chat': module('ai_chat', MODEL=None, LEGACY_MODEL=None, normalize=None),
            'webos_compute.jobs': module('jobs', ComputeUnavailable=Exception, QueueUnavailable=Exception),
        }
        with TemporaryDirectory() as tmp, patch.dict(sys.modules, modules), patch.dict(os.environ, {
            'WEBOS_OPEN_WEBUI_ORIGIN': 'https://example.invalid', 'CREDENTIALS_DIRECTORY': tmp
        }, clear=True):
            for name in ('ai_chat_sso', 'open_webui_sso'):
                sys.modules.pop(name, None)
            key = secrets.token_bytes(32)
            (Path(tmp) / 'open-webui-key').write_bytes(key)
            app = web.Application()
            chat = SimpleNamespace()
            scope = dict(os=os, Path=Path, accounts=None, app=app, ai_chat=chat, inference=SimpleNamespace(store=None))
            server = (SCRIPTS / 'run_development.py').read_text()
            launch, = [node for node in ast.walk(ast.parse(server)) if isinstance(node, ast.If)
                       and "resource == 'open-webui'" in ast.unparse(node.test)]
            self.assertIn('ai_chat.open_webui.issue(principal, request)', ast.unparse(launch))
            setup, = [node for node in ast.walk(ast.parse(server)) if isinstance(node, ast.If)
                      and ast.unparse(node.test) == "inference is not None and os.getenv('WEBOS_OPEN_WEBUI_ORIGIN')"]
            builder = (SCRIPTS / 'package_viewer_backend.py').read_text()
            self.assertIn("(out / 'open_webui_sso.py').write_bytes(git('.', 'show', 'HEAD:scripts/open_webui_sso.py'))", builder)
            sys.path.insert(0, str(SCRIPTS))
            try:
                register = compile(ast.Module(body=[setup], type_ignores=[]), '<setup>', 'exec')
                exec(register, dict(scope, inference=None))
                self.assertFalse(hasattr(chat, 'open_webui'))
                with patch.dict(os.environ, {'WEBOS_OPEN_WEBUI_ORIGIN': ''}):
                    exec(register, scope)
                self.assertFalse(hasattr(chat, 'open_webui'))
                exec(register, scope)
            finally:
                sys.path.pop(0)
            bridge = chat.open_webui
            bridge.credential = Mock(return_value='fixture')

            def issue(kind='registered', name='testqa', sid='current', ttl=60):
                principal = SimpleNamespace(kind=kind, sub='member', sid=sid, deadline=time.time()+ttl)
                return bridge.issue(principal, dict(resource='open-webui', operation='launch', username=name))

            for args in [dict(kind='guest'), dict(name='other'), dict(sid='closed'), dict(ttl=-1)]:
                with self.assertRaises(PermissionError):
                    issue(**args)
            self.assertFalse(bridge.tickets)
            async with TestClient(TestServer(app, host='127.0.0.1')) as client:
                async def exchange(body, status, authorized=True):
                    headers = {'Authorization': 'Bearer '+key.hex()} if authorized else {}
                    async with client.post('/internal-open-webui/session', json=body, headers=headers) as result:
                        self.assertEqual(result.status, status)
                        if status == 200:
                            self.assertEqual(result.headers['Cache-Control'], 'no-store')
                            return await result.json()

                public = issue()
                self.assertEqual(set(public), {'origin', 'ticket'})
                ticket = {'ticket': public['ticket']}
                await exchange(ticket, 403, False)
                await exchange({'ticket': 'short'}, 400)
                bridge.credential.assert_not_called()
                grant = await exchange(ticket, 200)
                self.assertEqual(grant['key'], 'fixture')
                await exchange(ticket, 401)
                session = {'session': grant['session']}
                self.assertEqual(await exchange(session, 200), {'subject': 'member', 'name': 'testqa'})
                directory.active_session.side_effect = lambda *_: False
                await exchange(session, 401)
                bridge.credential.assert_called_once_with('member')


if __name__ == '__main__':
    unittest.main()
