"""Greedy base-station placement: add one three-sector site at a time where it raises coverage (SINR >= thr) the most."""
import numpy as np
from model import Config, evaluate, grid


def _score(scene, cfg, X, Y, thr):
    s = evaluate(scene, cfg, X, Y)[0]; ok = ~np.isnan(s)
    return float((s[ok] >= thr).mean()), float(np.median(s[ok]))


def candidates(scene, step=40.0, h=25.0, rots=(0, 40, 80)):
    x0, y0, x1, y1 = scene["area"]; out = []
    for x in np.arange(x0 + step / 2, x1, step):
        for y in np.arange(y0 + step / 2, y1, step):
            if any(b["x0"] - 2 <= x <= b["x1"] + 2 and b["y0"] - 2 <= y <= b["y1"] + 2 for b in scene["buildings"]):
                continue
            out += [{"x": float(x), "y": float(y), "h": h, "rot": r} for r in rots]
    return out


def greedy(scene, k, cfg=None, thr=10.0, n=40):
    cfg = cfg or Config(); X, Y = grid(scene, n); cand = candidates(scene); chosen = []; hist = []
    for _ in range(k):
        best = max(cand, key=lambda c: _score({**scene, "sites": chosen + [c]}, cfg, X, Y, thr))
        chosen.append(best); hist.append(_score({**scene, "sites": chosen}, cfg, X, Y, thr)[0])
    return chosen, hist


def random_baseline(scene, k, cfg=None, thr=10.0, n=40, trials=20, seed=0):
    cfg = cfg or Config(); X, Y = grid(scene, n); cand = candidates(scene); rng = np.random.RandomState(seed); vals = []
    for _ in range(trials):
        pick = [cand[i] for i in rng.choice(len(cand), k, replace=False)]
        vals.append(_score({**scene, "sites": pick}, cfg, X, Y, thr)[0])
    return float(np.mean(vals)), float(np.std(vals))
