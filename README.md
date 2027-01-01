# BeamScape: interactive mmWave beamforming and coverage simulator

Explore how antenna-array size, beam selection, interference and base-station placement change 28 GHz coverage in a simulated city. Open `index.html` in a browser (no build step, no server), click to place a user, drag the red sites around, and change the array live.

![viewer](viewer_default.png)

> **Honest scope.** This is a *simplified* simulator for learning and prototyping. Path loss follows the 3GPP UMi street-canyon formulas as I wrote them (please check them against TR 38.901 before relying on them), blockage is a straight-line test against box-shaped buildings, and there is no fading, no reflections and no user traffic. It has **not** been validated against measurements or a ray tracer, and it is not the model from my thesis work. Treat absolute numbers as illustrative; the trends are the point.

## What is in the box

| Piece | Files | Notes |
|---|---|---|
| Physics core (Python) | `model.py`, `scene.py` | 3-sector sites, UPA panels, DFT-codebook / ideal / single-element beams, LoS/NLoS path loss, building blockage, SINR and Shannon rate |
| Same physics (JavaScript) | `beamscape.js` | Line-for-line port used by the viewer |
| Parity check | `crosscheck.js`, `test_beamscape.py` | Python and JS agree to 1e-6 dB on 400+ random points across 5 configurations |
| Viewer | `index.html`, `scene_default.js` | Top-down canvas, live sliders, user readout (serving sector, LoS, SINR, rate) |
| Placement optimizer | `optimize.py` | Greedy site placement by coverage |
| Studies | `evaluate.py` | Writes `beamscape_study.png`, `array_study.csv`, `placement_study.csv`, `summary.json` |

## Results (simulated, 400 m x 400 m, 5 random cities, coverage = share of outdoor area with SINR >= 10 dB)

![study](beamscape_study.png)

Single element (no array gain): **25%**.

| Array per sector | DFT codebook, 2x oversampling (%) | Ideal steering (%) |
|---|---|---|
| 2x2 | 29 | 29 |
| 4x4 | 66 | 68 |
| 8x8 | 88 | 89 |
| 16x16 | 97 | 98 |

Greedy placement versus random placement (mean coverage over 6 cities): 2 sites 74% vs 57%, 3 sites 86% vs 67%, 4 sites 91% vs 74%. Greedy won in 18 of 18 city/site-count cases.

Caveats on these numbers:
- The greedy optimizer maximizes the same coverage metric, on the same 40 x 40 grid, that is then reported, so it is an in-sample comparison.
- Small arrays (1x1, 2x2) barely help because the link budget, not beam alignment, is the limit; the big jump is between 2x2 and 8x8.
- A codebook with no oversampling loses several points of coverage to beam scalloping; 2x oversampling is within about 1 point of ideal steering.
- "Average" interference assumes interfering beams point elsewhere and contribute only element gain; "worst case" assumes every interferer beamforms at the user. Reality is in between.

## Quick start

```bash
pip install -r requirements.txt
pytest -q                 # 11 tests, includes the JS parity test (needs Node)
python evaluate.py        # ~35 s, regenerates the study figure and tables
python scene.py           # regenerates scene_default.json / scene_default.js
# open index.html in a browser
```

The viewer was checked by loading it in headless Chromium and taking screenshots; there is no automated UI test yet.

## Who does what

- **Dhanush Padayana Jayant:** physics model, beam codebooks, optimizer, and the learning-based emulator work in `ROADMAP.md`.
- **Yogith G:** the 3D scene and game-style interface (WebGL/Three.js, or an engine export), plus the AR and city-import ideas in `ROADMAP.md`.

Details and first tasks are in `ROADMAP.md` and `CONTRIBUTING.md`.

MIT licence.
