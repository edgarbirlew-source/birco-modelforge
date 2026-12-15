# Character worker handoff

Scope: standard Uploads builds for one uploaded reference classified as a character. Fine Capture, separately labelled multi-photo builds, drawn-reference builds, existing jobs, and other asset types keep their existing paths.

1. When the owner starts a build from an upload, intake preserves the original and prepares a candidate with the existing turnaround extractor. Claude, Gemini and OpenAI independently get the same original and exact candidate. Their findings can trigger one revised crop before any GPU job. Missing providers, repeated bytes, unsafe content, or no unanimous pass stop the build without launching the GPU.
2. The approved plan is a constrained recipe, not executable agent text: use one exact image with Hunyuan's single-image mode. The queue runner checks the approved hash before preparing the job; the GPU worker checks it again before model setup. The worker returns the approved file hash and a hash of the image after its own preprocessing.
3. The app retains the actual GPU conditioning image on its own volume. The three reviewers compare it and the original to renders of the exact finished model. Missing evidence or a reject is not final approval. A visual rejection doesn't launch another paid GPU job.
4. Owner approval still binds to the reviewed GLB hash. No model or existing upload needs to be removed and no provider, concurrency policy, or GPU budget is changed.

A gateway returning responses is not evidence of correct segmentation, clean topology, or rigging. Test a reference and inspect the actual output before generalizing beyond this path.
