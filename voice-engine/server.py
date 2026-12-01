"""ModelForge voice engine (Edgar 2026-11-30: "Can we create our own voice mimic apparatus to go into our software?").
Self-hosted text-to-speech with voice cloning from a short sample: Resemble AI Chatterbox-Nano (MIT code and MIT weights,
commercial use allowed), on CPU. No outside account or per-line fee. Only the ModelForge web server calls it, with the shared
key MF_VOICE_ENGINE_KEY.
  GET  /healthz                     {ok, model, loaded}
  POST /tts  {text, ref_b64?, speed?, pitch?}  -> audio/mpeg
       ref_b64: the voice sample (any audio ffmpeg reads, 5-30 s); none = the built-in voice.
       speed 0.5-2.0 (time-stretch, pitch kept), pitch -6..+6 semitones.
  POST /check {ref_b64}             {ok, seconds} or 400 with the reason (is this sample usable?)
  POST /extract  raw video or audio body (up to 210 MB)  -> {seconds, span:[start,end], audio_b64 (mp3, first 10 min)}
       the sound track, plus the clearest stretch of talking (auto-picked, about 20 s)
  POST /cut {audio_b64, start, end, denoise}  -> audio/mpeg of that stretch (6-30 s), optionally cleaned"""
import base64, hashlib, hmac, json, os, subprocess, tempfile, threading, time
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = os.environ.get("MF_VOICE_ENGINE_KEY", "")
PORT = int(os.environ.get("PORT", "8080"))
MAX_BODY = 8 * 1024 * 1024
MAX_MEDIA = 210 * 1024 * 1024
MAX_EXTRACT_S = 600
MAX_CHARS = 400
def _cpus():   # the container's real CPU share (cgroup quota), not the host's core count: too many threads crawl
    try:
        q, per = open("/sys/fs/cgroup/cpu.max").read().split()[:2]
        if q != "max": return max(1, int(-(-int(q) // int(per))))
    except Exception: pass
    return os.cpu_count() or 4


THREADS = int(os.environ.get("MF_VOICE_THREADS") or min(_cpus(), 8))
os.environ["OMP_NUM_THREADS"] = str(THREADS); os.environ["MKL_NUM_THREADS"] = str(THREADS)

import torch, torchaudio  # noqa: E402
torch.set_num_threads(THREADS)
from chatterbox.tts_turbo import ChatterboxTurboTTS  # noqa: E402

MODEL_NAME = "chatterbox-nano"
# the model loads in the background so the engine answers at once after a wake;
# taking the sound out of a video or file (ffmpeg only) never waits for it
model = None
DEFAULT_CONDS = None
model_ready = threading.Event()


def _load():
    global model, DEFAULT_CONDS
    t0 = time.time()
    model = ChatterboxTurboTTS.from_pretrained(device="cpu", nano=True)
    DEFAULT_CONDS = model.conds
    model_ready.set()
    print(f"voice engine: {MODEL_NAME} loaded in {time.time() - t0:.1f}s", flush=True)




def need_model():
    if not model_ready.wait(600):
        raise RuntimeError("The voice engine is still starting. Try again in a minute.")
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
        try: ffmpeg(["-i", f.name, "-vn", "-t", "30", "-ac", "1", "-ar", "24000", path])
        except ValueError: raise ValueError("Could not read that audio. Try another recording.")
    info = torchaudio.info(path)
    return info.num_frames / info.sample_rate


def voice_for(ref_b64):
    need_model()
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
    need_model()
    torch.set_num_threads(THREADS)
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


def best_span(wav_path, total, want=20.0):
    """Clearest talking: 30 ms frames, a noise floor from the quietest frames, then the window with the most
    frames well above it, weighted by how far above (signal to noise). Returns [start, end] in seconds."""
    import numpy as np
    raw = ffmpeg(["-i", wav_path, "-ac", "1", "-ar", "16000", "-f", "s16le", "pipe:1"])
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    fl = 480
    n = len(x) // fl
    L = min(want, total)
    if n < 10 or total <= L + 0.5:
        return [0.0, round(min(total, 30.0), 2)]
    fr = x[: n * fl].reshape(n, fl)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-9)
    clip = (np.abs(fr) > 0.99).mean(axis=1)
    floor = np.percentile(db, 15)
    thr = max(floor + 6, -55)
    # talking rises and falls several times a second; a held note, hum or steady music does not
    k = 8
    pad = np.pad(db, (k, k), mode="edge")
    win = np.lib.stride_tricks.sliding_window_view(pad, 2 * k + 1)
    wobble = win.std(axis=1)
    speech = (db > thr) & (db < -1) & (clip < 0.01) & (wobble > 3.0)
    snr = np.clip(db - floor, 0, 40) / 40
    good = speech * (0.5 + 0.5 * snr)
    w = int(L / 0.03)
    cs = np.concatenate([[0], np.cumsum(good)])
    step = max(1, int(0.5 / 0.03))
    best, bi = -1, 0
    for i in range(0, n - w + 1, step):
        v = cs[i + w] - cs[i]
        if v > best:
            best, bi = v, i
    # trim the quiet or music-only ends inside that window, keeping at least 10 s
    idx = np.nonzero(speech[bi:bi + w])[0]
    s, e = bi * 0.03, (bi + w) * 0.03
    if len(idx):
        s2, e2 = max(s, (bi + idx[0]) * 0.03 - 0.3), min(e, (bi + idx[-1] + 1) * 0.03 + 0.3)
        if e2 - s2 < 10:
            extra = (10 - (e2 - s2)) / 2
            s2, e2 = max(0.0, s2 - extra), min(total, e2 + extra)
        s, e = s2, e2
    return [round(s, 2), round(e, 2)]


def extract(path):
    with tempfile.TemporaryDirectory() as d:
        wav = os.path.join(d, "a.wav")
        try:
            ffmpeg(["-i", path, "-vn", "-map", "0:a:0", "-t", str(MAX_EXTRACT_S), "-ac", "1", "-ar", "24000", wav])
        except ValueError as e:
            if "matches no streams" in str(e) or "does not contain any stream" in str(e) or "Output file does not contain" in str(e):
                raise ValueError("That video has no sound track.")
            raise ValueError("Could not read that file. Try an MP4, MOV, WebM or an audio file.")
        info = torchaudio.info(wav)
        secs = info.num_frames / info.sample_rate
        if secs < 1:
            raise ValueError("That file has almost no sound.")
        span = best_span(wav, secs)
        mp3 = ffmpeg(["-i", wav, "-c:a", "libmp3lame", "-b:a", "64k", "-f", "mp3", "pipe:1"])
    return {"seconds": round(secs, 2), "span": span, "audio_b64": base64.b64encode(mp3).decode()}


DENOISE = "highpass=f=80,lowpass=f=8000,afftdn=nr=18:nf=-30:tn=1,dynaudnorm=f=200:g=5"


def cut(raw, start, end, denoise):
    start = max(0.0, float(start)); end = float(end)
    if end - start < 5.9: raise ValueError("Pick at least 6 seconds.")
    end = min(end, start + 30.0)
    with tempfile.NamedTemporaryFile(suffix=".mp3") as f:
        f.write(raw); f.flush()
        af = (["-af", DENOISE] if denoise else [])
        return ffmpeg(["-ss", f"{start:.2f}", "-t", f"{end - start:.2f}", "-i", f.name] + af + ["-ac", "1", "-ar", "24000", "-c:a", "libmp3lame", "-b:a", "128k", "-f", "mp3", "pipe:1"])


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
            return self.reply(200, {"ok": True, "model": MODEL_NAME, "loaded": model_ready.is_set(), "voicesCached": len(conds_cache)})
        self.reply(404, {"error": "not found"})

    def do_POST(self):
        auth = self.headers.get("Authorization", "")[7:]
        if not KEY or not hmac.compare_digest(auth.encode(), KEY.encode()):
            return self.reply(401, {"error": "bad key"})
        n = int(self.headers.get("Content-Length") or 0)
        if self.path == "/extract":
            if n <= 0 or n > MAX_MEDIA: return self.reply(413, {"error": "That file is too big (200 MB at most)."})
            with tempfile.NamedTemporaryFile(suffix=".media") as f:
                left = n
                while left > 0:
                    chunk = self.rfile.read(min(1 << 20, left))
                    if not chunk: break
                    f.write(chunk); left -= len(chunk)
                f.flush()
                if left: return self.reply(400, {"error": "The upload stopped part way. Try again."})
                try: return self.reply(200, extract(f.name))
                except ValueError as e: return self.reply(400, {"error": str(e)[:300]})
                except Exception as e:  # noqa: BLE001
                    print("voice engine extract error:", type(e).__name__, str(e)[:300], flush=True)
                    return self.reply(500, {"error": "Could not take the sound out of that file."})
        if n <= 0 or n > MAX_BODY: return self.reply(413, {"error": "too large"})
        try: b = json.loads(self.rfile.read(n))
        except Exception: return self.reply(400, {"error": "bad json"})
        try:
            if self.path == "/check":
                with tempfile.TemporaryDirectory() as d:
                    secs = sample_to_wav(base64.b64decode(b.get("ref_b64") or ""), os.path.join(d, "r.wav"))
                if secs < 5.2: return self.reply(400, {"error": f"The voice sample is {secs:.1f} seconds; it needs at least 6 seconds of speech.", "seconds": secs})
                return self.reply(200, {"ok": True, "seconds": round(secs, 2)})
            if self.path == "/cut":
                mp3 = cut(base64.b64decode(b.get("audio_b64") or ""), b.get("start", 0), b.get("end", 0), bool(b.get("denoise")))
                return self.reply(200, mp3, "audio/mpeg")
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
    import socket
    class S(ThreadingHTTPServer): address_family = socket.AF_INET6
    srv = S(("::", PORT), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()   # answer /healthz and /extract at once
    print(f"voice engine listening on [::]:{PORT}, {THREADS} threads", flush=True)
    _load()   # the model loads on the main thread, as before 2026-11-30 8 PM (loading it on a side thread made lines crawl)
    threading.Event().wait()
