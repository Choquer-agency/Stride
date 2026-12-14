# Native workout screen review — December 14, 2026

**Updated after feedback:** `pace-first/review-standalone.html` shows eight revised pace-first screens. The full gallery below is the earlier baseline.

Open `gallery-standalone.html` for the portable, self-contained review. Search by date, workout, exercise or target; select a screen category; page through all 172 states or use Show all matches. Click a screenshot to enlarge it. Long screens have a scrolled-view toggle. `screenshots/` holds 247 original 1206 × 2622 PNG captures. `manifest.json` maps every state to its scheduled workouts. `coverage-audit.json` records guidance gaps found during capture.

Scope: 38 sessions from December 14 through January 12 (30 days inclusive), plus five more sessions through the January 17 race: 43 sessions total. Identical continuous-run layouts and identical gym exercise/load/side/duration screens are shared across dates; structured run repetitions are all retained. Gym round/set-number-only changes share their exercise screen. The schedule includes the real prescriptions even when the parser did not generate their expected phases.

These are real SwiftUI screens from main's production UI at `b32af60`, rendered on the iPhone 17 Pro simulator using simulator-only fixture controls. The active plan was read from Bryce's server account (plan metadata saved alongside). Live pace/HR/progress and summary metrics are simulated; no workouts were started, saved, or marked complete. The race additionally has an outdoor screen. White lobby appearance was used, which exposes a real contrast issue in gym load text. Conditional target changes that the current parser does not implement are explicitly listed rather than manufactured as screenshots.

No phone installation was performed. This is a review of the current UI, not confirmation that all planned transitions work. See the seven findings in the coverage audit before releasing.

## Reproduce

1. Build the Debug simulator application from `StrideApp/StrideApp.xcodeproj`, scheme `StrideApp`, and install it on a simulator.
2. Copy `active-plan.txt` into the simulator application's Documents directory as `screenshot-plan.txt`.
3. Launch with `--workout-screenshot-review --runview-demo`. The simulator-only harness uses production PlanParser, interval/stride/progression parsers, gym stages, and run target resolution. It writes `screenshot-manifest.json` in Documents. It reads `screenshot-request.txt` to choose each view; no deep-link confirmation prompts are needed.
4. Run `python3 scripts/capture_workout_review.py --device <simulator-UUID>`. The default output is this directory. Captures are taken using `simctl io screenshot`, including scrolled views for long pages.
5. Run `python3 scripts/build_workout_review_gallery.py` to rebuild both HTML editions and `all-screenshots.zip`. The ZIP is a generated download, excluded from Git to avoid storing another copy of every screenshot. The original PNGs, manifest, portable HTML, and generator scripts are versioned.

The simulator-only fixture code is excluded from physical-device and Release builds. Both simulator and physical-device compilation passed, along with the focused run appearance, gym timeline, and structured workout regression checks. The physical-device compilation did not install an app.
