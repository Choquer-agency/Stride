# iPhone release source

Use `origin/main` as the canonical source for phone builds. The December 11 integration includes all changes from GitHub main plus the previously local gym scrolling, heart-rate chart, and white/red run appearance fixes. It retains the connection-gated treadmill start and newer recording, sync, pace-cue and review-chart work.

Before a phone build:

1. Fetch origin, switch to main, and fast-forward to origin/main.
2. Check `git status`; commit intended app changes before building. Never install from an older test or feature branch without explicitly reviewing its difference from main.
3. Run the focused checks in `StrideApp/Tests`, including `check_treadmill_start_gate.py`, `check_gym_recovery.py`, and `check_run_screen_appearance.py`.
4. Build `StrideApp/StrideApp.xcodeproj`, scheme `StrideApp`, for the intended iPhone. Confirm the build succeeds before installing. Record `git rev-parse HEAD` with each installation.
5. Verify new Swift files appear in the application target. The checked-in Xcode project includes the Live Activity extension; do not replace it from the older project.yml without preserving that target.

Generated design previews are archived under output. Local Xcode window state and user scheme settings are not release inputs.
