import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from PIL import Image

from turnaround_preprocessor import coordinates, preprocess_turnaround_image, write_crop


class FakeVision:
    def __init__(self, result=None, fail=False):
        self.result = result
        self.fail = fail
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def with_options(self, **options):
        assert options == {"timeout": 12, "max_retries": 0}
        return self

    def create(self, **kwargs):
        if self.fail:
            raise TimeoutError("simulated failure")
        assert kwargs["model"] == "gpt-4o-mini"
        assert kwargs["store"] is False
        assert kwargs["response_format"] == {"type": "json_object"}
        url = kwargs["messages"][0]["content"][1]["image_url"]["url"]
        assert url.startswith("data:image/jpeg;base64,")
        return SimpleNamespace(choices=[SimpleNamespace(
            finish_reason="stop", message=SimpleNamespace(content=json.dumps(self.result))
        )])


class CropTests(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.path = Path(self.work.name) / "sheet.jpg"
        im = Image.new("RGB", (600, 400), "green")
        im.paste("red", (250, 0, 600, 400))
        im.save(self.path)
        self.box = {"xmin": 50, "ymin": 100, "xmax": 250, "ymax": 900}

    def test_box(self):
        self.assertEqual(coordinates(self.box, 600, 400), (24, 24, 156, 376))
        self.assertIsNone(coordinates(dict(self.box, xmax=True), 600, 400))

    def test_crop(self):
        output = preprocess_turnaround_image("test", str(self.path), FakeVision(
            {"is_turnaround": True, "front_view_bbox": self.box}
        ))
        self.assertNotEqual(output, str(self.path))
        with Image.open(output) as im:
            self.assertEqual(im.size, (132, 352))
            self.assertTrue(all(g > r for r, g, b, a in zip(*[iter(im.tobytes())] * 4)))

    def test_isolation_keeps_margin_off_neighboring_pixels(self):
        im = Image.new("RGBA", (600, 400), "#00aa00")
        im.paste("red", (150, 0, 600, 400))
        out = Path(self.work.name) / "isolated.png"
        self.assertTrue(write_crop(im, self.box, out, isolate=True))
        with Image.open(out) as cropped:
            self.assertEqual(cropped.size, (132, 352))
            self.assertEqual(cropped.getpixel((0, 0)), (255, 255, 255, 255))
            self.assertEqual(cropped.getpixel((125, 16)), (0, 170, 0, 255))
            self.assertNotIn((255, 0, 0, 255), [color for _, color in cropped.getcolors()])

    def test_fallback(self):
        for fake in (FakeVision({"is_turnaround": False}), FakeVision(fail=True),
                     FakeVision({"is_turnaround": True, "front_view_bbox": None})):
            self.assertEqual(preprocess_turnaround_image("test", str(self.path), fake), str(self.path))


if __name__ == "__main__":
    unittest.main()
