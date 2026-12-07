import base64
import io
import unittest
from unittest.mock import AsyncMock, Mock, patch

from PIL import Image

from webos_inference import ALIASES as PUBLIC_ALIASES
from webos_inference import InferenceAPI, normalize
from webos_inference.chat_tools import MAX_IMAGES, message_length
from webos_inference.store import InferenceError


ALIASES = tuple(PUBLIC_ALIASES.split(","))
TIER = "qwen4-xfast"


def picture(fmt="PNG"):
    image = io.BytesIO()
    Image.new("RGB", (4, 3), "red").save(image, fmt)
    encoded = base64.b64encode(image.getvalue()).decode()
    return {"type": "image_url", "image_url": {"url": f"data:image/{fmt.lower()};base64,{encoded}"}}


def request(parts, model=TIER, role="user", **options):
    return normalize({"messages": [{"role": role, "content": parts}], "model": model, **options}, ALIASES)[0]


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
            if tier == "qwen4-xslow":
                with self.subTest(tier=tier), self.assertRaisesRegex(InferenceError, "explicitly selecting"):
                    request([picture()], model=tier)
            else:
                parts = [picture()]
                self.assertEqual(request(parts, model=tier)["messages"][0]["content"], parts)
            self.assertEqual(request([{"type": "text", "text": "hello"}], model=tier)["messages"][0]["content"], "hello")
        for role in ("developer", "assistant", "system"):
            with self.subTest(role=role), self.assertRaisesRegex(InferenceError, "user messages"):
                request([picture()], role=role)

    def test_invalid_image(self):
        image = picture()["image_url"]
        for value in ("image.png", {}, {"url": "https://example.com/picture.png"}, {"url": "file:///image.png"},
                      {"url": "data:image/png;base64,###"}, {"url": "data:image/png;base64,YWJj"},
                      {"url": image["url"].replace("image/png", "image/jpeg")}, dict(image, detail="bogus")):
            with self.subTest(value=value), self.assertRaises(InferenceError):
                request([{"type": "image_url", "image_url": value}])

    def test_limits_across_messages(self):
        msg = {"role": "user", "content": [picture()]}
        body = {"model": TIER, "messages": [msg] * (MAX_IMAGES + 1)}
        with self.assertRaisesRegex(InferenceError, "at most"):
            normalize(body, ALIASES)
        with patch("webos_inference.chat_tools.MAX_IMAGE_PIXELS", 20), self.assertRaisesRegex(InferenceError, "megapixel"):
            request([picture(), picture()])


class ImageCapacityTest(unittest.IsolatedAsyncioTestCase):
    async def test_image_overflow_uses_only_faster_vision_tiers(self):
        api = InferenceAPI(None, "http://router/v1", "test",
                           ("qwen4-xslow", "qwen4-slow", "qwen4-other", "qwen4-fast", TIER))
        busy = Mock(status=429)
        api.client = Mock(post=AsyncMock(return_value=busy))
        tiers = ["qwen4-slow", "qwen4-fast", TIER]
        for index, tier in enumerate(tiers):
            api.client.post.reset_mock()
            with self.subTest(tier=tier), self.assertRaises(InferenceError) as error:
                await api.upstream(request([picture()], model=tier))
            self.assertEqual(error.exception.status, 429)
            tried = [call.kwargs["json"]["model"] for call in api.client.post.await_args_list]
            self.assertEqual(tried, tiers[index:])
