"""Current models only, including restored conversations and automatic routing."""
from unittest import TestCase
from unittest.mock import patch
from webos_compute import chat_router as router, ai_chat


class CurrentModels(TestCase):
    def test_current_only(self):
        models = ['qwen4-' + host + '-' + processor
                  for host in ('llm-49', 'llm-60', 'r730') for processor in ('cpu', 'gpu')]
        config = dict(models=[router.MODEL, *models], auto={models[1]: 1}, base='http://localhost')
        with patch.object(router, 'catalog', return_value=config):
            for name in config['models']:
                self.assertEqual(router.selection(name), name)
            with patch.object(router, 'healthy', return_value=models[1]), router.route(router.MODEL) as (_, name):
                self.assertEqual(name, models[1])
            for old in ['qwen4-' + part for part in ('xslow', 'slow', 'fast', 'xfast')]:
                config['models'].append(old)
                for name in (old, old + '-compact', None, '', 'qwen4-unknown-gpu'):
                    with self.assertRaises(ValueError):
                        ai_chat.normalize({'model': name, 'messages': [{'role':'user','content':'Hi'}]})
                config['auto'][old] = 2
                with self.assertRaises(ValueError), router.route(router.MODEL):
                    self.fail('invalid automatic route')
