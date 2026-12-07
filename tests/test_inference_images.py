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
            if tier != TIER:
                with self.subTest(tier=tier), self.assertRaisesRegex(InferenceError, "explicitly selecting"):
                    request([picture()], model=tier)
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
    async def test_image_cannot_overflow_even_if_alias_order_changes(self):
        api = InferenceAPI(None, "http://router/v1", "test", (TIER, "qwen4-other"))
        busy = Mock(status=429)
        api.client = Mock(post=AsyncMock(return_value=busy))
        with self.assertRaises(InferenceError) as error:
            await api.upstream(request([picture()]))
        self.assertEqual(error.exception.status, 429)
        api.client.post.assert_awaited_once()
        self.assertEqual(api.client.post.await_args.kwargs["json"]["model"], TIER)
