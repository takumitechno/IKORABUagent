"""量産用の動画工場: 1本 = specs/<id>.json 1つ。台本の行と、シーンごとの図の型を書けば MP4 になる。

The video look, sound effects and BGM are the NEXT shorts' (../../next-shorts/src/nx.py). What the factory adds:
narration is synthesised line by line (free VOICEVOX voice by default, Kokoro as an option), so every subtitle, card and sound lands on
a known time with no manual alignment; scenes are built from a small set of layout types instead of a hand-written
script per video; and a QA pass checks each MP4. Everything runs on this machine with free, self-made audio.

    python3 factory.py build ../specs/F001_high_income.json [more ...]   # voice → timing → MP4 + SRT → QA
    python3 factory.py preview ../specs/F001_high_income.json 0.5 3 6    # contact sheet only (needs a build first)
    python3 factory.py qa F001_high_income                               # re-check a rendered MP4
    python3 factory.py hear F001_high_income                             # speech recognition vs the script
    python3 factory.py types                                             # layout types, backgrounds, BGM presets

Spec format: see ../README.md and ../specs/_template.json.
"""
import json
import os
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# narration/, timing/ and out/ go to MC_PROJECT (default: this folder) so a series can live in its own folder
PROJ = os.path.abspath(os.environ.setdefault("MC_PROJECT", ROOT))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "next-shorts", "src"))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import nx  # noqa: E402,I001  (puts the shared tools on sys.path)
import mc  # noqa: E402
from engine import check_icon  # noqa: E402
from mc import GREY, INK, TEAL, W, YELLOW, label  # noqa: E402
from nx import RED, at, paste_mid  # noqa: E402

edu, edu3 = nx.edu, nx.edu3
# more stills from ../IMAGES.md (masks blur stray text; the crop keeps the face in view)
edu.IMG.update({
    "p6_train": ("makecareer/img/v4_train_window_evening.jpg", [(0.70, 0.0, 1.0, 0.16)]),
    "p6_home": ("makecareer/img/v4_home_evening_notebook.jpg", [(0.0, 0.18, 0.36, 0.46)]),
    "p8_book": ("makecareer/img/v5_home_reference_book.jpg", [(0.0, 0.42, 0.42, 0.68), (0.0, 0.0, 0.5, 0.3)]),
    "a_train": ("recruit-shorts/sales-to-jimu/img/a1_train.jpg", [(0.0, 0.0, 1.0, 0.22)]),
    "a_home": ("recruit-shorts/sales-to-jimu/img/a5_home.jpg", [(0.0, 0.66, 0.42, 0.8), (0.0, 0.1, 0.5, 0.55)]),
    "a_sunset": ("recruit-shorts/sales-to-jimu/img/a8_sunset.jpg", [(0.0, 0.1, 0.25, 0.6)]),
    "b_street": ("recruit-shorts/sales-to-jimu/img/b2_street.jpg", [(0.7, 0.0, 1.0, 0.35)]),
})
edu3.FACE.update({"p6_train": (0, 0.27, 1, 0.48), "p6_home": (0, 0.25, 1, 0.46), "p8_book": (0, 0.26, 1, 0.47),
                  "a_train": (0, 0.30, 1, 0.51), "a_home": (0, 0.38, 1, 0.59), "a_sunset": (0, 0.40, 1, 0.61),
                  "b_street": (0, 0.30, 1, 0.51), "p7_teach": (0, 0.30, 1, 0.51)})
SR = 48000
LEAD = 0.35          # first word
LINE_GAP = 0.2       # pause between lines inside a scene
SCENE_GAP = 0.4      # pause before a new scene's first line
CUT_LEAD = 0.22      # a scene cuts in this much before its first line
TAIL = 1.1           # hold after the last word
READ_CPS = 7.0       # reading speed for text-only videos (characters per second)
ORANGE = (240, 160, 60)
COLORS = {"teal": TEAL, "orange": ORANGE, "yellow": YELLOW, "red": RED, "grey": (90, 98, 116)}
BG_POOL = ["p3_phone", "c_budget", "p6_office", "p4_desk", "c_calendar_phone", "p1_pc", "p5_home", "p5_serve",
           "p4_meeting", "p5_street", "c_interview", "p7_suggest", "p3_desk", "c_headset"]
BGM = {
    "drive": dict(bpm=112, keys="piano", chords=[(["A2", "C3", "E3", "G3"], "A1"), (["F2", "A2", "C3", "E3"], "F1"),
                                                 (["D3", "F3", "A3", "C4"], "D2"), (["E2", "G#2", "B2", "D3"], "E1")]),
    "bright": dict(bpm=106, keys="piano", chords=[(["C3", "E3", "G3", "B3"], "C2"), (["G2", "B2", "D3", "E3"], "G1"),
                                                  (["A2", "C3", "E3", "G3"], "A1"), (["F2", "A2", "C3", "E3"], "F1")]),
    "calm": dict(bpm=100, keys="ep", chords=[(["A2", "C3", "E3", "G3"], "A1"), (["F2", "A2", "C3", "E3"], "F1"),
                                             (["C3", "E3", "G3", "B3"], "C2"), (["G2", "B2", "D3", "F3"], "G1")]),
    "tense": dict(bpm=102, keys="ep", chords=[(["D3", "F3", "A3", "C4"], "D2"), (["A#2", "D3", "F3", "A3"], "A#1"),
                                              (["F2", "A2", "C3", "E3"], "F1"), (["C3", "E3", "G3", "B3"], "C2")]),
}


# ---------------------------------------------------------------- spec → voice + timing
def load_spec(path):
    spec = json.load(open(path, encoding="utf-8"))
    for k in ("id", "scenes"):
        if k not in spec:
            sys.exit(f"{path}: '{k}' is missing")
    for sc in spec["scenes"]:
        if sc.get("type") not in LAYOUTS:
            sys.exit(f"{path}: unknown scene type {sc.get('type')!r} (types: {', '.join(LAYOUTS)})")
        sc["lines"] = [ln if isinstance(ln, dict) else {"text": ln} for ln in sc.get("lines", [])]
        if not sc["lines"]:
            sys.exit(f"{path}: every scene needs at least one line (scene type {sc['type']})")
    return spec


def synth_lines(spec):
    """Waveforms (48 kHz) for every line, or None for a text-only video."""
    v = spec.get("voice", DEFAULT_VOICE)
    if v.get("engine", "voicevox") == "none":
        return None
    engine = os.environ["TTS_BACKEND"] = v.get("engine", "voicevox")
    if engine == "voicevox":
        v = {**DEFAULT_VOICE, **v}
        if int(v.get("voice", -1)) not in VOICEVOX_CREDIT:
            sys.exit(f"VOICEVOX style {v.get('voice')} is not in VOICEVOX_CREDIT (check its terms first)")
        os.environ.setdefault("VOICEVOX_DIR", VOICEVOX_DIR)
        if not os.path.isdir(os.path.join(os.environ["VOICEVOX_DIR"], "models", "vvms")):
            sys.exit(f"VOICEVOX is not installed in {os.environ['VOICEVOX_DIR']} (run ../fetch_voicevox.sh)")
    if v.get("voice") not in (None, ""):
        key = {"kokoro": "KOKORO_VOICE", "voicevox": "VOICEVOX_STYLE_ID"}.get(engine, "FISH_VOICE_ID")
        os.environ[key] = str(v["voice"])
    import tts
    speed = float(v.get("speed", 1.1))
    out = []
    SPLITS.clear()
    for k, sc in enumerate(spec["scenes"]):
        row = []
        for j, ln in enumerate(sc["lines"]):
            say = ln.get("say", ln["text"]).replace("\n", "")
            if engine == "voicevox":
                vl = dict(v)
                if sc["type"] == "hook" and "hook_intonation" in v:
                    vl["intonation"] = v["hook_intonation"]
                if "intonation" in ln:
                    vl["intonation"] = ln["intonation"]
                x, cuts = vv_line(spec["id"], k, j, say, int(v["voice"]), speed, vl)
            else:
                x = tts.synth(say.replace("|", ""), speed)
                parts = [len(p) for p in say.split("|")]
                cuts = [sum(parts[:i + 1]) / sum(parts) * len(x) / SR for i in range(len(parts) - 1)]
            SPLITS[(k, j)] = cuts
            row.append(x)
        out.append(row)
    return out


SPLITS = {}   # (scene, line) -> times (s, in the trimmed line audio) where the next subtitle piece starts
PUNCT = "、。？！?!，,"


def vv_line(name, k, j, say, style, speed, v):
    """One sentence with VOICEVOX CORE: keeps the engine's own WAV (narration/<id>_raw/) and the AudioQuery, and
    finds where each '|' falls in the audio from the pause after that punctuation mark (subtitle switch points)."""
    import hashlib
    import tts
    tts._voicevox  # noqa: B018  (loads the module's synthesizer lazily below)
    text = say.replace("|", "")
    key = hashlib.sha1(f"vv|{style}|{speed}|{v.get('intonation', 1.0)}|{v.get('pause', 1.0)}|{text}".encode()).hexdigest()[:16]
    cache = os.path.join(PROJ, "narration", "vv_cache")
    os.makedirs(cache, exist_ok=True)
    wav_p, q_p = os.path.join(cache, key + ".wav"), os.path.join(cache, key + ".json")
    if not os.path.exists(wav_p):
        if tts._vv is None:
            tts._voicevox("あ", 1.0)
        q = tts._vv.create_audio_query(text, style)
        q.speed_scale = speed
        q.intonation_scale = float(v.get("intonation", 1.0))
        if hasattr(q, "pause_length_scale"):
            q.pause_length_scale = float(v.get("pause", 1.0))
        q.pre_phoneme_length, q.post_phoneme_length = 0.05, 0.08
        open(wav_p, "wb").write(tts._vv.synthesis(q, style))
        import dataclasses
        json.dump(json.loads(json.dumps(dataclasses.asdict(q), default=str)), open(q_p, "w"), ensure_ascii=False)
    raw = open(wav_p, "rb").read()
    q = json.load(open(q_p))
    raw_dir = os.path.join(PROJ, "narration", f"{name}_raw")
    os.makedirs(raw_dir, exist_ok=True)
    open(os.path.join(raw_dir, f"s{k + 1}_l{j}.wav"), "wb").write(raw)
    x, sr = tts._read_wav_bytes(raw)
    raw_dur = len(x) / sr
    x = tts._to_48k(x, sr)
    thr = 0.01 * np.max(np.abs(x))
    nz = np.where(np.abs(x) > thr)[0]
    a = max(0, nz[0] - 480) if len(nz) else 0
    x = x[a: (nz[-1] + 2400) if len(nz) else len(x)]
    # query time line: pre, moras (+ pause after punctuation), post; scaled to the real length of the WAV
    t, pauses = q["pre_phoneme_length"], []
    for ap in q["accent_phrases"]:
        for m in ap["moras"]:
            t += (m.get("consonant_length") or 0) + m["vowel_length"]
        if ap.get("pause_mora"):
            pl = ap["pause_mora"]["vowel_length"]
            pauses.append(t + pl / 2)
            t += pl
    t += q["post_phoneme_length"]
    scale = raw_dur / t
    segs = say.split("|")
    cuts = []
    if len(segs) > 1:
        # every accent-phrase boundary with its time and mora count; a '|' goes to the boundary whose mora count
        # matches the reading of the text before it (counted by the same Open JTalk front end)
        bounds, t, n = [], q["pre_phoneme_length"], 0
        for ap in q["accent_phrases"]:
            for m in ap["moras"]:
                t += (m.get("consonant_length") or 0) + m["vowel_length"]
                n += 1
            if ap.get("pause_mora"):
                pl = ap["pause_mora"]["vowel_length"]
                bounds.append((n, t + pl / 2))
                t += pl
            else:
                bounds.append((n, t))
        if tts._vv is None:
            tts._voicevox("あ", 1.0)
        for i in range(len(segs) - 1):
            prefix = "".join(segs[:i + 1]).rstrip("、。，, ")
            want = sum(len(ap.moras) for ap in tts._vv.create_audio_query(prefix, style).accent_phrases)
            nb, tb = min(bounds[:-1], key=lambda b: abs(b[0] - want))
            if nb != want:
                print(f"  ! {name} s{k + 1}_l{j}: split {i + 1} lands {nb - want:+d} mora(s) off a phrase boundary")
            cuts.append(tb * scale - a / SR)
    return x, cuts


VOICEVOX_DIR = os.path.join(os.path.dirname(ROOT), "recruit-shorts", "sales-to-jimu", "voicevox")
# style id -> name used in the credit every post needs (「VOICEVOX:<name>」, see models/README.txt in VOICEVOX_DIR).
# Only voices whose terms allow commercial use with a credit alone are listed; 青山龍星 (13), もち子さん, Voidoll,
# No.7, ぞん子 and ユーレイちゃん need a prior check or forbid commercial use, so the factory refuses them.
VOICEVOX_CREDIT = {11: "玄野武宏", 21: "剣崎雌雄", 14: "冥鳴ひまり", 52: "雀松朱司", 53: "麒ヶ島宗麟",
                   107: "東北ずん子", 108: "東北きりたん", 109: "東北イタコ"}


DEFAULT_VOICE = {"engine": "voicevox", "voice": 11, "speed": 1.4}   # used when a spec has no "voice"


def credit_line(spec):
    """The credit text the voice's terms require in the post description (None when no credit is needed)."""
    v = spec.get("voice", DEFAULT_VOICE)
    if v.get("engine", "voicevox") == "voicevox":
        return f"VOICEVOX:{VOICEVOX_CREDIT[int(v.get('voice', DEFAULT_VOICE['voice']))]}"
    return None


def build_timing(spec, waves):
    """Place every line; write narration/<id>_voice.wav and timing/<id>.json."""
    sid_of = lambda k: f"s{k + 1}"
    t, cues, starts, durs = LEAD, [], [], []
    for k, sc in enumerate(spec["scenes"]):
        if k:
            t += SCENE_GAP
        starts.append(t)
        for j, ln in enumerate(sc["lines"]):
            d = (len(waves[k][j]) / SR) if waves else max(1.4, len(ln["text"].replace("\n", "").replace("|", "")) / READ_CPS)
            cues.append((k, j, t, d, ln["text"]))
            durs.append(d)
            t += d + LINE_GAP
    total = round(t - LINE_GAP + spec.get("tail", TAIL), 2)
    cut = [0.0] + [round(s - CUT_LEAD, 2) for s in starts[1:]]
    scenes = [{"id": sid_of(k), "start": cut[k], "end": cut[k + 1] if k + 1 < len(cut) else total,
               "note": sc.get("note", sc["type"])} for k, sc in enumerate(spec["scenes"])]
    subs, marks = [], {}
    for n, (k, j, a, d, text) in enumerate(cues):
        nxt = cues[n + 1] if n + 1 < len(cues) else None
        end = (nxt[2] - 0.08) if nxt and nxt[0] == k else min(a + d + 0.35, scenes[k]["end"] - 0.05)
        if not nxt:
            end = total - 0.15
        pieces = text.split("|")
        cuts = SPLITS.get((k, j)) or []
        if len(cuts) != len(pieces) - 1:
            L = [len(p) for p in pieces]
            cuts = [sum(L[:i + 1]) / sum(L) * d for i in range(len(L) - 1)]
        bounds = [max(0.0, a - 0.06)] + [a + c for c in cuts] + [end]
        for i, piece in enumerate(pieces):
            subs.append({"id": f"{sid_of(k)}_l{j}" + (f"_{i}" if len(pieces) > 1 else ""),
                         "start": round(bounds[i], 2), "end": round(bounds[i + 1] - (0.04 if i < len(pieces) - 1 else 0), 2),
                         "text": piece.strip()})
        marks[f"{sid_of(k)}_L{j}"] = round(a, 2)
        marks[f"{sid_of(k)}_E{j}"] = round(a + d, 2)
    telops = []
    for k, sc in enumerate(spec["scenes"]):
        sid, sc_ids = sid_of(k), [s["id"] for s in subs if s["id"].startswith(sid_of(k) + "_")]
        a = 0.0 if k == 0 else scenes[k]["start"] + 0.1
        if sc["type"] == "big":   # the big statement stands in for its own subtitles (drawn by the layout)
            telops.append({"id": f"{sid}_big", "start": a, "end": round(scenes[k]["end"] - 0.1, 2),
                           "text": sc["text"], "covers": sc_ids})
        text = sc.get("headline") if sc["type"] == "hook" else sc.get("telop")
        if not text:
            continue
        hide = sc_ids if (sc.get("hide_subs") or (sc["type"] == "cta" and sc.get("kind") != "line")) else sc_ids[:1] if sc["type"] == "hook" else []
        telops.append({"id": f"{sid}_t", "start": a, "end": round(scenes[k]["end"] - 0.1, 2), "text": text,
                       **({"covers": hide} if hide else {})})
    data = {"video": f"{spec['id']}.mp4", "status": "factory build (台本の行ごとに音声合成、時刻は自動)",
            "scenes": scenes, "subtitles": subs, "telops": telops, "marks": marks,
            "bgm": BGM[spec.get("bgm", "drive")]}
    if waves:
        voice = np.zeros(int(total * SR) + SR)
        for (k, j, a, d, _), x in zip(cues, [x for ws in waves for x in ws]):
            i = int(a * SR)
            voice[i:i + len(x)] += x[: len(voice) - i]
        os.makedirs(os.path.join(PROJ, "narration"), exist_ok=True)
        vpath = os.path.join(PROJ, "narration", f"{spec['id']}_voice.wav")
        pcm = (np.clip(voice / (np.max(np.abs(voice)) + 1e-9) * 0.9, -1, 1) * 32767).astype(np.int16)
        with wave.open(vpath, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
        data["audio"] = {"file": f"../narration/{spec['id']}_voice.wav", "cut": 0.0, "at": 0.0}
    os.makedirs(os.path.join(PROJ, "timing"), exist_ok=True)
    with open(os.path.join(PROJ, "timing", f"{spec['id']}.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return mc.Timing(spec["id"])


# ---------------------------------------------------------------- motion (MC_MOTION=1: livelier camera and cuts)
import math  # noqa: E402

from engine import ease_out_cubic  # noqa: E402

MOTION = os.environ.get("MC_MOTION") == "1"
_photos = {}


def photo(key):
    """Background still: lighter blur and darkening than the series default when MC_MOTION is on."""
    if not MOTION:
        return edu.photo(key)
    if key not in _photos:
        name, masks = edu.IMG[key]
        _photos[key] = mc.Photo(name, "neutral", blur=float(os.environ.get("MC_BG_BLUR", 2.5)),
                                darken=float(os.environ.get("MC_BG_DARK", 0.42)), masks=masks)
    return _photos[key]


def backdrop(head, dur):
    """Full-screen photos with a stronger move than nx.backdrop: a zoom-in snap at each cut, then a clear
    push-in or pull-out with a sideways drift (alternating per shot)."""
    shots = []
    for k, (t0, key, src) in enumerate(head):
        t1 = head[k + 1][0] if k + 1 < len(head) else dur
        shots.append((t0, photo(key), t1 - t0 + 0.4, max(0.0, min(1.0, (src[1] + src[3]) / 2)), (-1, 1)[k % 2]))

    def one(i, t):
        t0, ph, d, cy, drift = shots[i]
        p = max(0.0, min(1.0, (t - t0) / max(0.1, d)))
        snap = 0.10 * (1 - ease_out_cubic(max(0.0, min(1.0, (t - t0) / 0.45))))
        z = (1.08 + 0.14 * p) if drift > 0 else (1.22 - 0.14 * p)
        return ph.render(z + snap, 0.5 + 0.16 * drift * (p - 0.5), cy).convert("RGBA")

    def fn(t):
        k = max(i for i, s in enumerate(shots) if t >= s[0] or i == 0)
        fr = one(k, t)
        if k and t - shots[k][0] < 0.22:
            fr = Image.blend(one(k - 1, t), fr, (t - shots[k][0]) / 0.22)
        return fr
    return fn


class Punch:
    """Camera push on the beats: the whole frame zooms in a little and settles (scene-local times)."""

    def __init__(self, times, amt=0.03, dur=0.42):
        self.times, self.amt, self.dur = sorted(times), amt, dur

    def draw(self, frame, t):
        live = [t0 for t0 in self.times if 0 <= t - t0 < self.dur]
        if not live:
            return
        p = (t - live[-1]) / self.dur
        z = 1 + self.amt * (1 - ease_out_cubic(p)) * min(1.0, p * 8)
        cw, ch = int(W / z), int(frame.height / z)
        x0, y0 = (W - cw) // 2, (frame.height - ch) // 2
        frame.paste(frame.crop((x0, y0, x0 + cw, y0 + ch)).resize(frame.size, Image.BILINEAR), (0, 0))


class Shake:
    """A short, decaying shake of the whole frame (for the hook's stamp)."""

    def __init__(self, t, amp=16, dur=0.35):
        self.t, self.amp, self.dur = t, amp, dur

    def draw(self, frame, t):
        p = (t - self.t) / self.dur
        if not 0 <= p < 1:
            return
        a = self.amp * (1 - p) ** 2
        dx, dy = int(a * math.sin(p * 37)), int(a * 0.6 * math.cos(p * 29))
        frame.paste(frame.copy(), (dx, dy))


class DrawMark:
    """A red circle (or yellow highlighter) drawn on over dur seconds, around a frame box."""

    def __init__(self, box, t, kind="circle", dur=0.4, color=RED):
        self.box, self.t, self.kind, self.dur, self.color = box, t, kind, dur, color

    def draw(self, frame, t):
        p = (t - self.t) / self.dur
        if p < 0:
            return
        p = min(1.0, p)
        x0, y0, x1, y1 = self.box
        ss = 2
        pad = 30
        w, h = int(x1 - x0) + pad * 2, int(y1 - y0) + pad * 2
        layer = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        if self.kind == "circle":
            e = ease_out_cubic(p)
            d.arc((pad * ss * 0.4, pad * ss * 0.4, (w - pad * 0.4) * ss, (h - pad * 0.4) * ss), -100, -100 + 370 * e,
                  fill=self.color + (255,), width=9 * ss)
        else:   # highlighter band over the text
            d.rectangle((pad * ss, (pad + (y1 - y0) * 0.55) * ss, (pad + (x1 - x0) * ease_out_cubic(p)) * ss,
                         (pad + (y1 - y0) * 0.98) * ss), fill=(255, 214, 10, 110))
        frame.alpha_composite(layer.resize((w, h), Image.LANCZOS), (int(x0 - pad), int(y0 - pad)))


def _mark(img, box):
    img.info["mark"] = tuple(int(v) for v in box)
    return img


def prop_ad(head, text, size=92, w=720, note=None):
    """Sample job-ad / review card: grey head pill, big text; info['mark'] = the text box."""
    body = edu3.multiline(text.split("\n"), size, gap=1.25)
    h = body.height + 150 + (60 if note else 0)
    img, pad = nx.card(w, h, r=34)
    img.alpha_composite(mc.pill(head, 34, bg=(232, 236, 242), fg=GREY, weight=700, padx=20, pady=9), (pad + 40, pad + 34))
    x, y = pad + (w - body.width) // 2, pad + 120
    img.alpha_composite(body, (x, y))
    if note:
        paste_mid(img, label(note, 34, 700, GREY), pad + w / 2, pad + h - 44)
    return _mark(img, (x, y, x + body.width, y + body.height))


def prop_doc(title, rows, hi=0, w=820):
    """Form / résumé snippet: title band and label-value rows; info['mark'] = the highlighted value."""
    rh = 112
    h = 110 + rh * len(rows) + 30
    img, pad = nx.card(w, h, r=28)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((pad, pad, pad + w, pad + 96), 28, fill=(236, 240, 246))
    d.rectangle((pad, pad + 60, pad + w, pad + 96), fill=(236, 240, 246))
    img.alpha_composite(label(title, 40, 900, INK), (pad + 40, pad + 24))
    box = None
    for i, (k, v) in enumerate(rows):
        y = pad + 120 + rh * i
        img.alpha_composite(label(k, 40, 700, GREY), (pad + 44, y + 30))
        val = edu3.multiline([v], 64)
        img.alpha_composite(val, (pad + 300, y + 14))
        if i == hi:
            box = (pad + 300, y + 14, pad + 300 + val.width, y + 14 + val.height)
        if i < len(rows) - 1:
            d.line([(pad + 40, y + rh), (pad + w - 40, y + rh)], fill=(225, 228, 234), width=3)
    return _mark(img, box)


def prop_phone(kind, title="", body="", app="お知らせ"):
    """Phone (no real app): a notification banner, a feed of posts, or a list of saved job ads."""
    ph, (x0, y0, x1, y1) = mc.phone_frame(w=560, h=700, r=60)
    d = ImageDraw.Draw(ph)
    box = None
    if kind == "notice":
        paste_mid(ph, label("12:30", 64, 700, (60, 66, 80)), (x0 + x1) / 2, y0 + 110)
        bw = x1 - x0 - 40
        b, bp = nx.card(bw, 230, r=26)
        b.alpha_composite(mc.pill(app, 26, bg=TEAL, padx=12, pady=5), (bp + 24, bp + 22))
        b.alpha_composite(edu3.multiline([title], 44), (bp + 24, bp + 76))
        b.alpha_composite(label(body, 32, 500, GREY), (bp + 24, bp + 160))
        bx, by = x0 + 20 - bp, y0 + 190 - bp
        ph.alpha_composite(b, (bx, by))
        box = (bx + bp, by + bp, bx + bp + bw, by + bp + 230)
    elif kind == "feed":
        for i in range(3):
            y = y0 + 40 + i * 205
            d.rounded_rectangle((x0 + 30, y, x1 - 30, y + 180), 22, fill=(255, 255, 255), outline=(225, 228, 234), width=3)
            d.rounded_rectangle((x0 + 50, y + 20, x0 + 190, y + 160), 16, fill=(210, 226, 232))
            for k, ww in enumerate((220, 160)):
                d.rounded_rectangle((x0 + 215, y + 40 + k * 44, x0 + 215 + ww, y + 64 + k * 44), 10, fill=(215, 219, 226))
            heart = label("♥", 44, 900, RED)
            ph.alpha_composite(heart, (x0 + 220, y + 118))
            ph.alpha_composite(label("投稿", 28, 700, GREY), (x1 - 110, y + 125))
    elif kind == "saved":
        ph.alpha_composite(label("保存した求人", 40, 900, INK), (x0 + 34, y0 + 36))
        for i in range(4):
            y = y0 + 120 + i * 140
            d.rounded_rectangle((x0 + 26, y, x1 - 26, y + 118), 20, fill=(255, 255, 255), outline=(225, 228, 234), width=3)
            ph.alpha_composite(mc.bookmark_icon(46, YELLOW), (x0 + 50, y + 34))
            for k, ww in enumerate((260, 190)):
                d.rounded_rectangle((x0 + 120, y + 30 + k * 40, x0 + 120 + ww, y + 52 + k * 40), 10, fill=(215, 219, 226))
        box = (x0 + 40, y0 + 130, x0 + 110, y0 + 120 + 3 * 140 + 100)
    return _mark(ph, box) if box else ph


def prop_numbers(items):
    """Two big numbers side by side (label above); info['mark'] = the second number."""
    cards = []
    for k, (lab, val) in enumerate(items):
        img, pad = nx.card(420, 300, r=30, edge=(TEAL, ORANGE)[k % 2])
        paste_mid(img, label(lab, 46, 700, GREY), pad + 210, pad + 70)
        paste_mid(img, edu3.multiline([val], 104, align="center"), pad + 210, pad + 190)
        cards.append((img, pad))
    w = sum(c[0].width for c in cards) - 40
    out = Image.new("RGBA", (w, cards[0][0].height), (0, 0, 0, 0))
    out.alpha_composite(cards[0][0], (0, 0))
    out.alpha_composite(cards[1][0], (cards[0][0].width - 40, 0))
    p2 = cards[1][1]
    return _mark(out, (cards[0][0].width - 40 + p2 + 30, p2 + 120, cards[0][0].width - 40 + p2 + 390, p2 + 270))


def prop_code(w=800, h=520):
    """A schematic code editor (coloured bars, no real code)."""
    img, pad = nx.card(w, h, r=26, fill=(30, 34, 44, 250))
    d = ImageDraw.Draw(img)
    for i, c in enumerate(((236, 94, 94), (240, 190, 60), (90, 200, 120))):
        d.ellipse((pad + 30 + i * 40, pad + 26, pad + 52 + i * 40, pad + 48), fill=c)
    img.alpha_composite(label("</>", 40, 900, (120, 200, 255)), (pad + w - 110, pad + 16))
    cols = [(120, 200, 255), (240, 160, 90), (150, 220, 150), (200, 160, 240)]
    lens = [0.5, 0.7, 0.35, 0.62, 0.45, 0.75, 0.3, 0.55]
    for i, ln in enumerate(lens):
        y = pad + 90 + i * 52
        d.text((pad + 30, y - 6), str(i + 1), fill=(110, 118, 136), font=mc.font(28, 500))
        ind = 60 * (i % 3 == 1)
        d.rounded_rectangle((pad + 90 + ind, y, pad + 90 + ind + int((w - 160) * ln), y + 22), 8, fill=cols[i % 4])
    return img


def prop_qa(q, a):
    """Interview Q (interviewer, left) and A (applicant, right); info['mark'] = the answer bubble."""
    hq = mc.pill("面接官", 28, bg=(232, 236, 242), fg=GREY, weight=700, padx=14, pady=6)
    ha = mc.pill("自分", 28, bg=TEAL, weight=700, padx=14, pady=6)
    bq = edu3.bubble([q], w=640, size=64, head=hq)
    ba = edu3.bubble([a], w=560, size=80, head=ha, tail="right", tone="ok")
    out = Image.new("RGBA", (900, bq.height + ba.height + 10), (0, 0, 0, 0))
    out.alpha_composite(bq, (0, 0))
    out.alpha_composite(ba, (900 - ba.width, bq.height + 10))
    return _mark(out, (900 - ba.width + 60, bq.height + 60, 900 - 60, bq.height + ba.height - 20))


def prop_icon(kind, text=""):
    """A big round icon (headset / phone / bag / document / book) with rings and a caption."""
    s = 300
    out = Image.new("RGBA", (560, 460), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    cx, cy = 280, 190
    for r, a in ((230, 50), (195, 90)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, a), width=6)
    d.ellipse((cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2), fill=TEAL)
    ic = {"headset": lambda: edu3.headset_icon(190), "phone": lambda: nx.edu.phone_icon(220, TEAL),
          "bag": lambda: mc.bag_icon(180, (255, 255, 255)), "doc": lambda: mc.doc_icon(180, (255, 255, 255)),
          "book": lambda: mc.book_icon(180, (255, 255, 255))}[kind]()
    paste_mid(out, ic, cx, cy)
    if text:
        paste_mid(out, mc.pill(text, 40, bg=(255, 255, 255), fg=INK, padx=24, pady=10), cx, 420)
    return out


PROPS = {"ad": lambda p: prop_ad(p["head"], p["text"], p.get("size", 92), p.get("w", 720), p.get("note")),
         "doc": lambda p: prop_doc(p["title"], p["rows"], p.get("hi", 0)),
         "phone": lambda p: prop_phone(p["phone"], p.get("title", ""), p.get("body", ""), p.get("app", "お知らせ")),
         "numbers": lambda p: prop_numbers(p["items"]), "code": lambda p: prop_code(),
         "qa": lambda p: prop_qa(p["q"], p["a"]), "icon": lambda p: prop_icon(p["icon"], p.get("text", ""))}


# ---------------------------------------------------------------- layouts (one per scene type)
def line_t(tm, sid, sc, j, default=0):
    """Scene-local time of line j (clamped) for timing an element to the words; 0.5 = halfway through line 0."""
    j = default if j is None else j
    k = max(0, min(int(j), len(sc["lines"]) - 1))
    a = tm.mark(sid, f"{sid}_L{k}")
    return a + (float(j) - int(j)) * (tm.mark(sid, f"{sid}_E{k}") - a)


def tel(tm, sid, size=None):  # noqa: D401
    tid = f"{sid}_t"
    if tid not in tm.tel:
        return []
    lines = tm.tel[tid]["text"].count("\n") + 1
    return [nx.telop(tm, sid, tid, size or (84 if lines <= 2 else 72), cy=mc.TOP_CY + (20 if lines > 2 else 0))]


def hook_size(text, top=108, width=860):
    n = max(len(ln.replace("{", "").replace("}", "")) for ln in text.split("\n"))
    return int(min(top, width / max(1, n)))


def lay_hook(tm, sid, sc, spec):
    if sc.get("prop"):
        return lay_hook_prop(tm, sid, sc, spec)
    if sc.get("center"):   # the question itself, large in the middle of the first frame
        ov = [nx.Flash(0.0), nx.topic(spec.get("topic", "未経験転職"), cy=sc.get("topic_y", 560)),
              at(W / 2, sc.get("y", 800), mc.emph(sc["headline"], sc.get("size") or hook_size(sc["headline"])), 0.0,
                 anim="punch", dur_in=0.28)]
    else:
        ov = [nx.Flash(0.0), nx.topic(spec.get("topic", "未経験転職"))] + tel(tm, sid)
    se = []
    if sc.get("big"):
        t = line_t(tm, sid, sc, sc.get("big_at"), 0) + 0.15
        ov.append(at(W / 2, 780, mc.emph(sc["big"], 130), t, anim="punch", dur_in=0.25))
        se.append((t, "hit", 1.0))
    if sc.get("card"):   # e.g. a sample job-ad phrase in a speech bubble
        c = sc["card"]
        t = c.get("t", 0.05)
        head = mc.pill(c.get("head", "例"), 30, bg=(232, 236, 242), fg=GREY, weight=700, padx=18, pady=8)
        ov.append(at(W / 2, c.get("y", 820), edu3.bubble(c["text"].split("\n"), w=c.get("w", 760), size=c.get("size", 64),
                                                          head=head), t, anim="punch", dur_in=0.25))
        se.append((t, "hit", 1.0))
    if sc.get("sub"):
        t = line_t(tm, sid, sc, sc.get("sub_at"), 1)
        ov.append(at(W / 2, 1080, mc.emph(sc["sub"], 72), t, anim="pop"))
        se.append((t, "accent", 0.9))
    return ov, se


def lay_hook_prop(tm, sid, sc, spec):
    """Hook with a concrete object: the question (top), the object slamming in, a drawn mark on its key part,
    and a red stamp with a shake at the end of the first line. `fx` picks the entrance: slam / down / left / punch."""
    pr = sc["prop"]
    img = PROPS[pr["kind"]](pr)
    cy = pr.get("y", 990 if pr["kind"] == "phone" else 880)
    fx = sc.get("fx", "slam")
    size = sc.get("size") or hook_size(sc["headline"], top=100, width=900)
    head = at(W / 2, mc.TOP_CY + (10 if sc["headline"].count("\n") else 0), mc.emph(sc["headline"], size), 0.0,
              anim="punch", dur_in=0.25)
    anim = {"slam": "punch", "down": "down", "left": "left", "punch": "punch"}[fx]
    ov = [nx.Flash(0.0, 0.25, 0.9), nx.topic(spec.get("topic", "未経験転職"), cy=200), head,
          at(W / 2, cy, img, 0.06, anim=anim, dur_in=0.22 if fx == "slam" else 0.32)]
    se = [(0.06, "hit", 1.0)]
    beats = [0.06]
    end = tm.mark(sid, f"{sid}_E0")
    if img.info.get("mark") and sc.get("mark", "circle"):
        x0, y0, x1, y1 = img.info["mark"]
        ox, oy = W / 2 - img.width / 2, cy - img.height / 2
        tmk = line_t(tm, sid, sc, sc.get("mark_at", 0.45), 0)
        ov.append(DrawMark((ox + x0, oy + y0, ox + x1, oy + y1), tmk, kind=sc.get("mark", "circle")))
        se.append((tmk, "accent", 0.9))
        beats.append(tmk)
    if sc.get("stamp"):
        ts = max(0.5, end - 0.15)
        sy = cy - 40 if pr["kind"] == "icon" else min(cy + img.height / 2 + 10, 1400)
        sx = W / 2 + (250 if pr["kind"] == "icon" else sc.get("stamp_dx", 170))
        ov.append(at(sx, sy, nx.stamp(sc["stamp"], size=64), ts,
                     anim="punch", dur_in=0.2))
        ov.append(Shake(ts + 0.05))
        se.append((ts, "hit", 1.0))
        beats.append(ts)
    ov.append(Punch(beats, amt=0.06))
    return ov, se


def side_box(d, w=410):
    return nx.money_box(d.get("head", ""), d.get("label", ""), d.get("value", ""), w=w,
                        head_color=COLORS.get(d.get("color", "teal"), TEAL))


def lay_compare(tm, sid, sc, spec):
    L, R = sc["left"], sc["right"]
    tl, tr = line_t(tm, sid, sc, L.get("at"), 0), line_t(tm, sid, sc, R.get("at"), min(1, len(sc["lines"]) - 1))
    ov = tel(tm, sid) + [at(290, 830, side_box(L, 380), tl - 0.05, anim="pop"),
                         at(790, 830, side_box(R, 380), tr - 0.05, anim="pop")]
    se = [(tl - 0.05, "pop", 0.8), (tr - 0.05, "pop_hi", 0.8)]
    if sc.get("vs"):
        ov.append(at(W / 2, 830, label(sc["vs"], 96, 900, YELLOW), tr + 0.2, anim="punch"))
    if sc.get("tag"):
        ov.append(at(W / 2, 560, tag_pill(sc["tag"]), 0.1, anim="fade"))
    if sc.get("stamp"):
        t = line_t(tm, sid, sc, sc.get("stamp_at"), len(sc["lines"]) - 1)
        ov += [at(W / 2, 820, nx.stamp(sc["stamp"], size=54), t, anim="punch", dur_in=0.25), nx.Flash(t, 0.16, 0.35)]
        se.append((t, "accent", 1.0))
    if sc.get("note"):
        t = line_t(tm, sid, sc, sc.get("note_at"), len(sc["lines"]) - 1) + 0.3
        ov.append(at(W / 2, 1090, mc.emph(sc["note"], 60), t, anim="pop"))
    return ov, se


def lay_breakdown(tm, sid, sc, spec):
    parts = sc["parts"]
    total = sum(p["value"] for p in parts)
    times = [line_t(tm, sid, sc, p.get("at"), 0) + 0.2 + 0.4 * k for k, p in enumerate(parts)]
    bar = edu.GrowBar(100, 720, 880, 130, [(p["value"], COLORS.get(p.get("color"), TEAL), p["label"], t)
                                            for p, t in zip(parts, times)], total)
    ov = tel(tm, sid) + [at(W / 2, 600, tag_pill(sc.get("tag", "割合はイメージ")), 0.1, anim="fade"), bar]
    se = [(t, "pop" if k % 2 == 0 else "pop_hi", 0.8) for k, t in enumerate(times)]
    xs = {1: [540], 2: [300, 780], 3: [190, 520, 850]}.get(len(parts), [])
    for k, (p, x) in enumerate(zip(parts, xs)):
        if not p.get("note"):
            continue
        t = line_t(tm, sid, sc, p.get("note_at"), min(k, len(sc["lines"]) - 1))
        img, pad = nx.card(270, 180, r=26, edge=COLORS.get(p.get("color"), TEAL))
        paste_mid(img, edu3.multiline(p["note"].split("\n"), 32, align="center", gap=1.4), pad + 135, pad + 90)
        ov.append(at(x, 920, img, t, anim="pop"))
        se.append((t, "click", 0.9))
    if sc.get("caption"):      # at the end of its line, after that line's note
        j = max(0, min(int(sc.get("caption_at", len(sc["lines"]) - 1)), len(sc["lines"]) - 1))
        t = tm.mark(sid, f"{sid}_E{j}")
        ov.append(at(W / 2, 1140, mc.emph(sc["caption"], 64), t, anim="pop"))
        se.append((t, "ding", 0.9))
    return ov, se


def lay_checklist(tm, sid, sc, spec):
    items = sc["items"]
    ys = [650 + 160 * k for k in range(len(items))] if len(items) <= 3 else [620 + 130 * k for k in range(len(items))]
    h = 130 if len(items) <= 3 else 112
    ov, se = tel(tm, sid), []
    for k, (it, y) in enumerate(zip(items, ys)):
        text, j = (it, k) if isinstance(it, str) else (it["text"], it.get("at", k))
        t = line_t(tm, sid, sc, j)
        ov.append(at(W / 2, y, edu.check_row(text, w=880, h=h, size=50), 0.1 + 0.08 * k))
        ov.append(at(W / 2, y, edu.check_row(text, checked=True, w=880, h=h, size=50), t, anim="fade", dur_in=0.2))
        se.append((t, "ding" if k == len(items) - 1 else "pop_hi", 0.85))
    if sc.get("badge"):
        t = line_t(tm, sid, sc, sc.get("badge_at"), len(sc["lines"]) - 1) + 0.4
        ov.append(at(W / 2, ys[-1] + 150, mc.pill(sc["badge"], 44, bg=YELLOW, fg=INK, weight=900, padx=30, pady=12), t,
                     anim="pop"))
    return ov, se


def lay_steps(tm, sid, sc, spec):
    items = sc["items"]
    step = 190 if len(items) <= 3 else 150
    ov, se = tel(tm, sid), []
    for k, it in enumerate(items):
        text, j = (it, k) if isinstance(it, str) else (it["text"], it.get("at", k))
        t = line_t(tm, sid, sc, j)
        img, pad = nx.card(880, 130)
        d = ImageDraw.Draw(img)
        d.ellipse((pad + 34, pad + 26, pad + 112, pad + 104), fill=TEAL)
        paste_mid(img, label(str(k + 1), 46, 900, (255, 255, 255)), pad + 73, pad + 64)
        img.alpha_composite(nx.text_img(text, 52), (pad + 140, pad + 36))
        y = 660 + step * k
        ov.append(at(W / 2, y, img, t, anim="pop"))
        if k:
            ov.append(at(W / 2, y - step / 2 - 4, edu.down_arrow(36), t - 0.1))
        se.append((t, "pop" if k % 2 == 0 else "pop_hi", 0.85))
    return ov, se


def lay_cards(tm, sid, sc, spec):
    """Up to 4 small cards (title + sub) in a 2×2 grid, each at its line."""
    ov, se = tel(tm, sid), []
    if sc.get("top"):
        ov.append(at(W / 2, 680, edu.money_card(sc["top"].get("label", ""), sc["top"].get("value", ""), w=820, h=300),
                     0.1))
    cw, xs = (380, (275, 805)) if sc.get("vs") else (420, (300, 780))
    for k, c in enumerate(sc["cards"][:4]):
        t = line_t(tm, sid, sc, c.get("at"), min(k, len(sc["lines"]) - 1))
        img, pad = nx.card(cw, 160, r=28)
        paste_mid(img, label(c["title"], 54 if len(c["title"]) <= 6 else 46, 900, INK), pad + cw / 2, pad + 58)
        if c.get("sub"):
            paste_mid(img, label(c["sub"], 40 if len(c["sub"]) <= 8 else 36, 700, TEAL), pad + cw / 2, pad + 114)
        y0 = 1000 if sc.get("top") else 760
        ov.append(at(xs[k % 2], y0 + (k // 2) * 170, img, t, anim="pop"))
        se.append((t, "pop" if k % 2 == 0 else "pop_hi", 0.8))
        if k == 1 and sc.get("vs"):
            ov.append(at(W / 2, y0, label(sc["vs"], 72, 900, YELLOW), t + 0.15, anim="punch"))
            se.append((t + 0.15, "accent", 0.9))
    return ov, se


def lay_quote(tm, sid, sc, spec):
    t = line_t(tm, sid, sc, sc.get("at"), 0)
    head = mc.pill(sc.get("head", ""), 36, bg=(232, 236, 242), fg=GREY, weight=700, padx=20, pady=9) if sc.get("head") else None
    q = edu3.bubble(sc["quote"], w=860, size=64, head=head)
    cy = 880 if sc.get("stamp") else 900
    ov, se = tel(tm, sid) + [at(W / 2, cy, q, t - 0.1, anim="pop")], [(t - 0.1, "click", 0.9)]
    if sc.get("stamp"):
        ts = line_t(tm, sid, sc, sc.get("stamp_at"), len(sc["lines"]) - 1)
        ov += [at(W / 2 + 120, cy + q.height / 2 + 30, nx.stamp(sc["stamp"], size=48), ts, anim="punch", dur_in=0.25)]
        se.append((ts, "accent", 1.0))
    return ov, se


def lay_big(tm, sid, sc, spec):
    t = line_t(tm, sid, sc, sc.get("at"), 0)
    ov = tel(tm, sid) + [nx.Flash(t, 0.2, 0.5), at(W / 2, 860, mc.emph(sc["text"], 96), t, anim="punch", dur_in=0.3)]
    return ov, [(t, "hit", 1.0), (t + 0.35, "ding_hi", 0.8)]


def lay_cta(tm, sid, sc, spec):
    t = 0.25
    kind = sc.get("kind", "save")
    img = nx.cta_save(300) if kind == "save" else cta_line() if kind == "line" else nx.cta_link()
    return tel(tm, sid) + [at(W / 2, 860, img, t, anim="punch", dur_in=0.3)], [(t, "cta", 1.0)]


def tag_pill(text):
    """「例」「説明用」 tags: readable on a phone (the series default is 26 px)."""
    return mc.pill(text, 34, bg=(232, 236, 242), fg=GREY, weight=700, padx=18, pady=8)


def node_card(text, w=300, h=190, size=40, color=TEAL, sub=None):
    img, pad = nx.card(w, h, r=28, edge=color)
    body = edu3.multiline(text.split("\n"), size, align="center", gap=1.3)
    y = pad + h / 2 - (18 if sub else 0)
    paste_mid(img, body, pad + w / 2, y)
    if sub:
        paste_mid(img, label(sub, 28, 700, GREY), pad + w / 2, pad + h - 30)
    return img


def lay_flow(tm, sid, sc, spec):
    """Rows of 2-3 boxes joined by arrows (who → whom, step → step); each row at its line.
    rows: [{"nodes": ["a", "b"], "arrows": ["label"], "at": j, "head": "row title", "colors": [...]}]"""
    ov, se = tel(tm, sid), []
    rows = sc["rows"]
    y0 = sc.get("y", 700 if len(rows) == 1 else 640)
    gap = 300 if len(rows) == 2 else 250
    for r, row in enumerate(rows):
        nodes = row["nodes"]
        n = len(nodes)
        w = {2: 340, 3: 270}.get(n, 300)
        xs = {2: [270, 810], 3: [190, 540, 890]}.get(n, [540])
        y = y0 + r * gap + (40 if row.get("head") else 0)
        t = line_t(tm, sid, sc, row.get("at"), min(r, len(sc["lines"]) - 1))
        if row.get("head"):
            ov.append(at(W / 2, y - 150, mc.pill(row["head"], 40, bg=(255, 255, 255), fg=INK, padx=24, pady=9), t - 0.1,
                         anim="fade"))
        cols = row.get("colors", [])
        for i, (txt, x) in enumerate(zip(nodes, xs)):
            col = COLORS.get(cols[i] if i < len(cols) else "teal", TEAL)
            ti = t + (0.35 * i if row.get("stagger", True) else 0)
            ov.append(at(x, y, node_card(txt, w=w, color=col, size=row.get("size", 54 if n <= 2 else 46)), ti,
                         anim="pop"))
            se.append((ti, "pop" if i % 2 == 0 else "pop_hi", 0.75))
            if i:
                xa = (xs[i - 1] + x) / 2
                ov.append(at(xa, y, mc.arrow(54, 46), ti - 0.12, anim="left"))
                labs = row.get("arrows", [])
                if i - 1 < len(labs) and labs[i - 1]:
                    ov.append(at(xa, y - (62 if row.get("head") else 130), mc.pill(labs[i - 1], 36, bg=YELLOW, fg=INK,
                                                                                 padx=16, pady=7), ti,
                                 anim="pop"))
    if sc.get("note"):
        t = line_t(tm, sid, sc, sc.get("note_at"), len(sc["lines"]) - 1) + 0.2
        ov.append(at(W / 2, sc.get("note_y", 1120), mc.emph(sc["note"], 58), t, anim="pop"))
        se.append((t, "accent", 0.9))
    if sc.get("tag"):
        ov.append(at(W / 2, 480, tag_pill(sc["tag"]), 0.1, anim="fade"))
    return ov, se


def lay_calc(tm, sid, sc, spec):
    """A worked calculation, one row at a time; the last row is the answer (yellow).
    rows: [{"text": "片道 {+30分}", "at": j}, ...]"""
    rows = sc["rows"]
    ov, se = tel(tm, sid), []
    if sc.get("tag"):
        ov.append(at(W / 2, 540, tag_pill(sc["tag"]), 0.1, anim="fade"))
    y0, step = 680, 130
    for i, r in enumerate(rows):
        t = line_t(tm, sid, sc, r.get("at"), 0) + r.get("delay", 0)
        last = i == len(rows) - 1
        img, pad = nx.card(820, 110, r=26, edge=YELLOW if last else None,
                           fill=(255, 246, 200, 250) if last else (255, 255, 255, 246))
        paste_mid(img, nx.text_img(r["text"], 58 if last else 52), pad + 410, pad + 55)
        ov.append(at(W / 2, y0 + step * i, img, t, anim="punch" if last else "left", dur_in=0.25))
        se.append((t, "hit" if last else "click", 0.9 if last else 0.75))
    return ov, se


def lay_memo(tm, sid, sc, spec):
    """A phone memo: lines are typed in at their narration lines (no real app, no personal data)."""
    ov, se = tel(tm, sid), []
    ph, box = mc.phone_frame(w=640, h=720, r=60)
    d = ImageDraw.Draw(ph)
    x0, y0, x1, _ = box
    d.rectangle((x0, y0, x1, y0 + 90), fill=(245, 246, 248))
    paste_mid(ph, label(sc.get("title", "メモ"), 42, 900, INK), (x0 + x1) / 2, y0 + 48)
    ov.append(at(W / 2, 860, ph, 0.05, anim="up"))
    top = 860 - ph.height / 2 + y0 + 140
    for i, it in enumerate(sc["items"]):
        t = line_t(tm, sid, sc, it.get("at"), 0) + it.get("delay", 0)
        txt = edu3.multiline(it["text"].split("\n"), 52, gap=1.3)
        dot = mc.pill(it.get("tag", "・"), 34, bg=TEAL, padx=16, pady=8)
        row = Image.new("RGBA", (580, max(txt.height, dot.height) + 10), (0, 0, 0, 0))
        row.alpha_composite(dot, (0, 4))
        row.alpha_composite(txt, (dot.width + 16, 0))
        ov.append(at(W / 2, top + 175 * i + row.height / 2, row, t, anim="left", dur_in=0.3))
        se.append((t, "click", 0.8))
    return ov, se


def lay_build(tm, sid, sc, spec):
    """One card (例: 回答・志望動機) whose sentence is assembled piece by piece; pieces: [{"text", "at", "tag"}]."""
    ov, se = tel(tm, sid), []
    pieces = sc["pieces"]
    rows = [edu3.multiline(p["text"].split("\n"), sc.get("size", 52), gap=1.32) for p in pieces]
    lh = [r.height + 34 for r in rows]
    w, h = 940, sum(lh) + 130
    card_img, pad = nx.card(w, h, r=30)
    head = mc.pill(sc.get("head", "例"), 36, bg=(232, 236, 242), fg=GREY, weight=700, padx=20, pady=9)
    card_img.alpha_composite(head, (pad + 36, pad + 26))
    cy = sc.get("y", 860)
    ov.append(at(W / 2, cy, card_img, 0.05, anim="up"))
    top = cy - card_img.height / 2 + pad + 100
    y = top
    for p, r, hgt in zip(pieces, rows, lh):
        t = line_t(tm, sid, sc, p.get("at"), 0) + p.get("delay", 0)
        tag = mc.pill(p["tag"], 32, bg=COLORS.get(p.get("color", "teal"), TEAL), padx=14, pady=7) if p.get("tag") else None
        row = Image.new("RGBA", (w - 80, hgt), (0, 0, 0, 0))
        x = 0
        if tag:
            row.alpha_composite(tag, (0, 6))
            x = tag.width + 14
        row.alpha_composite(r, (x, 0))
        ov.append(at(W / 2, y + hgt / 2, row, t, anim="fade", dur_in=0.3))
        se.append((t, "pop_hi", 0.7))
        y += hgt
    if sc.get("stamp"):
        ts = line_t(tm, sid, sc, sc.get("stamp_at"), len(sc["lines"]) - 1)
        ov.append(at(W / 2 + 200, cy + card_img.height / 2 - 30, nx.stamp(sc["stamp"], size=44), ts, anim="punch",
                     dur_in=0.25))
        se.append((ts, "accent", 0.9))
    return ov, se


def cta_line(w=900, h=300):
    """Closing card: MakeCareer free consultation via the LINE on the profile (no logo, no button, no URL)."""
    img, pad = nx.card(w, h, edge=YELLOW)
    ic = Image.new("RGBA", (170, 170), (0, 0, 0, 0))
    ImageDraw.Draw(ic).ellipse((0, 0, 169, 169), fill=TEAL)
    paste_mid(ic, mc.chat_icon(110, (255, 255, 255)), 85, 88)
    img.alpha_composite(ic, (pad + 40, pad + (h - 170) // 2))
    body = edu3.multiline(["MakeCareerの", "無料相談のご案内", "プロフィールの{LINE}へ"], 52, gap=1.34)
    img.alpha_composite(body, (pad + 40 + 170 + 36, pad + (h - body.height) // 2))
    return img


LAYOUTS = {"hook": lay_hook, "compare": lay_compare, "breakdown": lay_breakdown, "checklist": lay_checklist,
           "steps": lay_steps, "cards": lay_cards, "quote": lay_quote, "big": lay_big, "cta": lay_cta,
           "flow": lay_flow, "calc": lay_calc, "memo": lay_memo, "build": lay_build}


def backgrounds(tm, sid, sc, k):
    """bg: a key, or [[key, line_index], ...]; default: one still from the pool per scene."""
    bg = sc.get("bg") or BG_POOL[k % len(BG_POOL)]
    items = [(0, bg)] if isinstance(bg, str) else [(0 if n == 0 else line_t(tm, sid, sc, j), key)
                                                   for n, (key, j) in enumerate(bg)]
    for _, key in items:
        if "@" in key and key not in edu3.FACE:
            base, cy = key.split("@")
            base_img = base if base in edu.IMG else base.rsplit("_", 1)[0]
            edu.IMG[key] = edu.IMG[base_img]
            edu3.FACE[key] = (0, float(cy) - 0.1, 1, float(cy) + 0.1)
    return items


TRANS = ["push", "zoom", "pushup", "zoom"]


def build(tm, spec):
    scenes, sfx = [], []
    for k, sc in enumerate(spec["scenes"]):
        sid = f"s{k + 1}"
        ov, se = LAYOUTS[sc["type"]](tm, sid, sc, spec)
        if MOTION:
            if sc["type"] != "hook":
                ov.append(Punch([t for t, _, _ in se], amt=0.025))
            head = edu3.heads(*backgrounds(tm, sid, sc, k))
            trans = sc.get("trans", TRANS[k % len(TRANS)])
            scenes.append(tm.scene(sid, backdrop(head, tm.dur(sid)), ov, trans=trans, trans_dur=0.3))
        else:
            scenes.append(nx.scene(tm, sid, ov, *backgrounds(tm, sid, sc, k)))
        start = tm.scenes[sid]["start"]
        sfx += [(start + t, kind, g) for t, kind, g in se]
    return scenes, sfx


# ---------------------------------------------------------------- QA
def qa(name):
    """Streams, length, loudness and peaks, black frames, long silences, frozen stretches."""
    tm = mc.Timing(name)
    path = os.path.join(mc.OUT_DIR, tm.data["video"])
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,"
                                       "r_frame_rate:format=duration", "-of", "json", path],
                                      capture_output=True, text=True, check=True).stdout)
    v = [s for s in probe["streams"] if s.get("width")][0]
    dur = float(probe["format"]["duration"])
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vf",
                          "blackdetect=d=0.3:pix_th=0.06,freezedetect=n=0.001:d=1.0", "-af",
                          "silencedetect=n=-45dB:d=1.2,ebur128=peak=true", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    loud = [ln.split()[1] for ln in err.splitlines() if ln.strip().startswith("I:")][-1:]
    peak = [ln.split()[1] for ln in err.splitlines() if ln.strip().startswith("Peak:")][-1:]
    problems = []
    if (v["width"], v["height"], v["r_frame_rate"]) != (1080, 1920, "30/1"):
        problems.append("not 1080x1920 30fps")
    if abs(dur - tm.total) > 0.1:
        problems.append(f"length {dur:.2f}s vs {tm.total:.2f}s")
    for key, what in (("black_start", "black frames"), ("freeze_start", "frozen picture"),
                      ("silence_start", "silence > 1.2s")):
        if key in err:
            problems.append(what)
    if peak and float(peak[0]) > -1.0:
        problems.append(f"true peak {peak[0]} dBFS")
    for c in tm.subs:
        if len(mc.subtitle_lines(c["text"])[1]) > 2:
            problems.append(f"subtitle {c['id']} needs 3 lines")
    print(f"{name}: {dur:.2f}s, {v['width']}x{v['height']}, loudness {loud[0] if loud else '?'} LUFS, "
          f"peak {peak[0] if peak else '?'} dBFS — {'OK' if not problems else 'PROBLEMS: ' + '; '.join(problems)}")
    return not problems


def hear(name, flag_below=0.55):
    """Transcribe the synthesised voice and compare each line with the script (we cannot listen ourselves).

    Speech recognition mishears some kanji (求人→旧人), so a low score is a prompt to look, not proof of a fault.
    """
    import difflib
    import re
    model_dir = os.path.join(ROOT, "models", "whisper_small")
    if not os.path.exists(os.path.join(model_dir, "model.bin")):
        print(f"{name}: speech check skipped (run ../fetch_whisper.sh)")
        return True
    from faster_whisper import WhisperModel
    tm = mc.Timing(name)
    if "audio" not in tm.data:
        return True
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(PROJ, "narration", f"{name}_voice.wav"),
                          "-ac", "1", "-ar", "16000", "-f", "s16le", "pipe:1"], capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    model = WhisperModel(model_dir, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(audio, language="ja", word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    words = [(w.start, w.end, w.word) for sg in segs for w in sg.words]
    norm = lambda t: re.sub(r"[\s、。，．！？!?「」『』“”{}（）()…・〜~]", "", t)
    ok, scores = True, []
    for c in tm.subs:
        heard = "".join(w[2] for w in words if c["start"] - 0.05 <= (w[0] + w[1]) / 2 <= c["end"] + 0.05)
        r = difflib.SequenceMatcher(None, norm(c["text"]), norm(heard)).ratio()
        mark = "  " if r >= flag_below else "!!"
        ok = ok and r >= flag_below
        scores.append(r)
        print(f"  {mark} {r:.2f}  {norm(c['text'])}  ← heard: {norm(heard)}")
    print(f"{name}: speech check {'OK' if ok else 'look at the lines marked !!'}"
          f" (mean {np.mean(scores):.2f}, lowest {min(scores):.2f}, {len(scores)} lines)")
    return ok


# ---------------------------------------------------------------- command line
def cmd_build(paths, preview_times=()):
    ok, credits = True, []
    for p in paths:
        spec = load_spec(p)
        tm = build_timing(spec, synth_lines(spec))
        scenes, sfx = build(tm, spec)
        out = nx.render(tm, scenes, preview_times, sfx)
        print("rendered", out, tm.total)
        ok = qa(spec["id"]) and ok
        hear(spec["id"])
        credits.append((spec["id"], credit_line(spec)))
    for name, c in credits:
        print(f"{name}: credit for the post description: {c or '(none needed)'}")
    return ok


def cmd_preview(path, times):
    spec = load_spec(path)
    tm = mc.Timing(spec["id"])
    scenes, _ = build(tm, spec)
    from engine import Finisher, build_timeline
    build_timeline(scenes)
    subs = mc.Subtitles(tm.subs, telops=tm.data.get("telops", []))
    fin, tiles = Finisher(), []
    for t in times:
        k = max(i for i, s in enumerate(scenes) if s.start <= t)
        fr = scenes[k].render(t - scenes[k].start)
        subs.draw(fr, t)
        tiles.append(Image.fromarray(fin.apply(fr.convert("RGB"), 0)).resize((360, 640)))
    sheet = Image.new("RGB", (360 * min(6, len(tiles)), 640 * ((len(tiles) + 5) // 6)), "white")
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % 6) * 360, (i // 6) * 640))
    out = os.path.join(mc.OUT_DIR, "preview", f"{spec['id']}_sheet.jpg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out, quality=88)
    print(out)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "build":
        sys.exit(0 if cmd_build(args) else 1)
    elif cmd == "preview":
        cmd_preview(args[0], [float(x) for x in args[1:]])
    elif cmd == "qa":
        sys.exit(0 if all([qa(n) for n in args]) else 1)
    elif cmd == "hear":
        sys.exit(0 if all([hear(n) for n in args]) else 1)
    elif cmd == "types":
        print("scene types:", ", ".join(LAYOUTS))
        print("backgrounds:", ", ".join(sorted(edu3.FACE)))
        print("bgm presets:", ", ".join(BGM))
    else:
        sys.exit(f"unknown command {cmd!r} (build / preview / qa / types)")
