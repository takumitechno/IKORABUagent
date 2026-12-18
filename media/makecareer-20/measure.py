"""Synthesise every line (cached) and print each video's real length: python3 measure.py [speed]"""
import glob, json, os, sys
os.environ["MC_PROJECT"] = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "factory", "src"))
import factory as f
for p in sorted(glob.glob(os.path.join(os.environ["MC_PROJECT"], "specs", "MC_*.json"))):
    spec = f.load_spec(p)
    if len(sys.argv) > 1:
        spec["voice"]["speed"] = float(sys.argv[1])
    tm = f.build_timing(spec, f.synth_lines(spec))
    print(spec["id"], tm.total, flush=True)
