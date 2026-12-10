"""How far two HeteroES runs' published weights are apart: python3 q35_drift.py RUN_A SHA_A RUN_B SHA_B [...]

Each published file is the raw FP16 weights in schema order and is named by its SHA-256. For each pair: the file SHAs
are recomputed (must equal the names), then the share of FP16 elements that differ and the L2 distance."""
import hashlib, json, sys
import numpy as np
out = []
args = sys.argv[1:]
for i in range(0, len(args), 4):
    ra, sa, rb, sb = args[i:i + 4]
    fa = f"hruns/{ra}/coordinator/published/{sa}.bin"
    fb = f"hruns/{rb}/coordinator/published/{sb}.bin"
    a = np.memmap(fa, dtype=np.float16, mode="r"); b = np.memmap(fb, dtype=np.float16, mode="r")
    assert a.shape == b.shape
    ha, hb, diff, sq, n = hashlib.sha256(), hashlib.sha256(), 0, 0.0, a.shape[0]
    step = 1 << 26
    for s in range(0, n, step):
        x, y = np.asarray(a[s:s + step]), np.asarray(b[s:s + step])
        ha.update(x.view(np.int16)); hb.update(y.view(np.int16))
        ne = x.view(np.int16) != y.view(np.int16)
        diff += int(ne.sum())
        d = x.astype(np.float64) - y.astype(np.float64)
        sq += float(np.dot(d, d))
    row = {"a": f"{ra}:{sa[:12]}", "b": f"{rb}:{sb[:12]}", "shaAOk": ha.hexdigest() == sa, "shaBOk": hb.hexdigest() == sb,
           "elements": n, "fractionDiffering": round(diff / n, 4), "l2": round(sq ** 0.5, 4)}
    print(json.dumps(row), flush=True); out.append(row)
json.dump(out, open("q35-drift.json", "w"), indent=1)
