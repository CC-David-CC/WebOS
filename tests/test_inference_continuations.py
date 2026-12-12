import hashlib
import unittest
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from uuid import uuid4

from webos_inference import InferenceAPI, InferenceError, continuations, metering, normalize

CPU, GPU = "qwen4-example-cpu", "qwen4-example-gpu"


class ContinuationTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        groups = {
            GPU: dict(deployments=["g0", "g1"], cache_ports=[30101, 30102]),
            CPU: dict(deployments=["c0", "c1"], cpu_ports=[30103, 30104]),
        }
        meter = metering.Metering("test", b"t"*32, {
            slot: (name, b"w"*32) for name, g in groups.items() for slot in g["deployments"]
        })
        self.api = InferenceAPI(None, "http://localhost", "local", groups, meter=meter, metered_models=groups)
        self.api.client = AsyncMock()
        self.parent, self.thread = uuid4(), uuid4()
        self.body, _ = normalize(dict(model=CPU, messages=[dict(role="user", content="hi")]), groups)

    async def prepare(self, thread, tip=None):
        await continuations.prepare(self.api, "owner", thread, self.parent, tip, self.body)

    async def test_bound_to_parent_slot_account_and_exact_request(self):
        with patch("webos_inference.cache.contact", AsyncMock(side_effect=[{}, {"automatic": {"tokens": 20}}])):
            await self.prepare(self.thread)
        key = self.body.pop("prompt_cache_key")
        scope = self.api.meter.cache_scope("owner", self.parent, "g1")
        self.assertNotEqual(scope, self.api.meter.cache_scope("other", self.parent, "g1"))
        digest = hashlib.sha256(metering.encode(self.body)).hexdigest()
        self.assertEqual(key, f"pcc-read-v1.{scope}.automatic.{digest}")
        self.assertEqual(self.body["max_tokens"], 128)

    async def test_no_cold_or_unmetered_fallback(self):
        with patch("webos_inference.cache.contact", AsyncMock(return_value={})):
            for thread in (None, self.thread):
                with self.assertRaises(InferenceError) as error:
                    await self.prepare(thread)
                self.assertEqual(error.exception.status, 409)
        self.api.client.post.assert_not_awaited()

    async def test_named_source(self):
        tip = str(uuid4())
        with patch("webos_inference.cache.contact", AsyncMock(side_effect=[{"named":{"tokens":8}}, {}])):
            await self.prepare(self.thread, (tip, "pcc-tip-v1.use.key"))
        key = self.body["prompt_cache_key"]
        self.assertIn(self.api.meter.cache_scope("owner", tip, "g0") + ".named.", key)

    async def test_auth_and_physical_placement(self):
        self.api.cpu_busy.add("c0")
        self.api.client.post.return_value = Mock(status=200, headers={"x-pcc-slot":"c1"})
        self.assertEqual((await self.api.upstream(self.body))[1], CPU)
        call = self.api.client.post.await_args
        self.assertEqual(call.args[0], "http://127.0.0.1:30104/v1/chat/completions")
        self.assertEqual(call.kwargs["headers"]["Authorization"],
                         "Bearer " + metering.sign(b"w"*32, "cpu-http-v1", "c1"))
        self.api.client.post.return_value = Mock(status=200, headers={"x-pcc-slot":"c0"})
        with self.assertRaises(InferenceError):
            await self.api.upstream(self.body)
        self.assertEqual(self.api.cpu_busy, {"c0"})

    async def test_streamed_cpu_is_not_redispatched(self):
        self.api.client.post.return_value = Mock(status=409, headers={"x-pcc-slot":"c0"})
        with self.assertRaises(InferenceError) as error:
            await self.api.upstream(dict(self.body, stream=True), pinned=True)
        self.assertEqual(error.exception.status, 409)
        self.api.client.post.assert_awaited_once()

    async def test_affinity_then_idle_rotation(self):
        self.enterContext(patch.object(continuations, "inspect_reader", return_value=None))
        async def send(tag, expected):
            self.api.client.post.return_value = Mock(status=200, headers={"x-pcc-slot": expected})
            payload = dict(self.body, prompt_cache_key="bound.pcc-read-v1." + tag*64 + ".automatic.sig")
            await self.api.upstream(payload)

        await send("a", "c0")
        await send("a", "c0")
        await send("b", "c1")
        await send("c", "c0")
        await send("b", "c1")

    async def test_rediscover_profiles_after_restart_and_recheck_slot_availability(self):
        slots = self.api.worker_groups[CPU]
        key = "bound.pcc-read-v1." + "a"*64 + ".automatic.signature"
        plain = dict(self.body, prompt_cache_key=key)
        fork = dict(plain, pcc_branch=dict(prepare=dict(version="v2")))

        async def check(api, slot, scope, version):
            self.assertEqual(scope, "a"*64)
            self.assertIn(version, ("v2", ""))
            return dict(parent=8000, btw=790 if slot=="c0" else 0, branch=990 if slot=="c1" else 0)

        with patch.object(continuations, "inspect_reader", side_effect=check):
            for req, target in [(fork,"c1"), (plain,"c0"), (fork,"c1")]:
                self.api.client.post.return_value = Mock(status=200, headers={"x-pcc-slot":target})
                await continuations.dispatch(self.api, slots, req, {})
        self.assertEqual(self.api.client.post.await_count, 3)

        async def concurrent(*args):
            self.api.cpu_busy.add("c1")
            return await check(*args)

        with patch.object(continuations, "inspect_reader", side_effect=concurrent):
            self.api.client.post.return_value = Mock(status=200, headers={"x-pcc-slot":"c0"})
            await continuations.dispatch(self.api, slots, fork, {})
            self.assertEqual(self.api.cpu_busy, {"c1"})

    async def test_inventory_checks_owner_current_file_and_discloses_only_totals(self):
        turn = str(uuid4())
        self.api.cpu_busy = {"c1"}
        reply = AsyncMock(status=200, headers={"x-pcc-slot":"c0"})
        reply.json.return_value = dict(parent=8500, btw=790, branch=1002)
        post = MagicMock()
        post.return_value.__aenter__.return_value = reply
        self.api.client.post = post
        copies = {"g1":dict(version="v2",tokens=8500)}
        with patch.object(continuations, "latest", return_value=dict(slot="g1", turn_id=turn, cpu=CPU)):
            async def inspect():
                return await continuations.ram_status(self.api, "owner", self.parent, copies)
            self.assertIsNone(await continuations.ram_status(self.api, "owner", self.parent, {}))
            self.assertEqual(await inspect(), dict(worker=CPU, turn=turn, checked=1, total=2,
                                                   parent=8500, btw=790, branch=1002))
            post.assert_called_once()
            args = post.call_args
            self.assertEqual(args.args[0], "http://127.0.0.1:30103/internal/pcc-ram")
            scope = self.api.meter.cache_scope("owner", self.parent, "g1")
            self.assertEqual(args.kwargs["json"],dict(scope=scope, version="v2"))
            self.assertFalse(args.kwargs["allow_redirects"])
            for bad in [dict(parent=1), dict(btw=True), dict(branch=1280), dict(secret="other")]:
                with patch.dict(reply.json.return_value, bad):
                    self.assertEqual((await inspect())["checked"], 0)
            reply.headers["x-pcc-slot"] = "c1"
            self.assertEqual((await inspect())["checked"], 0)
            post.side_effect = TimeoutError()
            self.assertEqual((await inspect())["checked"], 0)

    async def test_quote_and_bound_preparation(self):
        row = dict(slot="g0", cpu=CPU, worker_group=GPU, turn_id=str(uuid4()),
                   ram=35, disk=70, fresh=350, accepted=700, input_premium=0, output_premium=0)
        payload, _ = normalize(dict(model=CPU, messages=[dict(role="user",
            content="Prepare Qcodex CPU side instructions.")], max_tokens=1, temperature=0),
            self.api.worker_groups)
        data = dict(automatic=dict(version="1-2-3-4", tokens=8497))
        with patch.object(continuations, "latest", return_value=row), patch(
                "webos_inference.cache.contact", AsyncMock(return_value=data)):
            quote, _, _ = await continuations.quote(self.api, "owner", self.parent)
            self.assertEqual((quote["disk_cc"], quote["ram_cc"], quote["hold_cc"]), (872, 574, 3252))
            order = dict(thread=str(self.parent), turn=row["turn_id"], quote=quote["quote"], max_cc=3252)
            for field, value in (("turn", str(uuid4())), ("thread", str(uuid4())),
                                 ("max_cc", 3251), ("max_cc", True), ("quote", "")):
                with self.assertRaises(InferenceError):
                    await continuations.prepare_terminal(self.api, "owner", self.parent, payload,
                                                         dict(order, **{field: value}))
            for user in ("other",):
                with self.assertRaises(InferenceError):
                    await continuations.prepare_terminal(self.api, user, self.parent, payload, order)
            data["automatic"]["version"] = "replacement"
            with self.assertRaises(InferenceError):
                await continuations.prepare_terminal(self.api, "owner", self.parent, payload, order)
            data["automatic"]["version"] = "1-2-3-4"
            await continuations.prepare_terminal(self.api, "owner", self.parent, payload, order)
            self.assertEqual(payload["pcc_prefill"], dict(tokens=8497, version="1-2-3-4"))
            key = payload.pop("prompt_cache_key")
            self.assertTrue(key.endswith(hashlib.sha256(metering.encode(payload)).hexdigest()))

    async def test_terminal_branch_is_bound_to_one_automatic_save(self):
        turn = str(uuid4())
        messages = [dict(role="assistant", content="READY"),
                    dict(role="developer", content="<side_conversation>Read-only"),
                    dict(role="user", content="Side conversation boundary.\nRules" + continuations.BRANCH + turn),
                    dict(role="developer", content="Read only"), dict(role="user", content="Question")]
        self.body.update(messages=messages, tools=[{"type":"function"}], max_tokens=200)
        q = dict(model=CPU, turn=turn, saved_tokens=12345)
        with patch.object(continuations, "branch_source", return_value=self.parent), patch.object(
                continuations, "quote", AsyncMock(return_value=(q,"g1","v1"))) as lookup:
            for parent, tip in ((None, None), (self.parent, ("id", "other"))):
                with self.assertRaises(InferenceError):
                    await continuations.prepare(self.api, "owner", self.thread, parent, tip, self.body)
            lookup.assert_not_awaited()
            for field, value in [("turn",str(uuid4())), ("model","another-cpu")]:
                with patch.dict(q, {field:value}), self.assertRaises(InferenceError):
                    await self.prepare(self.thread)
            await self.prepare(self.thread)
            lookup.assert_awaited_with(self.api, "owner", self.parent, target=CPU)
        key = self.body.pop("prompt_cache_key")
        scope = self.api.meter.cache_scope("owner", self.parent, "g1")
        self.assertEqual(key, f"pcc-read-v1.{scope}.automatic.{hashlib.sha256(metering.encode(self.body)).hexdigest()}")
        self.assertEqual(self.body["pcc_branch"], dict(tokens=12345, version="v1", side=1))
        self.assertNotIn("tools", self.body)
        self.assertEqual(self.body["max_tokens"], 128)
        self.assertEqual(messages[2]["content"], "Side conversation boundary.\nRules")
        self.assertEqual(messages[3]["content"], "Read only")

    async def test_branch_preparation_checks_the_upper_bound_and_current_quote(self):
        row = dict(slot="g0", cpu=CPU, worker_group=GPU, turn_id=str(uuid4()),
                   ram=35, disk=70, fresh=350, accepted=700, input_premium=0, output_premium=0)
        data = dict(automatic=dict(version="v1", tokens=30279))
        with patch.object(continuations, "latest", return_value=row), patch(
                "webos_inference.cache.contact", AsyncMock(return_value=data)):
            quote, _, _ = await continuations.quote(self.api, "owner", self.parent)
            branch = quote["branch"]
            self.assertEqual((branch["max_new_tokens"], branch["hold_cc"]), (1151, 11002))
            self.assertNotEqual(branch["quote"], quote["quote"])

            async def submit(limit=11002, signature=branch["quote"], owner="owner",
                             parent=self.parent, question="Prepare the saved CPU branch."):
                marker = continuations.BRANCH + row["turn_id"] + f" prepare {signature} {limit}"
                body = dict(model=CPU, stream=True, tools=[{"type":"function"}], messages=[
                    dict(role="assistant", content="READY"),
                    dict(role="developer", content="<side_conversation>Read-only"),
                    dict(role="user", content="Side conversation boundary.\nRules" + marker),
                    dict(role="developer", content="Permission change"),
                    dict(role="user", content=question)])
                await continuations.prepare(self.api, owner, self.thread, parent, None, body)
                return body

            for change in [dict(limit=11001), dict(limit=2400001), dict(signature=quote["quote"]),
                           dict(owner="other"), dict(parent=uuid4()), dict(question="A question")]:
                with self.assertRaises(InferenceError):
                    await submit(**change)
            data["automatic"]["version"] = "v2"
            with self.assertRaises(InferenceError):
                await submit()
            data["automatic"]["version"] = "v1"
            body = await submit()
            self.assertEqual(body["pcc_branch"], {"prepare":dict(tokens=30279, version="v1", side=1)})
            self.assertEqual(body["max_tokens"], 1)
            self.assertNotIn("tools", body)
            self.assertEqual(body["messages"][2]["content"], "Side conversation boundary.\nRules")
            key = body.pop("prompt_cache_key")
            self.assertTrue(key.endswith(hashlib.sha256(metering.encode(body)).hexdigest()))
            data["automatic"]["tokens"] = 320000
            quote, _, _ = await continuations.quote(self.api, "owner", self.parent)
            self.assertNotIn("branch", quote)

    def test_cpu_followup_requires_a_single_same_owner_source(self):
        store = MagicMock()
        db = store.transaction.return_value.__enter__.return_value
        turn, root = uuid4(), uuid4()
        db.execute.return_value.fetchone.return_value = {"worker_group": GPU}
        self.assertEqual(continuations.branch_source(store, "owner", self.parent, turn, CPU), self.parent)
        db.execute.return_value.fetchone.return_value = {"worker_group": CPU}
        for roots in ([], [{"codex_thread":root}, {"codex_thread":uuid4()}]):
            db.execute.return_value.fetchall.return_value = roots
            with self.assertRaises(InferenceError):
                continuations.branch_source(store, "owner", self.parent, turn, CPU)
        db.execute.return_value.fetchall.return_value = [{"codex_thread":root}]
        self.assertEqual(continuations.branch_source(store, "owner", self.parent, turn, CPU), root)
        self.assertEqual(db.execute.call_args.args[1], ("owner", turn, GPU))
