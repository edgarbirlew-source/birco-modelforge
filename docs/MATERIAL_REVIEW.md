# ModelForge material review standard

Applies to every new model and material revision. Record the source photos, scans, or manufacturer references and what each source supports. Record the physical size of the surface detail against the model's verified dimensions. Keep smooth surfaces smooth and distinguish different material regions on the same part.

- Put the surface color, roughness, metalness, and relief in the appropriate material channels. Keep directional light, shadows, and specular highlights out of base color. Choose map scale and detail by the physical material and the intended viewing distance.
- Preserve the verified units, bounds, silhouette, seams, mounting dimensions, and fit. For a material-only revision compare geometry hashes or the actual position, normal, and oriented triangle data when UV remapping requires vertex splits. Preserve the original files and append the revision with its own version and hashes.
- Load the actual exported GLBs for every available detail level in the signed-in app. For a new model, compare the first export with the material references. For a revision, compare the baseline and revision side by side using the same camera framing and studio light. Inspect a matched close-up under a second light so that surface relief, repeating patterns, UV seams, and highlight behavior can be judged.
- Run the model checks and inspect the exports visually. Keep the asset **Fix First** while a texture defect, export defect, or required check is open. Use **Ready** after the checks and app inspection pass and the asset is ready for owner review. Release and game integration require separate owner approval.

The signed-in Owner Review page contains Batch 01 and its original and revised exports. Its manifest records the camera framing, reference sources, source baseline commits, and export hashes. Assets on that page remain staged for review.
