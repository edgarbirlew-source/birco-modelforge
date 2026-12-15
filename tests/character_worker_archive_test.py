"""Offline regression for the actual RunPod upload archive. Never allocates a GPU."""
import base64
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'engine' / 'gen3d' / 'gpu'))
from runpod_run import pack


class CharacterArchiveTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        path = self.directory / 'photo_0.jpg'
        Image.new('RGB', (64, 96), (125, 70, 20)).save(path)
        self.approved = path.read_bytes()
        self.job = {
            'images': ['photo_0.jpg'],
            'model': 'hunyuan3d_2',
            'character_plan': {
                'recipe': 'single_character',
                'version': 1,
                'reviewers': ['Claude', 'Gemini', 'OpenAI'],
                'sha256': hashlib.sha256(self.approved).hexdigest(),
            },
        }

    def archive(self):
        (self.directory / 'job.json').write_text(json.dumps(self.job))
        return tarfile.open(fileobj=io.BytesIO(base64.b64decode(pack(str(self.directory)))), mode='r:gz')

    def test_approved_jpeg_and_manifest_cross_the_boundary_unchanged(self):
        (self.directory / 'unapproved.jpg').write_bytes(self.approved)
        with self.archive() as archive:
            self.assertEqual(set(archive.getnames()), {'photo_0.jpg', 'job.json'})
            self.assertEqual(archive.extractfile('photo_0.jpg').read(), self.approved)
            self.assertEqual(json.load(archive.extractfile('job.json')), self.job)

    def test_changed_image_fails_before_pod_creation(self):
        (self.directory / 'photo_0.jpg').write_bytes(self.approved + b'changed')
        with self.assertRaisesRegex(RuntimeError, 'differs from the approved worker input'):
            self.archive()

    def test_insufficient_reviewers_still_fail(self):
        self.job['character_plan']['reviewers'].pop()
        with self.assertRaisesRegex(RuntimeError, 'Invalid single-character worker plan'):
            self.archive()

    def test_unplanned_jobs_keep_webp_transport(self):
        del self.job['character_plan']
        with self.archive() as archive:
            self.assertEqual(json.load(archive.extractfile('job.json'))['images'], ['photo_0.webp'])
            self.assertEqual(Image.open(archive.extractfile('photo_0.webp')).format, 'WEBP')


if __name__ == '__main__':
    unittest.main()
