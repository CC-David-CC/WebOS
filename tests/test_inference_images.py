import base64
import io
import unittest
from unittest.mock import AsyncMock, Mock, patch

from PIL import Image

from webos_inference import InferenceAPI, normalize
from webos_inference.chat_tools import MAX_IMAGES, message_length
from webos_inference.store import InferenceError


ALIASES = ("qwen4-llm-49-cpu", "qwen4-llm-79-gpu", "qwen4-llm-49-gpu", "qwen4-llm-60-gpu", "qwen4-monitor-middle-gpu", "qwen4-r730-gpu")
TIER = "qwen4-llm-60-gpu"


def picture(fmt="PNG"):
    image = io.BytesIO()
    Image.new("RGB", (4, 3), "red").save(image, fmt)
    encoded = base64.b64encode(image.getvalue()).decode()
    return {"type": "image_url", "image_url": {"url": f"data:image/{fmt.lower()};base64,{encoded}"}}


def request(parts, model=TIER, role="user", **options):
    return normalize({"messages": [{"role": role, "content": parts}], "model": model, **options}, ALIASES)[0]


def tool_history(parts, call_id="call_image"):
    return [
        {"role": "user", "content": "Inspect the screenshot."},
        {"role": "assistant", "content": None, "tool_calls": [
            {"id": "call_image", "type": "function",
             "function": {"name": "view_image", "arguments": '{"path":"screen.png"}'}},
        ]},
        {"role": "tool", "tool_call_id": call_id, "content": parts},
    ]


class ImageInputTest(unittest.TestCase):
    def test_mixed_parts_and_accounting(self):
        first = picture()
        first["image_url"]["detail"] = "high"
        parts = [{"type": "text", "text": "aé"}, first, picture("JPEG"), {"type": "text", "text": "b"}]
        for stream in (True, False):
            msg = request(parts, stream=stream)["messages"][0]
            self.assertEqual(msg["content"], parts)
            self.assertEqual(message_length(msg), 3)
        for fmt in ("PNG", "JPEG", "WEBP", "GIF"):
            parts = [picture(fmt)]
            msg = request(parts)["messages"][0]
            self.assertEqual(msg["content"], parts)
            self.assertEqual(message_length(msg), 0)

    def test_alias_before_capacity_and_user_role(self):
        for tier in ALIASES:
            if tier in ("qwen4-llm-49-cpu", "qwen4-r730-gpu"):
                with self.subTest(tier=tier), self.assertRaisesRegex(InferenceError, "explicitly selecting"):
                    request([picture()], model=tier)
            else:
                parts = [picture()]
                self.assertEqual(request(parts, model=tier)["messages"][0]["content"], parts)
            self.assertEqual(request([{"type": "text", "text": "hello"}], model=tier)["messages"][0]["content"], "hello")
        for role in ("developer", "assistant", "system"):
            with self.subTest(role=role), self.assertRaisesRegex(InferenceError, "user messages"):
                request([picture()], role=role)

    def test_matched_tool_images_preserve_order_and_accounting(self):
        parts = [picture(), {"type": "text", "text": "caption"}, picture("JPEG")]
        history = tool_history(parts)
        for model in ("qwen4-llm-49-gpu", "qwen4-llm-60-gpu"):
            for stream in (True, False):
                with self.subTest(model=model, stream=stream):
                    payload, _ = normalize({"messages": history, "model": model, "stream": stream}, ALIASES)
                    self.assertEqual(payload["messages"], history)
                    self.assertEqual(message_length(payload["messages"][-1]), len("caption"))

    def test_tool_images_require_a_pending_call(self):
        matched = tool_history([picture()])
        unmatched = tool_history([picture()], call_id="call_other")
        for history in (unmatched, [matched[-1]], [*matched, matched[-1]]):
            with self.assertRaisesRegex(InferenceError, "pending tool call ID"):
                normalize({"messages": history, "model": TIER}, ALIASES)

    def test_tool_images_share_validation_and_request_limits(self):
        image = picture()
        malformed = {"type": "image_url", "image_url": {"url": "data:image/png;base64,###"}}
        for parts, message in (([malformed], "Invalid image data"), ([image] * MAX_IMAGES, "at most")):
            history = tool_history(parts)
            history[0]["content"] = [image]
            with self.assertRaisesRegex(InferenceError, message):
                normalize({"messages": history, "model": TIER}, ALIASES)
        history = tool_history([image])
        history[0]["content"] = [image]
        with patch("webos_inference.chat_tools.MAX_REQUEST_PIXELS", 20):
            with self.assertRaisesRegex(InferenceError, "megapixel"):
                normalize({"messages": history, "model": TIER}, ALIASES)
        with self.assertRaisesRegex(InferenceError, "explicitly selecting"):
            normalize({"messages": history, "model": "qwen4-llm-49-cpu"}, ALIASES)

    def test_invalid_image(self):
        image = picture()["image_url"]
        for value in ("image.png", {}, {"url": "https://example.com/picture.png"}, {"url": "file:///image.png"},
                      {"url": "data:image/png;base64,###"}, {"url": "data:image/png;base64,YWJj"},
                      {"url": image["url"].replace("image/png", "image/jpeg")}, dict(image, detail="bogus")):
            with self.subTest(value=value), self.assertRaises(InferenceError):
                request([{"type": "image_url", "image_url": value}])

    def test_limits_across_messages(self):
        self.assertEqual(MAX_IMAGES, 64)
        image = picture()
        history = tool_history([image] * (MAX_IMAGES - 1))
        history[0]["content"] = [image]
        payload, _ = normalize({"model": TIER, "messages": history}, ALIASES)
        self.assertEqual(payload["messages"], history)
        msg = {"role": "user", "content": [picture()]}
        body = {"model": TIER, "messages": [msg] * (MAX_IMAGES + 1)}
        with self.assertRaisesRegex(InferenceError, "at most"):
            normalize(body, ALIASES)
        with patch("webos_inference.chat_tools.MAX_REQUEST_PIXELS", 20), self.assertRaisesRegex(InferenceError, "megapixel"):
            request([picture(), picture()])
        with patch("webos_inference.chat_tools.MAX_IMAGE_PIXELS", 10), self.assertRaisesRegex(InferenceError, "An image exceeds"):
            request([picture()])


class ImageCapacityTest(unittest.IsolatedAsyncioTestCase):
    async def test_image_requests_stay_on_selected_processor(self):
        api = InferenceAPI(None, "http://router/v1", "test",
                           {name: {"deployments": [name]} for name in ALIASES})
        busy = Mock(status=429)
        api.client = Mock(post=AsyncMock(return_value=busy))
        tiers = ["qwen4-llm-79-gpu", "qwen4-llm-49-gpu", TIER]
        for tier in tiers:
            api.client.post.reset_mock()
            with self.subTest(tier=tier), self.assertRaises(InferenceError) as error:
                await api.upstream(request([picture()], model=tier))
            self.assertEqual(error.exception.status, 429)
            tried = [call.kwargs["json"]["model"] for call in api.client.post.await_args_list]
            self.assertEqual(tried, [tier])
