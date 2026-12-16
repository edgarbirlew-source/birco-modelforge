
import base64
import hashlib
import io
import json
import pathlib
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'engine/gen3d/gpu'))
from runpod_run import pack
from character_views import approved_views


class MultiViewArchive(unittest.TestCase):
    def test_exact_and_swapped(self):
        with tempfile.TemporaryDirectory() as raw:
            root = pathlib.Path(raw)
            files = {'photo_0.jpg': b'\xff\xd8front', 'photo_1.jpg': b'\xff\xd8rear'}
            for name, data in files.items():
                (root / name).write_bytes(data)
            roles = ['front', 'back']
            manifest = [dict(view=r, n=i, sha256=hashlib.sha256(b).hexdigest())
                        for i, (r, b) in enumerate(zip(roles, files.values()))]
            digest = hashlib.sha256('\n'.join(v['view']+':'+v['sha256'] for v in manifest).encode()).hexdigest()
            job = dict(model='hunyuan3d_2mv', images=list(files), views=dict(zip(roles, files)),
                       character_plan=dict(version=2, recipe='multi_character', sha256=digest,
                                           views=manifest, reviewers=['Claude','Gemini','OpenAI']))
            (root / 'job.json').write_text(json.dumps(job))
            with tarfile.open(fileobj=io.BytesIO(base64.b64decode(pack(raw)))) as archive:
                self.assertEqual(set(archive.getnames()), {*files,'job.json','character_views.py'})
                for name, data in files.items():
                    self.assertEqual(archive.extractfile(name).read(), data)
            self.assertEqual(approved_views(job,raw)[2],digest)
            (root / 'photo_1.jpg').write_bytes(files['photo_0.jpg'])
            with self.assertRaises(RuntimeError):
                pack(raw)
            (root / 'photo_1.jpg').write_bytes(files['photo_1.jpg'])
            job['views']['back'] = 'photo_0.jpg'
            with self.assertRaises(RuntimeError):
                approved_views(job,raw)


if __name__ == '__main__':
    unittest.main()
