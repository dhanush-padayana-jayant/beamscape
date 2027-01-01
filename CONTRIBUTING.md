# Contributing

1. `pip install -r requirements.txt`, then `pytest -q` (11 tests; the JS parity test needs Node).
2. Pick a task from `ROADMAP.md` and open an issue first so we do not overlap.
3. Physics changes go in both `model.py` and `beamscape.js`; the parity test must stay green.
4. Report results as they are, including bad ones. Do not present simulated numbers as measured or validated.
5. The repo is flat (files at the top level). A package restructure is on the roadmap and is a good first change once push access is set up.
