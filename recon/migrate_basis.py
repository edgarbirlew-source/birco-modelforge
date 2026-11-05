"""MF-T27: add a structured `basis` to every non-unknown parameter of an assembly record (idempotent).
usage: python recon/migrate_basis.py assembly.json default_photo   (default_photo: A for 2024 record, B for 2026)"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from provenance_check import attach_basis
p, ph = sys.argv[1], sys.argv[2]; A = json.load(open(p)); attach_basis(A['parameters'], ph)
json.dump(A, open(p, 'w'), indent=1); print(p, sum(1 for x in A['parameters'].values() if 'basis' in x), 'parameters with basis')
