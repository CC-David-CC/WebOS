"""Offline AI Chat provider and browser boundary tests. No model, Files or web service."""
from contextlib import nullcontext
from copy import deepcopy
from hashlib import sha256
import json
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from webos_compute import ai_chat, browser_tools as ai

PATH = 'Audio/Lantern 12.WaV'
REQUEST = 'Please convert Audio/Lantern 12.WaV to FLAC.'
TARGET = (PATH, 'flac')
ARGS = dict(path=PATH, revision=4, format='flac')
NAME = 'browser_files_review-convert_11'


def listing():
    key = str(uuid4())
    cmd = dict(id='review-convert', appId='files', windowId='4', description='PRIVATE',
               parameters=ai._conversion_schema())
    prior = [dict(cmd, id='inspect-folder',parameters=dict(type='object',properties=dict(query={}))) for _ in range(11)]
    return dict(id=key, commands=prior+[cmd], conversionConsent=1,conversionWrapper=1,
                convertOffers=[dict(index=11,revision=4,digest=sha256((key+'\0'+PATH).encode()).hexdigest())])


class Conversion(unittest.TestCase):
    def test_exact_request(self):
        parse = ai.requested_conversion
        self.assertEqual(parse(REQUEST),TARGET)
        self.assertEqual(parse('Could you convert "A.FLAC" to .wav in Files?'), ('A.FLAC','wav'))
        for text in ('Convert a.wav to wav','convert the last one','convert A or B.wav to flac',
                     'convert x.wav to flac and save','if possible convert a.wav to flac',
                     'convert http://example.invalid/track.wav to flac','convert ../a.wav to flac',
                     'convert other.wav a.wav to flac','convert a --args x.wav to flac',
                     'Do not convert x.wav to flac', 'Explain how to convert x.wav to FLAC',
                     'Convert x.wav to FLAC\n', None):
            self.assertIsNone(parse(text), text)

    def test_wrong_capability_index_window_offer_or_schema(self):
        check = ai.conversion_offer
        value = listing()
        self.assertEqual(check(value,TARGET),(11,ARGS))
        self.assertIsNone(check(value,(PATH.lower(),'flac')))
        offer = value['convertOffers'][0]
        cmd = value['commands'][-1]
        for changed in (dict(conversionConsent=True), dict(conversionConsent=2), dict(other=True),
                        dict(convertOffers=[offer,offer]),dict(convertOffers=[]),
                        dict(convertOffers=[offer]*51),dict(commands=[cmd,cmd]),
                        *[dict(convertOffers=[dict(offer,**x)]) for x in (
                            dict(index=0),dict(index=11.0),dict(revision=True),dict(revision=2**53),
                            dict(bytes='PRIVATE'),dict(digest='wrong'),dict(digest='a'*64))]):
            self.assertIsNone(check(dict(value,**changed),TARGET))
        for bad in (dict(appId='other'),dict(windowId='new'),dict(windowId=None),dict(extra=''),
                    dict(parameters=dict(cmd['parameters'],additionalProperties=0)),
                    dict(parameters=dict(cmd['parameters'],required=['revision','format']))):
            copy = deepcopy(value)
            copy['commands'][-1].update(bad)
            self.assertIsNone(check(copy,TARGET))
        for bad in (dict(path='track.flac'),dict(path='../track.wav'),dict(path='a:x.wav'),
                    dict(revision=4.0),dict(revision=True),dict(format='FLAC'),dict(name='other.flac'),
                    dict(args=[]),dict(url='https://example.invalid'),dict(outputName='x')):
            self.assertFalse(ai.valid_file_args('review-convert',dict(ARGS,**bad)))
        self.assertFalse(ai.valid_file_args('review-open',dict(path=PATH,revision=4)))
        self.assertFalse(ai.valid_file_args('unknown',{}))
        self.assertIn('error',ai.files_result('unknown',{},dict(entries=[],revision=2,total=0,directory='')))

    def setUp(self):
        self.id = str(uuid4())
        self.actor = dict(subject='owner',scope='owner/'+self.id,sid='s',turn=str(uuid4()))
        self.payload = dict(model=ai_chat.MODEL,_wordcraft=self.actor,_chat=dict(id=self.id,owner='owner'),
                            _conversion_live=ai.ConversionReview(lambda:True, float("inf"), 100),messages=[dict(role='assistant',content='PRIVATE history'),
                            dict(role='user',content=REQUEST)])
        self.listing = listing()
        self.policy = dict(applications=True,revision='v1',calculator=False)
        self.ticket = ('socket','v1')
        self.replies = {'list':self.listing,'execute':{'status':'prepared'}}
        self.calls = []
        def rpc(identity,action,request,ticket,saved,inspect,blank,conversion):
            self.assertFalse(inspect or blank)
            self.assertEqual(saved,self.id)
            self.assertEqual(identity,('owner','s',self.id))
            self.assertTrue(conversion[0]())
            self.calls.append((action,request))
            return self.ticket,self.policy,self.replies[action]
        self.bridge = ai.BrowserTools(None,'test')
        self.bridge.rpc = rpc
        self.wc = Mock()
        self.wc.access.browser_tools = self.bridge
        self.wc.access.context.return_value = []
        self.enterContext(patch.object(ai_chat,'selection',return_value=ai_chat.MODEL))
        self.enterContext(patch.object(ai_chat,'route',return_value=nullcontext(('unused','mock'))))
        self.generate = self.enterContext(patch.object(ai_chat.chat_control,'generate'))

    def render(self, arguments=None, *, fn=NAME, finish='tool_calls', count=1):
        call = dict(type='function',id='x',function=dict(name=fn,arguments=arguments or json.dumps(ARGS)))
        self.generate.return_value=dict(choices=[dict(finish_reason=finish,message=dict(
            content='PRIVATE saved!',tool_calls=[call]*count))])
        return ai_chat.render(self.payload,wordcraft=self.wc)['text']

    def test_prepare_only_no_private_data(self):
        self.assertIn('options are ready',self.render())
        body = self.generate.call_args.args[1]
        self.assertEqual([t['function']['name'] for t in body['tools']],[NAME])
        self.assertNotIn('PRIVATE',json.dumps(body))
        self.assertNotIn(self.listing['convertOffers'][0]['digest'],json.dumps(body))
        self.assertEqual([op for op,_ in self.calls],['list','execute'])
        self.assertEqual(self.calls[1][1],dict(id=self.listing['id'],index=11,args=ARGS,turn=self.calls[0][1]['turn']))
        self.wc.prepare.assert_not_called()

    def test_disabled_invalid_old_or_background_never_generate(self):
        for key in ('conversionConsent','conversionWrapper','convertOffers'):
            original=self.listing.pop(key)
            self.assertEqual(self.render(),ai.NO_CONVERSION)
            self.listing[key]=original
        self.policy['applications']=False
        self.assertEqual(self.render(),ai.NO_CONVERSION)
        self.policy['applications']=True
        self.actor['tool_draft']=str(uuid4())
        self.assertEqual(self.render(),ai.NO_CONVERSION)
        del self.actor['tool_draft']
        self.payload['_conversion_live'] = lambda:True
        self.assertEqual(self.render(),ai.NO_CONVERSION)
        self.payload.pop('_conversion_live')
        self.assertEqual(self.render(),ai.NO_CONVERSION)
        self.generate.assert_not_called()

    def test_reject_unstructured_extra_duplicate_wrong_revision_or_path(self):
        for options in (dict(finish='length'),dict(fn='other'),dict(count=2),dict(count=0),
                        dict(arguments='{"path":"x",'+json.dumps(ARGS)[1:]),
                        *(dict(arguments=json.dumps(dict(ARGS,**change))) for change in (
                            dict(revision=3),dict(path=PATH.lower()),dict(output='x.flac'),dict(args=['-v'])))):
            self.assertEqual(self.render(**options),ai.NO_CONVERSION)
        self.assertFalse(any(action=='execute' for action,_ in self.calls))

    def test_unknown_and_cancelled_result(self):
        for result in ({'status':'prepared','path':'PRIVATE'},{'status':'saved'},None,dict(error='PRIVATE')):
            self.replies['execute']=result
            self.assertEqual(self.render(),'Files could not confirm the outcome. Check the app before retrying.')
        self.replies['execute']=dict(status='cancelled')
        self.assertEqual(self.render(),'Files request cancelled.')
