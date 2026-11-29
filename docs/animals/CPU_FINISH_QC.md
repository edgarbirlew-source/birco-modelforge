# CPU animal finish and rig evidence

Eight cached ModelForge source shapes were inspected in Blender. The grizzly, gray wolf and bison went through the existing CPU finish and rig path. The inputs came from ModelForge's recorded image-to-3D jobs. No new remote inference was used. [Cached builds](https://github.com/edgarbirlew-source/birco-modelforge/tree/057ec38cbbffed0f4f1925c02f3761e8c6b3b859/jobs)

The rig writer stored nonzero joint indices in slots with zero weight. The elk fixture exposes the old behavior. The writer now applies rounding to an active influence and uses index zero in every inactive slot.

The mouth writer exported unused vertices with invalid normals in individual materials. Fully closed throat corners also had zero normals at rest. The exporter now compacts each material and supplies a valid rest normal while keeping the distinct jaw weights needed to open the throat. The regression covers index remapping, neighbor normals, and fully collapsed geometry.

The diagnostic grizzly rebuild has 17 bones and eight moving actions. Blender measured a 0.611 radian Roar jaw rotation. Khronos reported zero errors and warnings. The PerceptiFX mesh and texture gates passed on the recorded SHA-256. The underside and inner-leg ridges remain visible and the generic teeth differ from a documented grizzly's 42 teeth. The asset is held at visual QC. [PerceptiFX results](../../evidence/organic_cpu/grizzly-perceptifx.json) · [Khronos results](../../evidence/organic_cpu/grizzly-khronos.json) · [NPS anatomical reference](https://home.nps.gov/yell/learn/yellowstone-grizzly-bear-facts.htm)

The wolf had neck and haunch artifacts and fused hind limbs. The bison had crossed hooves and paint gaps. Polar bear, moose, zebra, lion and raccoon source inspections found underspecified surfaces or texture artifacts. No model was promoted from these builds. The next grizzly pass requires suitable underbody references, ventral texture repair, and species-specific dentition.
