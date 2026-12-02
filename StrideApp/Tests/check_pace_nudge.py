"""Execute the production Swift nudge state machine: python3 StrideApp/Tests/check_pace_nudge.py."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
code = (root / "Services/IntervalWorkoutParser.swift").read_text()
code += (root / "Services/PaceNudgeEngine.swift").read_text()
code += r'''
let target = 300.0...320.0
var engine = PaceNudgeEngine()
func tick(_ time: Double, pace: Double = 360, speed: Double = 2.78,
          segment: String = "main", kind: IntervalSegment.Kind? = .work(rep: 1, of: 1),
          enabled: Bool = true, bounds: ClosedRange<Double>? = target,
          gentle: Double = 20, strong: Double = 45) -> Int {
    engine.update(time: time, segmentID: segment, kind: kind, target: bounds,
                  pace: pace, speedMps: speed, enabled: enabled,
                  gentleAfter: gentle, strongAfter: strong)
}
for t in 0...60 { assert(tick(Double(t), pace: 310) == 0) }
engine = PaceNudgeEngine()
for t in 0..<20 { assert(tick(Double(t)) == 0) }
assert(tick(20) == 1)
for t in 21..<45 { assert(tick(Double(t)) == 1) }
assert(tick(45) == 2)
assert(tick(46, speed: 2.9) == 0)
for t in 47..<66 { assert(tick(Double(t), speed: 2.9) == 0) }
assert(tick(66, speed: 2.9) == 1)
engine.dismiss()
for t in 67...120 { assert(tick(Double(t), speed: 2.9) == 0) }
assert(tick(121, speed: 3.0) == 0)
for t in 122..<141 { assert(tick(Double(t), speed: 3.0) == 0) }
assert(tick(141, speed: 3.0) == 1)
assert(tick(142, pace: 310, speed: 3.0) == 0)
// Both too-fast and too-slow pace are eligible.
engine = PaceNudgeEngine()
for t in 0..<20 { assert(tick(Double(t), pace: 287, speed: 3.48) == 0) }
assert(tick(20, pace: 287, speed: 3.48) == 1)
for kind: IntervalSegment.Kind in [.warmup, .cooldown, .float(rep: 1, of: 2)] {
    engine = PaceNudgeEngine()
    for t in 0...100 { assert(tick(Double(t), kind: kind) == 0) }
}
// A new segment gets its own grace period and clears dismissal.
engine = PaceNudgeEngine()
for t in 0...30 { _ = tick(Double(t)) }
engine.dismiss()
for t in 31..<51 { assert(tick(Double(t), segment: "MP finish") == 0) }
assert(tick(51, segment: "MP finish") == 1)
assert(tick(52, pace: 330, speed: 3.03, segment: "MP finish") == 0)
// No target, disabled, invalid/stopped data, and packet gaps cannot nag.
for t in 53...100 { assert(tick(Double(t), bounds: nil) == 0) }
for t in 101...150 { assert(tick(Double(t), enabled: false) == 0) }
assert(tick(151, pace: .nan) == 0)
assert(tick(152, pace: 0, speed: 0) == 0)
engine = PaceNudgeEngine()
assert(tick(0) == 0)
assert(tick(100) == 0)
// Small noise does not indefinitely postpone the alert.
engine = PaceNudgeEngine()
for t in 0..<20 { assert(tick(Double(t), speed: t % 2 == 0 ? 2.78 : 2.79) == 0) }
assert(tick(20) == 1)
engine = PaceNudgeEngine()
for t in 0..<10 { assert(tick(Double(t), gentle: 10, strong: 15) == 0) }
assert(tick(10, gentle: 10, strong: 15) == 1)
for t in 11..<15 { _ = tick(Double(t), gentle: 10, strong: 15) }
assert(tick(15, gentle: 10, strong: 15) == 2)
print("PASS: pace nudge timing, escalation, adjustments, dismissal, segment changes, exclusions, noise, gaps, and settings")
'''
with tempfile.TemporaryDirectory() as directory:
    test = Path(directory) / "main.swift"
    test.write_text(code)
    subprocess.run(["swift", "-module-cache-path", str(Path(directory) / "cache"), str(test)], check=True)
