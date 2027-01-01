# Roadmap

Two workstreams so both of us can move without blocking each other. The contract between them is `beamscape.js` (`evaluatePoint(scene, cfg, x, y)`) and the scene JSON format in `scene.py`.

## A. 3D viewer and interface (Yogith)
- [ ] First task: render the existing scene in 3D (extruded buildings from `scene.buildings`, masts at `scene.sites`, heatmap as a ground texture) with orbit camera. Three.js is the suggested starting point; an engine export (Unity/Unreal/OpenGL) is fine if it can load `scene_default.json` and call the same physics.
- [ ] Draw the serving beam as a 3D lobe from the selected sector, and show the blocked/LoS ray.
- [ ] Game-style scenario mode: move a user along a street and plot SINR over time; handover markers.
- [ ] AR overlay idea: point a phone at a street and show predicted SINR (builds on the AR work in ARSculp).
- [ ] Import a real city block from OpenStreetMap building footprints into the scene JSON format.
- [ ] Automated UI test (Playwright) that loads `index.html` and checks the readout.

## B. Physics, optimisation and ML (Dhanush)
- [ ] Validate path loss and blockage against a ray tracer (for example Sionna RT) on a small scene and report the error.
- [ ] Train a fast SINR-map emulator against the ray tracer (the exact model here is already fast, so the emulator only pays off against a slower reference).
- [ ] Add fading, mobility and a proper scheduler; compare against the Shannon bound.
- [ ] Better optimisation: site rotation and tilt, panel size per site, held-out evaluation of placements.
- [ ] Package restructure (`beamscape/`), CI, and a hosted demo page.

## Shared
- [ ] Decide whether to move to a package layout (the repo is flat because it was first published through the web uploader).
- [ ] Keep Python and JS physics identical: any change to `model.py` must be mirrored in `beamscape.js` and pass `test_js_port_matches_python`.
