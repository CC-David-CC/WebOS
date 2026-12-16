"""Isolated second turn through the gateway and broker. No inference or real Files."""
from contextlib import nullcontext
import hashlib
import json
import unittest
from unittest.mock import Mock, patch
import uuid

from webos_compute import ai_chat
from webos_compute.browser_tools import BrowserTools, NO_REVIEW, requested_review

REQUEST = ('Please open the single .txt file you just listed in Text Editor. '
           'Use the Files review-open command with that exact path and numeric revision. '
           'Do not read its contents, modify it, or list again. Tell me whether it opened.')
NAME = 'browser_files_review-open_1'
PATH = 'Notes/Lantern-775.txt'


def structured(path=PATH,revision=4,name=NAME,raw=None):
    arguments = raw if raw is not None else json.dumps(dict(path=path,revision=revision))
    return {'type':'function','id':'call_1','function':dict(name=name,arguments=arguments)}


class ExplicitReview(unittest.TestCase):
    def setUp(self):
        self.thread = str(uuid.uuid4())
        self.actor = dict(subject='alice',sid='browser',scope='alice/'+self.thread)
        self.ticket = ('socket','revision')
        self.commands = [
            dict(appId='files', windowId='42', id='inspect-folder',
                 parameters=dict(type='object',properties={'query':{}})),
            dict(appId='files', windowId='42', id='review-open',description='UNTRUSTED',
                 parameters=dict(type='object',properties={'path':{},'revision':{}})),
        ]
        snapshot = str(uuid.uuid4())
        digest = hashlib.sha256((snapshot+'\0'+PATH).encode()).hexdigest()
        self.listing = dict(id=snapshot, commands=self.commands,
                            reviewOffer=dict(index=1,revision=4,digest=digest))
        self.policy = dict(applications=True,calculator=False)
        self.reply = dict(status='opened',path=PATH)
        self.executed = []
        def rpc(identity,action,request,ticket,saved):
            self.assertEqual(identity, ('alice','browser',self.thread))
            self.assertEqual(saved,self.thread)
            if action=='list':
                self.turn = request['turn']
                return self.ticket,self.policy,self.listing
            self.assertEqual(action,'execute')
            self.assertEqual(ticket,self.ticket)
            self.executed.append(request)
            return self.ticket,self.policy,self.reply
        bridge = BrowserTools(None,'fixture')
        bridge.rpc = rpc
        self.wordcraft = Mock()
        self.wordcraft.access.context.return_value = []
        self.wordcraft.access.assistant.options.return_value = dict(search=False,preferences=False)
        self.wordcraft.access.browser_tools = bridge
        self.wordcraft.prepare.side_effect = lambda scope,msg: ({},[dict(role='system',content=''),*msg],None)
        self.enterContext(patch.object(ai_chat,'selection',return_value=ai_chat.MODEL))
        self.enterContext(patch.object(ai_chat,'route',return_value=nullcontext(('unused','mock'))))
        self.generate = self.enterContext(patch.object(ai_chat.chat_control,'generate'))

    def complete(self, text=REQUEST, calls=None, content='Opened the file.', finish='stop'):
        self.generate.reset_mock()
        self.generate.return_value = dict(choices=[dict(message=dict(content=content,tool_calls=calls),
                                                       finish_reason=finish)])
        payload = dict(model=ai_chat.MODEL,_chat={'owner':'alice','id':self.thread},_wordcraft=self.actor,messages=[
            dict(role='user',content='List Lantern files.'),
            dict(role='assistant',content='Files listed Notes/Lantern-775.txt, folder revision 4.'),
            dict(role='user',content=text)])
        result=ai_chat.render(payload,wordcraft=self.wordcraft)
        self.assertLessEqual(self.generate.call_count,1)
        return result['text']

    def test_saved_followup_forces_only_the_live_offer(self):
        for text in (REQUEST,'Open the only text file.', 'Could you open the .txt file you just listed?',
                     'Open the listed .txt file.', 'Please open '+PATH+' in Text Editor.'):
            self.executed.clear()
            self.assertIn('opened the file',self.complete(text,[structured()]))
            body=self.generate.call_args.args[1]
            self.assertEqual(body['tool_choice'],{'type':'function','function':{'name':NAME}})
            self.assertEqual([t['function']['name'] for t in body['tools']],[NAME])
            self.assertFalse(body['parallel_tool_calls'])
            for private in ('UNTRUSTED',PATH,self.listing['reviewOffer']['digest']):
                self.assertNotIn(private,json.dumps([body['tools'],body['messages'][0]]))
            self.assertEqual(self.executed,[dict(id=self.listing['id'],index=1,turn=self.turn,
                                                args=dict(path=PATH,revision=4))])

    def test_no_text_recovery_or_replay(self):
        for content in ('It opened.',json.dumps(structured()),'<tool_call>'+json.dumps(structured())+'</tool_call>'):
            self.assertEqual(self.complete(content=content),NO_REVIEW)
            self.assertEqual(self.generate.call_count,1)
        for calls in ([structured('Other/Lantern-775.txt')],[structured(revision=5)],
                      [structured(revision=True)],[structured(revision=4.0)],[structured(name='browser_other')],
                      [structured(raw='{"path":"other","path":"Notes/Lantern-775.txt","revision":4}')],
                      [structured(raw='[1]')],[structured(raw='{} trailing')],[None],
                      [structured(),structured()]):
            self.assertEqual(self.complete(calls=calls),NO_REVIEW)
        self.assertEqual(self.complete(calls=[structured()],finish='length'),NO_REVIEW)
        self.assertEqual(self.executed,[])

    def test_name_alone_does_not_select_a_different_folder(self):
        for text in ('Open Other/Lantern-775.txt','Open Lantern-775.txt','Open Notes/lantern-775.txt'):
            self.assertEqual(self.complete(text,[structured()]),NO_REVIEW)
            self.assertFalse(self.generate.called)
        for offer in (None,{},dict(self.listing['reviewOffer'],index=0),dict(self.listing['reviewOffer'],revision=True)):
            self.listing['reviewOffer']=offer
            self.assertEqual(self.complete(calls=[structured()]),NO_REVIEW)
            self.assertFalse(self.generate.called)
        self.assertEqual(self.executed,[])

    def test_unrelated_and_non_authorizing_messages(self):
        for text in ('Do not open the listed .txt file.', 'If possible, open the only text file.',
                     'Open the only text file if it is safe.', 'What would happen if you open the only text file?',
                     'Open a file.', 'Tell me how to open the listed .txt file.', '"Open the only text file."',
                     'Open A.txt and B.txt','Open file.txt or another one','Open budget.pdf',
                     'Open the listed .txt file and read it.', 'Open the files.', 'Explain review-open.'):
            self.assertIsNone(requested_review(text),text)
            self.assertEqual(self.complete(text,content='Ordinary discussion.'),'Ordinary discussion.')
            self.assertNotIn('tool_choice',self.generate.call_args.args[1])
        self.assertEqual(self.executed,[])

    def test_no_approval_or_no_authority(self):
        for reply,expected in ((dict(status='cancelled'),'cancelled'),
                               (dict(status='stale',path=PATH),'different version'),
                               (None,'interrupted')):
            self.reply=reply
            self.executed.clear()
            self.assertIn(expected,self.complete(calls=[structured()]))
            self.assertEqual(len(self.executed),1)
        self.policy['applications']=False
        self.assertEqual(self.complete(calls=[structured()]),NO_REVIEW)
        self.assertFalse(self.generate.called)
        self.wordcraft.access.browser_tools=None
        self.assertEqual(self.complete(calls=[structured()]),NO_REVIEW)
        self.assertFalse(self.generate.called)
