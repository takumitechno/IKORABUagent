#!/usr/bin/env bash
# Contact sheet of one built video: the first frame, then two moments per scene.  bash sheet.sh 03
set -euo pipefail
cd "$(dirname "$0")"
id=$1
f=$(ls specs/MC_${id}_*.json)
ts=$(python3 -c "
import json,glob
d=json.load(open(glob.glob('timing/MC_${id}_*.json')[0]))
out=[0.4]
for s in d['scenes'][1:]: out += [round(s['start']+0.9,2), round(min(s['end']-0.2,(s['start']+s['end'])/2+0.8),2)]
print(' '.join(map(str,out[:12])))")
bash build.sh preview "$f" $ts 2>&1 | tail -1
