"""ModelForge voice engine (Edgar 2026-11-30: "Can we create our own voice mimic apparatus to go into our software?").
Self-hosted text-to-speech with voice cloning from a short sample: Resemble AI Chatterbox-Nano (MIT code and MIT weights,
commercial use allowed), on CPU. No outside account or per-line fee. Only the ModelForge web server calls it, with the shared
key MF_VOICE_ENGINE_KEY.
  GET  /healthz                     {ok, model, loaded}
  POST /tts  {text, ref_b64?, speed?, pitch?}  -> audio/mpeg
       ref_b64: the voice sample (any audio ffmpeg reads, 5-30 s); none = the built-in voice.
       speed 0.5-2.0 (time-stretch, pitch kept), pitch -6..+6 semitones.
  POST /check {ref_b64}             {ok, seconds} or 400 with the reason (is this sample usable?)"""
import base64, hashlib, hmac, json, os, subprocess, tempfile, threading, time
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = os.environ.get("MF_VOICE_ENGINE_KEY", "")
PORT = int(os.environ.get("PORT", "8080"))
MAX_BODY = 8 * 1024 * 1024
MAX_CHARS = 400
os.environ.setdefault("OMP_NUM_THREADS", str(os.cpu_count() or 4))

import torch, torchaudio  # noqa: E402
torch.set_num_threads(int(os.environ.get("MF_VOICE_THREADS", os.cpu_count() or 4)))
from chatterbox.tts_turbo import ChatterboxTurboTTS  # noqa: E402

MODEL_NAME = "chatterbox-nano"
t0 = time.time()
model = ChatterboxTurboTTS.from_pretrained(device="cpu", nano=True)
DEFAULT_CONDS = model.conds
print(f"voice engine: {MODEL_NAME} loaded in {time.time() - t0:.1f}s", flush=True)
lock = threading.Lock()
conds_cache = OrderedDict()  # sha256 of the sample -> Conditionals (the voice, ready to use)


def ffmpeg(args, data=None):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], input=data, capture_output=True, timeout=120)
    if p.returncode != 0:
        raise ValueError(p.stderr.decode("utf8", "replace")[-300:] or "ffmpeg failed")
    return p.stdout


def sample_to_wav(raw, path):
    """Any audio -> 24 kHz mono WAV, at most 30 s. Returns its length in seconds."""
    with tempfile.NamedTemporaryFile(suffix=".bin") as f:
        f.write(raw); f.flush()
        ffmpeg(["-i", f.name, "-t", "30", "-ac", "1", "-ar", "24000", path])
    info = torchaudio.info(path)
    return info.num_frames / info.sample_rate


def voice_for(ref_b64):
    if not ref_b64:
        return DEFAULT_CONDS
    raw = base64.b64decode(ref_b64)
    sha = hashlib.sha256(raw).hexdigest()
    if sha in conds_cache:
        conds_cache.move_to_end(sha)
        return conds_cache[sha]
    with tempfile.TemporaryDirectory() as d:
        wav = os.path.join(d, "ref.wav")
        secs = sample_to_wav(raw, wav)
        if secs < 5.2:
            raise ValueError(f"The voice sample is {secs:.1f} seconds; it needs at least 6 seconds of speech.")
        model.prepare_conditionals(wav)
    conds_cache[sha] = model.conds
    while len(conds_cache) > 24:
        conds_cache.popitem(last=False)
    return conds_cache[sha]


def tempo_chain(t):
    out = []
    while t > 2.0: out.append("atempo=2.0"); t /= 2.0
    while t < 0.5: out.append("atempo=0.5"); t /= 0.5
    out.append(f"atempo={t:.4f}")
    return out


def synth(text, ref_b64, speed, pitch):
    with lock:
        model.conds = voice_for(ref_b64)
        t = time.time()
        wav = model.generate(text)
        gen = time.time() - t
        model.conds = DEFAULT_CONDS
    sr = model.sr
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "a.wav"); torchaudio.save(src, wav.cpu(), sr)
        filters = []
        if abs(pitch) > 0.01:  # shift pitch by resampling, then put the length back
            f = 2 ** (pitch / 12.0)
            filters += [f"asetrate={int(sr * f)}", f"aresample={sr}"] + tempo_chain(1.0 / f)
        if abs(speed - 1.0) > 0.001:
            filters += tempo_chain(speed)
        args = ["-i", src] + (["-af", ",".join(filters)] if filters else []) + ["-ac", "1", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "64k", "-f", "mp3", "pipe:1"]
        mp3 = ffmpeg(args)
    return mp3, gen, wav.shape[-1] / sr


class H(BaseHTTPRequestHandler):
    server_version = "mf-voice"

    def log_message(self, *a):
        pass

    def reply(self, code, body, ctype="application/json", extra=None):
        if isinstance(body, (dict, list)): body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path == "/healthz":
            return self.reply(200, {"ok": True, "model": MODEL_NAME, "voicesCached": len(conds_cache)})
        self.reply(404, {"error": "not found"})

    def do_POST(self):
        auth = self.headers.get("Authorization", "")[7:]
        if not KEY or not hmac.compare_digest(auth.encode(), KEY.encode()):
            return self.reply(401, {"error": "bad key"})
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAX_BODY: return self.reply(413, {"error": "too large"})
        try: b = json.loads(self.rfile.read(n))
        except Exception: return self.reply(400, {"error": "bad json"})
        try:
            if self.path == "/check":
                with tempfile.TemporaryDirectory() as d:
                    secs = sample_to_wav(base64.b64decode(b.get("ref_b64") or ""), os.path.join(d, "r.wav"))
                if secs < 5.2: return self.reply(400, {"error": f"The voice sample is {secs:.1f} seconds; it needs at least 6 seconds of speech.", "seconds": secs})
                return self.reply(200, {"ok": True, "seconds": round(secs, 2)})
            if self.path != "/tts": return self.reply(404, {"error": "not found"})
            text = " ".join(str(b.get("text") or "").split())
            if not text or len(text) > MAX_CHARS: return self.reply(400, {"error": "text empty or too long"})
            speed = min(2.0, max(0.5, float(b.get("speed") or 1.0)))
            pitch = min(6.0, max(-6.0, float(b.get("pitch") or 0.0)))
            mp3, gen, secs = synth(text, b.get("ref_b64"), speed, pitch)
            return self.reply(200, mp3, "audio/mpeg", {"X-MF-Gen-Seconds": f"{gen:.2f}", "X-MF-Audio-Seconds": f"{secs:.2f}"})
        except ValueError as e:
            return self.reply(400, {"error": str(e)[:300]})
        except Exception as e:  # noqa: BLE001
            print("voice engine error:", type(e).__name__, str(e)[:300], flush=True)
            return self.reply(500, {"error": "The voice engine failed on that line."})


if __name__ == "__main__":
    print(f"voice engine listening on [::]:{PORT}", flush=True)
    import socket
    class S(ThreadingHTTPServer): address_family = socket.AF_INET6
    S(("::", PORT), H).serve_forever()
