"""Array-size study and placement study; writes one merged figure plus CSV/JSON."""
import json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from model import Config, evaluate, coverage, grid, load_scene
from scene import make_scene
import optimize

SIZES = (1, 2, 4, 8, 16)


def main():
    default = load_scene("scene_default.json")
    scenes = {f"seed {s}": make_scene(s) for s in range(11, 16)}       # 5 unseen random cities
    rows = []
    for name, sc in {"default": default, **scenes}.items():
        for mode, os_ in (("omni", 1), ("codebook", 1), ("codebook", 2), ("ideal", 1)):
            for n in SIZES:
                if mode == "omni" and n != 1:
                    continue
                cov, p5, med = coverage(sc, Config(nx=n, ny=n, mode=mode, os=os_), 10.0, 80)
                rows.append(dict(scene=name, beams=mode if mode != "codebook" else f"codebook os={os_}", array=f"{n}x{n}", n=n, coverage_pct=100 * cov, sinr_p5_db=p5, sinr_median_db=med))
    df = pd.DataFrame(rows); df.to_csv("array_study.csv", index=False, float_format="%.3f")

    plc = []
    for name, sc in {"default": default, **scenes}.items():
        for k in (2, 3, 4):
            chosen, hist = optimize.greedy(sc, k); rnd, sd = optimize.random_baseline(sc, k)
            plc.append(dict(scene=name, k_sites=k, greedy_cov_pct=100 * hist[-1], random_mean_cov_pct=100 * rnd, random_std_pct=100 * sd))
    pl = pd.DataFrame(plc); pl.to_csv("placement_study.csv", index=False, float_format="%.3f")

    fig, ax = plt.subplots(1, 3, figsize=(17, 4.8))
    for (mode, ls), lab in zip((("omni", ":"), ("codebook os=1", "--"), ("codebook os=2", "-"), ("ideal", "-.")), ("single element", "DFT codebook, 1x", "DFT codebook, 2x", "ideal steering")):
        g = df[(df.beams == mode) & (df.scene != "default")]
        if mode == "omni":
            ax[0].axhline(g.coverage_pct.mean(), color="gray", ls=":", label=lab); continue
        m = g.groupby("n").coverage_pct.agg(["mean", "min", "max"]).reindex(SIZES)
        ax[0].plot([f"{n}x{n}" for n in SIZES], m["mean"], ls, marker="o", label=lab); 
        if mode == "codebook os=2":
            ax[0].fill_between(range(len(SIZES)), m["min"], m["max"], alpha=.15)
    ax[0].set(xlabel="array per sector panel", ylabel="area with SINR >= 10 dB (%)", title="Coverage vs array size (5 random cities, mean and range)"); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)

    X, Y = grid(default, 200); S = evaluate(default, Config(), X, Y)[0]
    im = ax[1].imshow(S, origin="lower", extent=default["area"][:1] + default["area"][2:3] + default["area"][1:2] + default["area"][3:4], cmap="viridis", vmin=-10, vmax=35)
    for b in default["buildings"]:
        ax[1].add_patch(plt.Rectangle((b["x0"], b["y0"]), b["x1"] - b["x0"], b["y1"] - b["y0"], color="k", alpha=.55))
    ax[1].scatter([s["x"] for s in default["sites"]], [s["y"] for s in default["sites"]], c="red", marker="^", s=80, zorder=5)
    plt.colorbar(im, ax=ax[1], label="SINR (dB)"); ax[1].set(title="Default scene, 8x8 panels, DFT codebook", xlabel="x (m)", ylabel="y (m)")

    g = pl.groupby("k_sites")[["greedy_cov_pct", "random_mean_cov_pct"]].mean()
    w = .35; xs = np.arange(len(g))
    ax[2].bar(xs - w / 2, g.random_mean_cov_pct, w, label="random sites (mean of 20 draws)", color="#8b949e"); ax[2].bar(xs + w / 2, g.greedy_cov_pct, w, label="greedy placement", color="#3fb950")
    ax[2].set_xticks(xs); ax[2].set_xticklabels([f"{k} sites" for k in g.index]); ax[2].set(ylabel="coverage (%)", title="Site placement, averaged over 6 cities"); ax[2].legend(fontsize=8); ax[2].grid(alpha=.3, axis="y")
    plt.tight_layout(); plt.savefig("beamscape_study.png", dpi=130)

    a = df[df.scene != "default"]; cb = a[(a.beams == "codebook os=2")].groupby("n").coverage_pct.mean(); idl = a[a.beams == "ideal"].groupby("n").coverage_pct.mean(); om = a[a.beams == "omni"].coverage_pct.mean()
    summary = dict(coverage_single_element_pct=om, coverage_codebook_os2_pct={f"{n}x{n}": float(cb[n]) for n in SIZES}, coverage_ideal_pct={f"{n}x{n}": float(idl[n]) for n in SIZES},
                   placement_mean=g.round(2).to_dict(), placement_greedy_wins=int((pl.greedy_cov_pct >= pl.random_mean_cov_pct).sum()), placement_cases=int(len(pl)))
    json.dump(summary, open("summary.json", "w"), indent=1); print(json.dumps(summary, indent=1)); print(pl.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
