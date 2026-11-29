"""Prepare material regions and closed-jaw surfaces for the creature GLB exporter."""

import numpy as np


def mouth_surface(name, positions, faces, normals, jaw_weights, **material):
    """Keep only vertices used by the material, preserving skinning and normals."""
    used, indices = np.unique(faces, return_inverse=True)
    return {
        'name': name,
        'P': positions[used],
        'F': indices.reshape(faces.shape),
        'N': normals[used],
        'attrs': {'_JAW': jaw_weights[used]},
        'double': True,
        **material,
    }


def throat_rest_normals(positions, normals):
    """Fill normals at closed throat corners that expand when the jaw moves."""
    result = normals.copy()
    valid = np.linalg.norm(result, axis=1) > 0
    if not valid.any():
        # The throat curtain faces forward (+Z) even if it fully collapses at rest.
        result[:] = [0, 0, 1]
    elif not valid.all():
        distances = positions[~valid, None] - positions[None, valid]
        nearest = np.sum(distances ** 2, axis=2).argmin(axis=1)
        result[~valid] = result[valid][nearest]
    return result
