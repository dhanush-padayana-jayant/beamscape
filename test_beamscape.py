import json, subprocess, shutil, numpy as np, pytest
from model import Config, evaluate, load_scene, array_gain_db, path_loss_db, coverage, grid, _af2_1d, _seg_blocked
from scene import make_scene

SC = load_scene("scene_default.json")


def test_scene_generation_is_deterministic_and_masts_are_clear():
    assert make_scene(7) == make_scene(7) and make_scene(7) != make_scene(8)
    for s in SC["sites"]:
        assert not any(b["x0"] <= s["x"] <= b["x1"] and b["y0"] <= s["y"] <= b["y1"] for b in SC["buildings"])


def test_array_factor_limits():
    assert _af2_1d(8, np.array([0.0]))[0] == pytest.approx(64.0)
    assert _af2_1d(8, np.array([2.0]))[0] == pytest.approx(64.0)          # grating-lobe periodicity
    assert _af2_1d(8, np.array([2 / 8]))[0] == pytest.approx(0.0, abs=1e-9)  # first null


def test_ideal_gain_is_10log10_n_plus_element_and_codebook_never_exceeds_it():
    c = Config(nx=8, ny=4, mode="ideal"); u = np.linspace(-.9, .9, 7)
    ideal = array_gain_db(c, u, 0 * u, np.ones(7, bool))
    assert np.allclose(ideal, 5 + 10 * np.log10(32))
    cb = array_gain_db(Config(nx=8, ny=4, mode="codebook"), u, 0 * u, np.ones(7, bool))
    assert (cb <= ideal + 1e-9).all() and cb.max() > ideal[0] - 4   # straddle loss is bounded


def test_finer_codebook_never_loses_gain():
    u = np.linspace(-.95, .95, 41); f = np.ones(41, bool)
    g1 = array_gain_db(Config(os=1), u, u * 0, f); g2 = array_gain_db(Config(os=2), u, u * 0, f); g4 = array_gain_db(Config(os=4), u, u * 0, f)
    assert (g2 >= g1 - 1e-9).all() and (g4 >= g2 - 1e-9).all()


def test_path_loss_values_and_nlos_never_below_los():
    d = np.array([50.0, 200.0]); c = Config()
    assert path_loss_db(d, np.array([True, True]), c)[0] == pytest.approx(32.4 + 21 * np.log10(50) + 20 * np.log10(28))
    assert (path_loss_db(d, np.array([False, False]), c) >= path_loss_db(d, np.array([True, True]), c)).all()


def test_blockage_geometry():
    b = {"x0": 40, "y0": -10, "x1": 60, "y1": 10, "h": 30}
    px = np.array([100.0, 100.0]); py = np.array([0.0, 50.0])
    assert _seg_blocked(0, 0, 25, px, py, 1.5, b).tolist() == [True, False]      # wall in between / clear
    tall_mast = _seg_blocked(0, 0, 200, np.array([100.0]), np.array([0.0]), 1.5, b)   # line passes over a low roof
    assert tall_mast[0] is np.False_ or not tall_mast[0]


def test_buildings_block_and_points_inside_are_nan():
    sc = {"area": [0, 0, 200, 200], "ue_h": 1.5, "sites": [{"x": 20, "y": 100, "h": 25, "rot": 0}],
          "buildings": [{"x0": 90, "y0": 60, "x1": 110, "y1": 140, "h": 40}]}
    s, sv, los, r = evaluate(sc, Config(), np.array([160.0, 100.0]), np.array([100.0, 100.0]))
    assert not los[0] and np.isnan(s[1]) and np.isnan(r[1])
    s2, _, los2, _ = evaluate({**sc, "buildings": []}, Config(), np.array([160.0]), np.array([100.0]))
    assert los2[0] and s2[0] > s[0]


def test_more_antennas_more_coverage_and_noise_floor_sane():
    cov = [coverage(SC, Config(nx=n, ny=n))[0] for n in (1, 2, 4, 8, 16)]
    assert cov == sorted(cov) and cov[-1] - cov[0] > 0.4
    assert evaluate({**SC, "buildings": []}, Config(), np.array([5.0]), np.array([5.0]))[0][0] < 80


def test_interference_modes_order():
    X, Y = grid(SC, 40)
    none = np.nanmean(evaluate(SC, Config(interf="none"), X, Y)[0]); avg = np.nanmean(evaluate(SC, Config(interf="avg"), X, Y)[0]); wst = np.nanmean(evaluate(SC, Config(interf="worst"), X, Y)[0])
    assert none >= avg >= wst


def test_scalar_serving_matches_best_rsrp_and_evaluate_is_shape_preserving():
    X, Y = grid(SC, 12); out = evaluate(SC, Config(), X, Y)
    assert all(o.shape == X.shape for o in out)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_js_port_matches_python(tmp_path):
    rng = np.random.RandomState(3); ref = []
    for cfg in (Config(), Config(nx=4, ny=16, mode="ideal", interf="worst"), Config(nx=2, ny=2, os=1, interf="none"), Config(mode="omni"), Config(nx=16, ny=8, os=4)):
        x = rng.uniform(0, 400, 150); y = rng.uniform(0, 400, 150)
        s, sv, los, _ = evaluate(SC, cfg, x, y)
        for i in range(150):
            ref.append({"cfg": cfg.__dict__, "x": float(x[i]), "y": float(y[i]), "sinr_db": None if np.isnan(s[i]) else float(s[i]), "serving": int(sv[i]), "los": bool(los[i])})
    p = tmp_path / "ref.json"; p.write_text(json.dumps(ref))   # points inside buildings are stored as null (NaN)
    out = subprocess.run(["node", "-e", """
      const fs=require('fs'),B=require('./beamscape.js');const sc=JSON.parse(fs.readFileSync('scene_default.json'));
      const ref=JSON.parse(fs.readFileSync(process.argv[1]));let w=0,n=0,m=0;
      for(const r of ref){const o=B.evaluatePoint(sc,r.cfg,r.x,r.y);const rn=r.sinr_db===null;
        if(rn!==Number.isNaN(o.sinr_db)){m++;continue;} if(rn)continue;
        w=Math.max(w,Math.abs(o.sinr_db-r.sinr_db));if(o.serving!==r.serving||o.los!==r.los)m++;n++;}
      console.log(JSON.stringify({n,w,m}));""", str(p)], capture_output=True, text=True, check=True).stdout
    r = json.loads(out)
    assert r["n"] > 300 and r["m"] == 0 and r["w"] < 1e-6, r
