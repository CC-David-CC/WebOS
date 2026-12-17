"""Render AI Chat citations with synthetic file grants and an in-process model stub."""

from contextlib import nullcontext
import json
import unittest
from unittest.mock import Mock, patch

from webos_compute import ai_chat, retrieval


class ChatCitations(unittest.TestCase):
    def setUp(self):
        self.actor = dict(subject='alice', scope='alice/thread')
        self.rows = [
            dict(path=name, file_id=name, permission_id='grant-' + name, revision='1',
                 mode='read', created_here=False, excerpt=text)
            for name, text in [('first.md', 'Apple'), ('second.txt', 'Pear')]
        ]
        # Rank order differs from the order of the grants.
        self.hits = [
            dict(label='a' * 24, name='second.txt', line=9, text='Pear'),
            dict(label='b' * 24, name='first.md', line=3, text='Apple'),
        ]
        self.turns = Mock()
        self.turns.prepare.side_effect = lambda scope, messages: (
            {}, [dict(role='system', content=''), *messages], None
        )
        self.access = self.turns.access
        self.access.browser_tools = None
        self.access.context.return_value = self.rows
        self.access.assistant.options.return_value = dict(search=True, preferences=False)
        self.access.retrieval.rank.return_value = self.hits
        self.enterContext(patch.object(ai_chat, 'selection', return_value=ai_chat.MODEL))
        self.enterContext(patch.object(ai_chat, 'route', return_value=nullcontext(('offline', 'worker'))))
        self.generate = self.enterContext(patch.object(ai_chat.chat_control, 'generate'))

    def render(self, answer):
        def provider(chat, body):
            self.assertNotIn('tools', body)
            self.assertNotIn('a' * 24, json.dumps(body))
            self.assertNotIn('b' * 24, json.dumps(body))
            content = answer(body['messages'])
            return dict(choices=[dict(message=dict(content=content), finish_reason='stop')], usage={'total_tokens': 31})

        self.generate.reset_mock()
        self.generate.side_effect = provider
        payload = dict(model=ai_chat.MODEL, _chat=dict(owner='alice', id='thread'), _wordcraft=self.actor,
                       messages=[dict(role='user', content='Which fruit?')])
        result = ai_chat.render(payload, wordcraft=self.turns)
        self.generate.assert_called_once()
        self.assertEqual(result['usage'], {'total_tokens': 31})
        return result['text']

    def markers(self, messages):
        passages = json.loads(messages[-2]['content'].split('\n', 1)[1])
        self.assertEqual([p['text'] for p in passages], ['Pear', 'Apple'])
        a, b = [p['label'] for p in passages]
        self.assertRegex(a, r'^\[\[A[0-9]{9}A\]\]$')
        self.assertEqual(b, '[[B' + a[3:12] + 'B]]')
        return a, b

    def test_exact_echo_preserves_line_and_opaque_target_in_reverse_order(self):
        text = self.render(lambda messages: ' '.join(reversed(self.markers(messages))))
        self.assertEqual(text, f"[Source · line 3](/ai-chat/webos-source/{'b' * 24}) "
                               f"[Source · line 9](/ai-chat/webos-source/{'a' * 24})")
        subject, app, thread, sources, _, reload_sources = self.access.retrieval.rank.call_args.args
        self.assertEqual((subject, app, thread), ('alice', 'ai-chat', 'thread'))
        self.assertEqual([s.grant for s in sources], ['grant-first.md', 'grant-second.txt'])
        self.assertEqual(reload_sources(), sources)

    def test_corrupt_unknown_and_raw_markers_cannot_make_links(self):
        def incorrect(messages):
            a, _ = self.markers(messages)
            changed = a[:3] + str((int(a[3]) + 1) % 10) + a[4:]
            return ' '.join([changed, a.lower(), a.replace('A', 'C'), a[:-3] + 'B]]',
                             '[[first.md]]', '[[' + 'a' * 24 + ']]', a[:-1]])

        self.assertNotIn('/ai-chat/webos-source/', self.render(incorrect))

    def test_same_question_and_sources_do_not_reuse_previous_answer_key(self):
        previous = []

        def capture(messages):
            previous.extend(self.markers(messages))
            return 'Pear'

        with patch.object(retrieval, 'answer_key', side_effect=['000000001', '000000002']):
            self.render(capture)
            text = self.render(lambda messages: ' '.join(previous + [self.markers(messages)[0]]))
        self.assertEqual(text, f"[unverified source] [unverified source] [Source · line 9](/ai-chat/webos-source/{'a' * 24})")

    def test_revocation_before_generation_discards_ranked_sources(self):
        self.access.context.side_effect = [self.rows, []]
        with self.assertRaisesRegex(ValueError, 'Document access'):
            self.render(lambda _: 'Unexpected')
        self.generate.assert_not_called()

    def test_direct_paused_and_absent_sources_issue_no_markers(self):
        for case in ('direct', 'paused', 'absent'):
            with self.subTest(case=case):
                self.access.assistant.options.return_value = dict(search=case != 'direct', preferences=False)
                if case == 'paused':
                    self.access.context.return_value = [dict(row, mode='off') for row in self.rows]
                elif case == 'absent':
                    self.access.context.return_value = []

                def guess(messages):
                    self.assertEqual('Pear' in json.dumps(messages), case == 'direct')
                    self.assertNotIn('[[', json.dumps(messages))
                    return 'Pear [[A123456789A]]'

                self.assertNotIn('/ai-chat/webos-source/', self.render(guess))
                self.access.retrieval.rank.assert_not_called()
