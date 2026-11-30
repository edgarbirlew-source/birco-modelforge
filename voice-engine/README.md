# ModelForge voice engine

Our own text-to-speech with voice cloning, so ModelForge users never need an ElevenLabs (or any) account.

- Model: Resemble AI **Chatterbox-Nano** (110M). Code MIT (github.com/resemble-ai/chatterbox), weights MIT
  (huggingface.co/ResembleAI/chatterbox-nano). Commercial use allowed. Output carries Chatterbox's built-in Perth watermark.
- Runs on CPU (no GPU, no per-line fee). Box test, 8 vCPU: about 3 s of work for a 3 s line once warm.
- Speed 0.5-2.0 (ffmpeg atempo, pitch kept), pitch -6..+6 semitones. Clone from a 6-30 s sample.
- Deployed as its own Railway service (`modelforge-voice`, root `voice-engine/`, Dockerfile), reached only by
  `modelforge-web` over Railway's private network. Shared key `MF_VOICE_ENGINE_KEY` on both services;
  `MF_VOICE_ENGINE_URL` on modelforge-web.

Not used (licences): XTTS-v2 (Coqui Public Model Licence, non-commercial), F5-TTS weights (CC-BY-NC).
