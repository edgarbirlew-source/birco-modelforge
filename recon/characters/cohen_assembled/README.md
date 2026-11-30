# Cohen full-body preview (owner review only)

`assemble.py head_candidate.npz out.glb` puts a v7-face head candidate (e.g. ears12) on `cohen_layers_v1`.

- Body and hands come from that model, plus its photo top, bottoms and shoes from the closet.
- The old scan head and hair are replaced.
- The output is static, in rest pose.

The head was built in the scan's coordinates, so no transform is needed. Media and head data stay private (/tmp, /mnt/project-files); nothing here is committed.
