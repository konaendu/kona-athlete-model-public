# Kona coaching test bench

Run from the repository folder with Python 3.10 or later:

```sh
python3 coach_dashboard.py
```

Open **http://127.0.0.1:8765** on that computer. Start with the [fictional season walkthrough](season-walkthrough.md). Choose **More demos → Bike example** for the separate rider. For earlier examples choose **More demos** or use **JSON export → Review local file**. Ctrl-C stops it. Use `--port 8766` if 8765 is busy, and use the URL printed in your terminal. The server listens on loopback only, does not save imports, and performs no network requests to other services. Do not deploy it to a shared server.

- **Analyzer only:** Select the Cycling Performance Analyzer’s Download Session JSON (schema 2), or a manual `kona_cycling_test_v1` record. This shows measured or entered results with their original evidence labels; it cannot rank training approaches.
- **Training comparison:** Use the existing [cycling evidence bundle](cycling-decision.md) to include completed minutes, comparable before/after late-effort benchmarks, and the frozen design. Supply the separately saved design digest (from before the first benchmark) to let the engine flag a directional observation. An after-the-fact digest does not make a comparison prospective. Without a saved digest, the numbers can still be reviewed without a directional call.
- **What to look for:** The fictional directional case has four matched blocks and +8.5 W in favor of more subthreshold; the mixed case has four matched blocks but overlapping results; the last case has only three comparable pairs. Complete evidence is not the same as a meaningful difference, and neither is a probability of correctness. This is decision support, not a prescription. The dashboard never writes to TrainingPeaks. The [separate local command](local-intake.md) reads selected FIT and CSV exports without feeding this demo.
- **Offline walkthrough:** `python3 coach_dashboard.py --demo-html Kona-Coaching-Test-Bench.html` writes the season and research examples in a single file. Open it directly in a browser. Dashboard JSON review requires the local server.

A future percentage would need a precisely defined outcome (for example, exceeding a predeclared change on the next comparable test) and calibration against prospective, held-out outcomes. A probability for the **better approach** is a separate question requiring evidence that distinguishes the alternatives.
