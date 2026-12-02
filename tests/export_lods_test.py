# High / Medium / Low game copies (engine/qc/export_lods.py, Edgar 2026-11-30).
import importlib.util, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('export_lods', ROOT / 'engine' / 'qc' / 'export_lods.py')
mod = importlib.util.module_from_spec(spec)
sys.modules['export_lods'] = mod
spec.loader.exec_module(mod)

def test_self_export_lods():
    assert mod.main(['--self-test']) == 0
