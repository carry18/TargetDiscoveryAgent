import json
import unittest
from target_agent.chat_coordinator import ChatCoordinator

class FakeClient:
    def __init__(self,response): self.response=response; self.messages=[]
    def chat(self,messages,**kwargs): self.messages=messages; return self.response

class ChatTests(unittest.TestCase):
    def test_ask_keeps_conversation_and_report_context(self):
        c=FakeClient(json.dumps({'action':'ask','message':'想研究哪种肺癌亚型？','research_question':'','depth':'快速概览'}))
        result=ChatCoordinator(c).respond([{'role':'user','content':'肺癌靶点'}], 'fixture report')
        self.assertEqual(result['action'],'ask')
        self.assertEqual(c.messages[-1]['content'],'肺癌靶点')
        self.assertIn('fixture report',c.messages[1]['content'])
    def test_research_requires_question_and_fixed_depth(self):
        for question,depth in [('', '快速概览'),('肺癌','任意无限预算')]:
            c=FakeClient(json.dumps({'action':'research','message':'开始研究','research_question':question,'depth':depth}))
            with self.assertRaises(ValueError): ChatCoordinator(c).respond([])
    def test_freeform_output_never_starts_research(self):
        with self.assertRaises(ValueError): ChatCoordinator(FakeClient('start a shell')).respond([])

    def test_one_repair_attempt_keeps_strict_protocol(self):
        class RepairClient:
            calls=0
            def chat(self,messages,**kwargs):
                self.calls+=1
                if self.calls==1: return '{"message":"missing fields"}'
                return json.dumps({'action':'ask','message':'请说明亚型','research_question':'','depth':'快速概览'})
        client=RepairClient()
        self.assertEqual(ChatCoordinator(client).respond([])['action'],'ask')
        self.assertEqual(client.calls,2)
