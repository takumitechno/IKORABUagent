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
os.environ.setdefault("MC_PROJECT", ROOT)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "next-shorts", "src"))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import nx  # noqa: E402,I001  (puts the shared tools on sys.path)
import mc  # noqa: E402
from engine import check_icon  # noqa: E402
from mc import GREY, INK, TEAL, W, YELLOW, label  # noqa: E402
from nx import RED, at, paste_mid  # noqa: E402

edu, edu3 = nx.edu, nx.edu3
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
    for sc in spec["scenes"]:
        out.append([tts.synth(ln.get("say", ln["text"]).replace("\n", ""), speed) for ln in sc["lines"]])
    return out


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
            d = (len(waves[k][j]) / SR) if waves else max(1.4, len(ln["text"].replace("\n", "")) / READ_CPS)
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
        subs.append({"id": f"{sid_of(k)}_l{j}", "start": round(max(0.0, a - 0.06), 2), "end": round(end, 2),
                     "text": text})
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
        hide = sc_ids if (sc.get("hide_subs") or sc["type"] == "cta") else sc_ids[:1] if sc["type"] == "hook" else []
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
        os.makedirs(os.path.join(ROOT, "narration"), exist_ok=True)
        vpath = os.path.join(ROOT, "narration", f"{spec['id']}_voice.wav")
        pcm = (np.clip(voice / (np.max(np.abs(voice)) + 1e-9) * 0.9, -1, 1) * 32767).astype(np.int16)
        with wave.open(vpath, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
        data["audio"] = {"file": f"../narration/{spec['id']}_voice.wav", "cut": 0.0, "at": 0.0}
    os.makedirs(os.path.join(ROOT, "timing"), exist_ok=True)
    with open(os.path.join(ROOT, "timing", f"{spec['id']}.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return mc.Timing(spec["id"])


# ---------------------------------------------------------------- layouts (one per scene type)
def line_t(tm, sid, sc, j, default=0):
    """Scene-local time of line j (clamped) for timing an element to the words; 0.5 = halfway through line 0."""
    j = default if j is None else j
    k = max(0, min(int(j), len(sc["lines"]) - 1))
    a = tm.mark(sid, f"{sid}_L{k}")
    return a + (float(j) - int(j)) * (tm.mark(sid, f"{sid}_E{k}") - a)


def tel(tm, sid, size=None):
    tid = f"{sid}_t"
    if tid not in tm.tel:
        return []
    lines = tm.tel[tid]["text"].count("\n") + 1
    return [nx.telop(tm, sid, tid, size or (84 if lines <= 2 else 72), cy=mc.TOP_CY + (20 if lines > 2 else 0))]


def lay_hook(tm, sid, sc, spec):
    ov = [nx.Flash(0.0), nx.topic(spec.get("topic", "未経験転職"))] + tel(tm, sid)
    se = []
    if sc.get("big"):
        t = line_t(tm, sid, sc, sc.get("big_at"), 0) + 0.15
        ov.append(at(W / 2, 780, mc.emph(sc["big"], 130), t, anim="punch", dur_in=0.25))
        se.append((t, "hit", 1.0))
    if sc.get("sub"):
        t = line_t(tm, sid, sc, sc.get("sub_at"), 1)
        ov.append(at(W / 2, 1080, mc.emph(sc["sub"], 72), t, anim="pop"))
        se.append((t, "accent", 0.9))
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
        ov.append(at(W / 2, 600, nx.ex_tag(sc["tag"]), 0.1, anim="fade"))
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
    ov = tel(tm, sid) + [at(W / 2, 600, nx.ex_tag(sc.get("tag", "割合はイメージ")), 0.1, anim="fade"), bar]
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
    for k, c in enumerate(sc["cards"][:4]):
        t = line_t(tm, sid, sc, c.get("at"), min(k, len(sc["lines"]) - 1))
        img, pad = nx.card(420, 150, r=28)
        paste_mid(img, label(c["title"], 50, 900, INK), pad + 210, pad + 56)
        if c.get("sub"):
            paste_mid(img, label(c["sub"], 34, 700, TEAL), pad + 210, pad + 112)
        y0 = 1000 if sc.get("top") else 760
        ov.append(at(300 if k % 2 == 0 else 780, y0 + (k // 2) * 170, img, t, anim="pop"))
        se.append((t, "pop" if k % 2 == 0 else "pop_hi", 0.8))
    return ov, se


def lay_quote(tm, sid, sc, spec):
    t = line_t(tm, sid, sc, sc.get("at"), 0)
    head = mc.pill(sc.get("head", ""), 30, bg=(232, 236, 242), fg=GREY, weight=700, padx=18, pady=8) if sc.get("head") else None
    q = edu3.bubble(sc["quote"], w=820, size=56, head=head)
    ov, se = tel(tm, sid) + [at(W / 2, 900, q, t - 0.1, anim="pop")], [(t - 0.1, "click", 0.9)]
    if sc.get("stamp"):
        ts = line_t(tm, sid, sc, sc.get("stamp_at"), len(sc["lines"]) - 1)
        ov += [at(W / 2, 1100, nx.stamp(sc["stamp"], size=52), ts, anim="punch", dur_in=0.25)]
        se.append((ts, "accent", 1.0))
    return ov, se


def lay_big(tm, sid, sc, spec):
    t = line_t(tm, sid, sc, sc.get("at"), 0)
    ov = tel(tm, sid) + [nx.Flash(t, 0.2, 0.5), at(W / 2, 860, mc.emph(sc["text"], 96), t, anim="punch", dur_in=0.3)]
    return ov, [(t, "hit", 1.0), (t + 0.35, "ding_hi", 0.8)]


def lay_cta(tm, sid, sc, spec):
    t = 0.25
    img = nx.cta_save(300) if sc.get("kind", "save") == "save" else nx.cta_link()
    return tel(tm, sid) + [at(W / 2, 880, img, t, anim="punch", dur_in=0.3)], [(t, "cta", 1.0)]


LAYOUTS = {"hook": lay_hook, "compare": lay_compare, "breakdown": lay_breakdown, "checklist": lay_checklist,
           "steps": lay_steps, "cards": lay_cards, "quote": lay_quote, "big": lay_big, "cta": lay_cta}


def backgrounds(tm, sid, sc, k):
    """bg: a key, or [[key, line_index], ...]; default: one still from the pool per scene."""
    bg = sc.get("bg") or BG_POOL[k % len(BG_POOL)]
    if isinstance(bg, str):
        return [(0, bg)]
    return [(0 if n == 0 else line_t(tm, sid, sc, j), key) for n, (key, j) in enumerate(bg)]


def build(tm, spec):
    scenes, sfx = [], []
    for k, sc in enumerate(spec["scenes"]):
        sid = f"s{k + 1}"
        ov, se = LAYOUTS[sc["type"]](tm, sid, sc, spec)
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
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(ROOT, "narration", f"{name}_voice.wav"),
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
