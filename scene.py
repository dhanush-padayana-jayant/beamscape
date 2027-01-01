"""Deterministic city-scene generator: a street grid of building blocks plus three-sector sites."""
import json, sys
import numpy as np


def make_scene(seed=7, n_sites=3, area=400.0, pitch=80.0, block=60.0, fill=0.75, site_h=25.0):
    rng = np.random.RandomState(seed)
    sites = []
    while len(sites) < n_sites:
        x, y = rng.uniform(0.15 * area, 0.85 * area, 2)
        if all(np.hypot(x - s["x"], y - s["y"]) > 0.3 * area for s in sites):
            sites.append({"x": round(float(x), 1), "y": round(float(y), 1), "h": site_h, "rot": int(rng.randint(0, 120))})
    buildings = []
    for i in range(int(area // pitch)):
        for j in range(int(area // pitch)):
            if rng.rand() > fill:
                continue
            x0 = i * pitch + (pitch - block) / 2; y0 = j * pitch + (pitch - block) / 2
            b = {"x0": round(x0, 1), "y0": round(y0, 1), "x1": round(x0 + block, 1), "y1": round(y0 + block, 1), "h": round(float(rng.uniform(10, 40)), 1)}
            if any(b["x0"] - 5 <= s["x"] <= b["x1"] + 5 and b["y0"] - 5 <= s["y"] <= b["y1"] + 5 for s in sites):
                continue   # keep masts on the street
            buildings.append(b)
    return {"area": [0, 0, area, area], "ue_h": 1.5, "sites": sites, "buildings": buildings}


if __name__ == "__main__":
    sc = make_scene()
    json.dump(sc, open("scene_default.json", "w"), indent=1)
    open("scene_default.js", "w").write("window.DEFAULT_SCENE = " + json.dumps(sc) + ";\n")
    print(len(sc["buildings"]), "buildings", sc["sites"])
