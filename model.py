"""BeamScape physics core: 28 GHz urban cells with 3-sector UPA panels, DFT-codebook beams,
3GPP-style UMi street-canyon path loss and building blockage. Pure numpy, no hidden state.
A line-for-line JavaScript port lives in beamscape.js; crosscheck.js + test_beamscape.py keep the two identical."""
import json
from dataclasses import dataclass, asdict
import numpy as np

C = 299792458.0
BACK_LOSS_DB = 30.0           # element gain penalty when the UE is behind a panel


@dataclass
class Config:
    nx: int = 8               # horizontal elements per panel
    ny: int = 8               # vertical elements per panel
    mode: str = "codebook"    # codebook | ideal | omni
    os: int = 2               # codebook oversampling per dimension
    interf: str = "avg"       # avg | worst | none
    ptx_dbm: float = 30.0     # total transmit power per sector (independent of array size)
    bw_hz: float = 100e6
    nf_db: float = 7.0
    fc_hz: float = 28e9
    gel_dbi: float = 5.0      # single-element gain, front half-space


def load_scene(path):
    return json.load(open(path))


def _seg_blocked(bx, by, bh, px, py, ph, b):
    """True where the straight BS->UE line passes through building b below its roof. Vectorised over UE points."""
    dx, dy = px - bx, py - by
    t0 = np.zeros_like(px); t1 = np.ones_like(px)
    ok = np.ones(px.shape, bool)
    for o, d, lo, hi in ((bx, dx, b["x0"], b["x1"]), (by, dy, b["y0"], b["y1"])):
        par = np.abs(d) < 1e-12
        inside = np.bool_((o >= lo) and (o <= hi))
        ok &= ~(par & ~inside)
        with np.errstate(divide="ignore", invalid="ignore"):
            ta = (lo - o) / d; tb = (hi - o) / d
        tmin = np.where(par, -np.inf, np.minimum(ta, tb)); tmax = np.where(par, np.inf, np.maximum(ta, tb))
        t0 = np.maximum(t0, tmin); t1 = np.minimum(t1, tmax)
    hit = ok & (t0 <= t1)
    z0 = bh + (ph - bh) * t0; z1 = bh + (ph - bh) * t1
    return hit & (np.minimum(z0, z1) < b["h"])


def _af2_1d(n, d):
    """|array factor|^2 of an n-element half-wavelength line for direction-cosine offset d."""
    s = np.sin(np.pi * d / 2.0)
    num = np.sin(np.pi * n * d / 2.0)
    small = np.abs(s) < 1e-9
    r = np.where(small, float(n), num / np.where(small, 1.0, s))
    return r * r


def _codebook_u0(n, os_):
    k = n * os_
    return -1.0 + (2.0 * np.arange(k) + 1.0) / k


def array_gain_db(cfg, uy, uz, front):
    """Gain (dBi) of the serving panel toward the UE with the configured beam selection."""
    n = cfg.nx * cfg.ny
    if cfg.mode == "omni":
        g = np.full(uy.shape, cfg.gel_dbi)
    elif cfg.mode == "ideal":
        g = np.full(uy.shape, cfg.gel_dbi + 10 * np.log10(n))
    elif cfg.mode == "codebook":
        best_h = np.max(np.stack([_af2_1d(cfg.nx, uy - u0) for u0 in _codebook_u0(cfg.nx, cfg.os)]), axis=0)
        best_v = np.max(np.stack([_af2_1d(cfg.ny, uz - u0) for u0 in _codebook_u0(cfg.ny, cfg.os)]), axis=0)
        g = cfg.gel_dbi + 10 * np.log10(best_h * best_v / n)
    else:
        raise ValueError(cfg.mode)
    return np.where(front, g, cfg.gel_dbi - BACK_LOSS_DB)


def path_loss_db(d3, los, cfg):
    f = cfg.fc_hz / 1e9
    d3 = np.maximum(d3, 10.0)
    pl_los = 32.4 + 21.0 * np.log10(d3) + 20.0 * np.log10(f)
    pl_nlos = np.maximum(pl_los, 35.3 * np.log10(d3) + 22.4 + 21.3 * np.log10(f))   # hUT = 1.5 m
    return np.where(los, pl_los, pl_nlos)


def evaluate(scene, cfg, X, Y):
    """SINR (dB), serving sector index, LoS flag of serving link and Shannon rate (Mbit/s) at UE points X, Y (same shape).
    Points inside a building come back as NaN."""
    X = np.asarray(X, float); Y = np.asarray(Y, float); shp = X.shape
    px, py = X.ravel(), Y.ravel(); ph = scene.get("ue_h", 1.5)
    inside = np.zeros(px.shape, bool)
    for b in scene["buildings"]:
        inside |= (px >= b["x0"]) & (px <= b["x1"]) & (py >= b["y0"]) & (py <= b["y1"]) & (b["h"] > ph)
    rs, rs_avg, rs_worst, los_l = [], [], [], []
    for s in scene["sites"]:
        blocked = np.zeros(px.shape, bool)
        for b in scene["buildings"]:
            blocked |= _seg_blocked(s["x"], s["y"], s["h"], px, py, ph, b)
        d2 = np.hypot(px - s["x"], py - s["y"]); d3 = np.hypot(d2, s["h"] - ph)
        pl = path_loss_db(d3, ~blocked, cfg)
        dx, dy, dz = px - s["x"], py - s["y"], ph - s["h"]
        for k in range(3):
            phi = np.deg2rad(s["rot"] + 120.0 * k)
            ux = (np.cos(phi) * dx + np.sin(phi) * dy) / d3
            uy = (-np.sin(phi) * dx + np.cos(phi) * dy) / d3
            uz = dz / d3
            front = ux > 0
            rs.append(cfg.ptx_dbm + array_gain_db(cfg, uy, uz, front) - pl)
            g_avg = np.where(front, cfg.gel_dbi, cfg.gel_dbi - BACK_LOSS_DB)
            g_wst = np.where(front, cfg.gel_dbi + 10 * np.log10(cfg.nx * cfg.ny) if cfg.mode != "omni" else cfg.gel_dbi, cfg.gel_dbi - BACK_LOSS_DB)
            rs_avg.append(cfg.ptx_dbm + g_avg - pl); rs_worst.append(cfg.ptx_dbm + g_wst - pl); los_l.append(~blocked)
    rs, rs_avg, rs_worst, los_l = map(np.array, (rs, rs_avg, rs_worst, los_l))
    serving = np.argmax(rs, axis=0); idx = np.arange(px.size)
    s_mw = 10 ** (rs[serving, idx] / 10)
    ifr = {"avg": rs_avg, "worst": rs_worst}.get(cfg.interf)
    if ifr is None:
        i_mw = np.zeros(px.size)
    else:
        allmw = 10 ** (ifr / 10); i_mw = allmw.sum(axis=0) - allmw[serving, idx]
    noise_dbm = -174.0 + 10 * np.log10(cfg.bw_hz) + cfg.nf_db
    noise_mw = 10 ** (noise_dbm / 10)
    sinr = 10 * np.log10(s_mw / (i_mw + noise_mw))
    rate = cfg.bw_hz * np.log2(1 + 10 ** (sinr / 10)) / 1e6
    sinr = np.where(inside, np.nan, sinr); rate = np.where(inside, np.nan, rate)
    return (sinr.reshape(shp), serving.reshape(shp), los_l[serving, idx].reshape(shp), rate.reshape(shp))


def grid(scene, n=100):
    x0, y0, x1, y1 = scene["area"]
    xs = x0 + (np.arange(n) + 0.5) * (x1 - x0) / n
    ys = y0 + (np.arange(n) + 0.5) * (y1 - y0) / n
    return np.meshgrid(xs, ys)


def coverage(scene, cfg, thr_db=10.0, n=80):
    X, Y = grid(scene, n)
    s = evaluate(scene, cfg, X, Y)[0]
    ok = ~np.isnan(s)
    return float((s[ok] >= thr_db).mean()), float(np.percentile(s[ok], 5)), float(np.median(s[ok]))
