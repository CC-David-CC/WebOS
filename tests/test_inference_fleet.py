import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock,patch
from uuid import uuid4

from webos_inference import catalog, continuations, fleet_jobs
from webos_inference.store import InferenceError


class TestFleet(unittest.IsolatedAsyncioTestCase):
    def test_dynamic_cpu(self):
        key = {"owner":"alice"}
        name = "qwen4-lab-1-cpu"
        group = {"deployments":["private"],"hardware":"New CPU"}
        api = SimpleNamespace(worker_groups={name:group}, transfer_profiles={name:"cuda"},
                              transfer_owners={"pilot"}, cache_ports={}, fleet_enabled=True)
        result = catalog.describe(api,key,name,group,{name:{"input":20}})
        self.assertNotIn("private",str(result))
        info = result["webos"]
        self.assertEqual((info["source"],info["host"],info["max_output_tokens"]),("qwen4-lab-1-gpu","lab-1",128))
        self.assertFalse(info["transfer"])
        self.assertTrue(info["jobs"])
        group["maintenance"]=True
        self.assertEqual(catalog.describe(api,key,name,group,{})["webos"]["slots"],0)

    async def test_anchor_stays_fixed(self):
        job = {"snapshot":{"quote":{"turn":"old"},"slot":"first","version":"one"}}
        with patch.object(continuations,"quote",new=AsyncMock()) as live:
            selected = await continuations.selected(None,None,None,{},job)
            self.assertEqual(selected,({"turn":"old"},"first","one"))
            live.assert_not_called()

    async def test_exclusive_claims(self):
        parent = uuid4()
        api = SimpleNamespace(fleet_enabled=True,store=None)
        job = dict(parent=parent,target="fake",cancelled=False,expired=False,request_id=None,kind="cpu")
        for change in (dict(expired=True),dict(cancelled=True),dict(request_id=uuid4()),dict(parent=uuid4()),
                       dict(target="other"),dict(kind="btw")):
            with patch.object(fleet_jobs,"select",return_value=dict(job,**change)):
                with self.assertRaises(InferenceError):
                    await fleet_jobs.binding(api,{},uuid4(),parent,{"model":"fake"},False)
