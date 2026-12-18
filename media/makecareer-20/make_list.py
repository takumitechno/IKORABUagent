"""out/一覧.md: ID, title, length, format, voice, file, checks (ffprobe, QA and speech-check lines from out/logs/*.log)."""
import glob
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# Self-check scores (internal, out of 100): 対象とhook15 / 学び・図解20 / 映像構成15 / 音声20 / 字幕10 / CTA10 / 技術10.
# The voice item is judged from readings, timing and the speech check only: nobody listened to the audio.
SCORES = {   # 第2版. judged from frames of the MP4s, the speech check and ffprobe/QA; voice capped at 16/20 (not listened to)
    "01": "88", "02": "88", "03": "90", "04": "88", "05": "89", "06": "88", "07": "86（比較カードの文字が「対応」同士で弱い）",
    "08": "87（冒頭のスタンプがアイコンに重なる）", "09": "88", "10": "89", "11": "88", "12": "88", "13": "88", "14": "88",
    "15": "88", "16": "89", "17": "87", "18": "88", "19": "89", "20": "88",
}


def probe(path):
    r = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                                   "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate"
                                   ":format=duration", "-of", "json", path], capture_output=True, text=True).stdout)
    v = next(s for s in r["streams"] if s["codec_type"] == "video")
    a = next((s for s in r["streams"] if s["codec_type"] == "audio"), None)
    ok = (v["codec_name"], v["width"], v["height"], v["r_frame_rate"], v["pix_fmt"]) == ("h264", 1080, 1920, "30/1", "yuv420p") \
        and a is not None and a["codec_name"] == "aac" and a["sample_rate"] == "48000"
    return float(r["format"]["duration"]), ok


def logs():
    qa, hear = {}, {}
    for p in sorted(glob.glob(os.path.join(OUT, "logs", "*.log")), key=os.path.getmtime):
        for ln in open(p, encoding="utf-8", errors="replace"):
            m = re.match(r"(MC_\S+): [\d.]+s, .* loudness (\S+) LUFS, peak (\S+) dBFS — (.*)", ln)
            if m:
                qa[m.group(1)] = (m.group(2), m.group(3), m.group(4).strip())
            m = re.match(r"(MC_\S+): speech check .*\(mean ([\d.]+), lowest ([\d.]+)", ln)
            if m:
                hear[m.group(1)] = (m.group(2), m.group(3))
    return qa, hear


def main():
    qa, hear = logs()
    rows = ["# MakeCareer 転職ショート20本 一覧", "",
            "話者：VOICEVOX 玄野武宏（ノーマル、スタイルID 11）、話速 1.1、抑揚 1.15（冒頭 1.3）。第2版（冒頭の具体物・文字の拡大・背景の切り替え・カメラの動き）。音は聴いて確認していません（数値の検査と音声認識による読みの確認のみ）。", "",
            "| ID | 題名 | 尺 | 採用形式 | 完成ファイル | 書き出し検査 | 読み上げ一致（平均／最低） | 自己採点 |",
            "|---|---|---|---|---|---|---|---|"]
    for p in sorted(glob.glob(os.path.join(HERE, "specs", "MC_*.json"))):
        s = json.load(open(p))
        mp4 = os.path.join(OUT, s["id"] + ".mp4")
        if os.path.exists(mp4):
            dur, ok = probe(mp4)
            dur_s = f"{dur:.1f}秒"
        else:
            dur_s, ok = "未出力", False
        q = qa.get(s["id"])
        qs = (f"{'OK' if ok else '要確認'}・{q[0]} LUFS・TP {q[1]} dB" + ("" if q[2] == "OK" else f"・{q[2]}")) if q else "—"
        h = hear.get(s["id"])
        sc = SCORES.get(s["id"][3:5], "")
        rows.append(f"| {s['id'][:5]} | {s['title']} | {dur_s} | {s['format']} | {s['id']}.mp4 | {qs} | "
                    f"{h[0] + '／' + h[1] if h else '—'} | {sc} |")
    rows += ["", "読み上げ一致：合成音声を音声認識（faster-whisper small）にかけ、台本と比べた割合。最低の行は「反響→犯協」のような音声認識の聞き違いや、行の区切りの時刻のずれ（MC_12「一歩進めます」は単独で聞かせると全文が認識される）で、"
             "VOICEVOX の読み（カナ）が正しいことは確認しています。",
             "",
             "自己採点（社内の目安、100点）：対象とhook15・学び・図解20・映像構成15・音声20・字幕10・CTA10・技術10。音は聴いていないため、音声は最大16点で付けています。再生数や LINE 追加を保証するものではありません。"]
    open(os.path.join(OUT, "一覧.md"), "w", encoding="utf-8").write("\n".join(rows) + "\n")
    print(os.path.join(OUT, "一覧.md"))


if __name__ == "__main__":
    main()
