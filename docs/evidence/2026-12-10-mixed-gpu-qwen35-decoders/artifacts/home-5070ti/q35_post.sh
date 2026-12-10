#!/bin/bash
# After a q35 run: copy the 3060 worker's --out dir(s) home, then analyze. usage: q35_post.sh NAME
cd ~/heteroes-experiments/vllm-reward-noise-20261209
name=$1; RUN=hruns/$name
for suffix in "" "-restart"; do
    timeout 120 bash -c "ssh -o BatchMode=yes thao_nguyen@100.92.20.58 'cd ~/vllm-probe-20261209/hruns && test -d $name$suffix && tar -cf - --exclude=cache --exclude=.delivery-cache $name$suffix'" | tar -xf - -C "$RUN" 2>/dev/null && mv "$RUN/$name$suffix" "$RUN/w3060$suffix" 2>/dev/null
done
ev="$RUN/w5070/events.jsonl"; for d in "$RUN/w3060" "$RUN/w3060-restart"; do [ -f "$d/events.jsonl" ] && ev="$ev $d/events.jsonl"; done
python3 q35_analyze.py "$RUN" $ev > "q35-analysis-$name.json"
python3 - "$name" <<'PY'
import json, sys
d = json.load(open(f"q35-analysis-{sys.argv[1]}.json"))
for g in d["generations"]:
    print({k: v for k, v in g.items() if k not in ("workers", "changedWeights", "appliedL2")}, g["workers"])
print("replays", d["replays"]); print("all verified and on chain:", d["allReplaysVerifiedAndOnChain"])
print(d["workers"]); print("membership", d["membership"], "quarantine", d["quarantine"])
PY
