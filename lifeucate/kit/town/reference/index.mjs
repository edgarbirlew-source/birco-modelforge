/* Reference-view tools for the Lifeucate town set.
   1. Intake a four-view sheet and align it.
   2. Calibrate front, 45° three-quarter, side and back cameras.
   3. Fit a mesh silhouette to those views.
   4. Project the painted views into one atlas, and transfer that bake onto the far LOD. */
export { VIEW_ORDER, VIEW_POSES, viewCamera, calibrateViews, projectPoint, toPixel, frameCameraToMesh } from './camera.mjs';
export { loadDimensionSpec, partBox, roofRise, specPoints, camerasForSpec } from './dimensions.mjs';
export { rasterMesh, iou } from './raster.mjs';
export { splitSheet, alignViews, loadPngFile, loadSheetFile, contentBox } from './intake.mjs';
export { viewMasks, scoreScale, fitAxisScale, extentsOf, scaleToSpec, fitConstrained } from './silhouette.mjs';
export { bakeProjection, transferLod } from './project.mjs';
