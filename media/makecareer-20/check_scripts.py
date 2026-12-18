"""Compare each spec's narration with the approved script in brief_20261218.txt (spoken text, 'say' readings)."""
import glob, json, re, sys, unicodedata
brief = open("brief_20261218.txt", encoding="utf-8").read()
blocks = re.split(r"\n■ (\d\d)｜", brief)
scripts = {blocks[i]: blocks[i + 1].split("読み上げ原稿：")[1].strip().split("\n\n")[0] for i in range(1, len(blocks), 2)}
norm = lambda t: re.sub(r"[\s|]", "", unicodedata.normalize("NFKC", t))
bad = 0
for p in sorted(glob.glob("specs/MC_*.json")):
    s = json.load(open(p))
    n = s["id"][3:5]
    said = "".join((ln.get("say", ln["text"]) if isinstance(ln, dict) else ln) for sc in s["scenes"] for ln in sc["lines"])
    ok = norm(said) == norm(scripts[n])
    bad += not ok
    print(n, "OK" if ok else "DIFF", "" if ok else f"\n  spec : {norm(said)}\n  brief: {norm(scripts[n])}")
sys.exit(1 if bad else 0)
