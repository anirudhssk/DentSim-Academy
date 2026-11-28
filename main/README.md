# DentSim Academy

A browser-based dental procedure teaching app for students and mentors. No build step or backend is required — accounts, requests and attempts are stored in the browser (`localStorage` / `sessionStorage`).

## Run it

From this folder:

```powershell
python -m http.server 8765
```

Then open `http://localhost:8765/index.html`.

Demo accounts (seeded on first load):

| Role | Email | Password |
| --- | --- | --- |
| Student | `student@dentlab.demo` | `demo1234` |
| Mentor | `mentor@dentlab.demo` | `demo1234` |

The seeded student ID is `STU-1001`.

## What is included

- **Home** — the hazards of low-effort procedure learning.
- **Procedures** — theory for all four procedures.
- **Simulation lab** — an orbitable/zoomable 3D mouth with a pointer-guided instrument and a drag-and-click tool carrier.
  1. Anaesthesia infiltration
  2. Simple extraction
  3. Implant osteotomy and placement
  4. Root canal treatment — locked until the best score in **each** of the first three procedures is above 90
- **Results** — performance-over-time line chart, skill radar, signal breakdown, attempt history and plain-language coaching notes. Mentors see this page only, for students who accepted their request.
- **Notifications** — top-right bell. Students accept or decline mentor requests; mentors see acceptances.
- **Mentor "Add student"** — sends a request by student ID; nothing is visible to the mentor until the student accepts.

## ML model

`js/ml.js` implements a **Random Forest classifier** from scratch:

- 11 input signals captured by each simulation: instrument selection accuracy, simulated depth deviation, over-drill events, pressure violations, missed anaesthesia checks, bleeding-control delay, hesitations, tool changes, warning acknowledgement rate, procedure time and high-risk attempts.
- 1,500 synthetic training cases with ten 10-point performance bands as class labels.
- 70 CART trees, Gini impurity, bootstrap sampling, 4 random features per split.
- The band probabilities are combined into an expected score, then calibrated on a held-out set and returned as the continuous **performance** value used to unlock procedure 4 and to draw results graphs.

The training data and the scoring rule are a teaching prototype: replace `generateTrainingData()` with real labelled simulator logs before any clinical or summative use.

## Files

- `index.html` — app shell
- `css/styles.css` — styling and responsive layout
- `js/content.js` — hazards, theory and metric descriptions
- `js/store.js` — accounts, mentorship links, requests, attempts
- `js/ml.js` — Random Forest classifier and score calibration
- `js/charts.js` — dependency-free SVG charts
- `js/simulation.js` — Three.js oral scene, tools, procedures, metric capture
- `js/app.js` — authentication, navigation and results views
- `vendor/three.min.js` — local copy of Three.js r160 (no CDN needed)

## Notes

- This is an educational prototype, not a clinical training device or a production authentication system.
- Because data is stored locally, clearing browser storage resets accounts and attempts.
- Each browser tab has its own signed-in role, so you can keep a student and a mentor open side by side to test requests.
