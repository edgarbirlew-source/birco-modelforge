# Reviewed static character parts (#758)

This is a shadow test step, not a default generation path or release gate.
It produces a preview with independent parts only when a reviewed plan explicitly
maps the source triangles. It does not infer anatomy, garment seams or hidden
geometry, and it never changes the input or sends it to a provider.

## Trusted handoff

The future authenticated worker owns the exact source GLB bytes and hash and the
ordered registered input views: front, then left, right, back. A plan references
the registry and partitions EVERY source triangle by ordinal. Keep body first.
Unclaimed triangles, overlap, changed bytes, changed views and invalid plans
all fail. The review layer must bind three independent accepted reviews to
reviewedSplitDigest(plan), after verifying the same labelled source photos and
renders. Never pass supposed approvals from the proposer, the GLB or the client.
This module does not authenticate callers or expose a route. A split is not approval.

Supported preview: one static, embedded, indexed primitive; dense float position,
normal, tangent and UV data; embedded textures. The splitter keeps triangle winding,
vertex tuples and original transform; compacts the used vertices per part so the
rigger does not count all body vertices for each part; and clones each part material.
Textures can still share the source atlas. Existing morph/skin, animated input,
external resources and other unsupported geometry are refused. Visible garment
triangles are not a replacement garment or proof of an underlying body.

## Demonstrated

From the repository root, run: node --test host/test-reviewed-part-split.mjs

Local proof used a synthetic body/hair/top partition, actual ModelForge worker
finish and result callbacks on loopback (mocked transport authentication),
the authored-part preservation candidate in #761, and signed Workbench at 390px.
The worker delivered a 17-joint rig; body Run moved a sampled vertex. Hair-only
color survived a fresh download and Workbench reload, and body and top materials
and source bytes were unchanged. This does not author faces, validate elbows,
match Mustache Man or confirm production availability.

## Joined surfaces: not suitable for auto-rig yet

The result flags original vertex IDs shared between parts with
requires_shared_seam_weights. The synthetic shared-face control found six
such vertices; the present auto-rigger assigned different weights at the same
positions, and the signed renderer measured up to 0.154 model units of gap
over 20 Run samples. Therefore no caller may auto-rig a joined split from this
change alone. A same-position pair of different source IDs is not covered by
this signal: before enabling a joined rig, retain authentic authored weld
correspondence and verify the actual exported animated seam. Disconnected
folds or layered garments must not be welded just because they touch.
