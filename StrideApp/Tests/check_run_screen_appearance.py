"""Compile shared run graphs and exercise phase colors independently of lobby themes."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
def declaration(file, signature):
    source = (root / file).read_text()
    start = source.index(signature)
    opening = source.index('{', start)
    depth, end = 1, opening + 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return source[start:end].replace('private var', 'var').replace('private func', 'func')

code = '''import SwiftUI
import Charts
extension Font {
    static func inter(size: CGFloat, weight: Weight = .regular) -> Font { .system(size: size, weight: weight) }
    static func runEyebrow(_ size: CGFloat) -> Font { .system(size: size) }
    static func barlowCondensed(size: CGFloat, weight: Weight = .regular) -> Font { .system(size: size, weight: weight) }
}
extension Color { static let stridePrimary = Color.red }
enum RunLobbyAppearance: String { case black, white, red; static let storageKey = "runLobbyAppearance" }
struct StridePageStyle {
    let appearance: RunLobbyAppearance
    var ink: Color { appearance == .white ? .black : .white }
    var muted: Color { ink.opacity(0.6) }
}
extension View {
    func stridePageCard(_ style: StridePageStyle, radius: CGFloat) -> some View { self }
}
struct CodableHRSample: Decodable { let t: Double; let bpm: Int }
struct RunSpeedSample { let t: Double; let kmh: Double }
'''
code += (root/'Views/Run/Components/PaceBandGraphView.swift').read_text()
code += (root/'Views/Run/Components/HeartRateGraphView.swift').read_text().split('struct RunReviewCharts:')[0]
code += (root/'Services/IntervalWorkoutParser.swift').read_text()
code += '''
enum Kind { case warmup, work, float, cooldown }
struct Segment { let kind: Kind }
struct Model {
    var intervalComplete = false
    var currentIntervalSegment: Segment? = nil
    var isPaused = false
    var isIntervalWorkout = false
    var isStrideWorkout = false
    var currentStepTarget = WorkoutStepTarget(text: "6:00-6:30/km")
    var currentStepRemaining: String? = "1.50 km left in step"
    var nextStepPreview: String? = "Next: REP 1 OF 1 - 10 km - RPE 8"
}
struct Harness {
    var viewModel = Model()
    var currentHeartRateTarget: ClosedRange<Int>? { 120...140 }
    var speedGuidanceDirection: String? { nil }
    var speedGuidanceCountdown: String { "10M" }
'''
for signature in ['private var isWorkPhase:', 'private var intervalFg:', 'private var backdropColor:',
                  'private var indoorTargetRow:', 'private func targetPrescription(']:
    code += declaration('Views/Run/RunView.swift', signature) + '\n'
code += '''}
var h = Harness()
_ = h.indoorTargetRow
_ = h.targetPrescription(WorkoutStepTarget(text: "5:00/km"), color: .white)
_ = h.targetPrescription(WorkoutStepTarget(text: "RPE 7-8"), color: .black)
for _ in [RunLobbyAppearance.black, .white, .red] {
    h.viewModel = Model()
    assert(h.backdropColor == .white && h.intervalFg == .black)
    h.viewModel.isIntervalWorkout = true
    for kind in [Kind.warmup, .float, .cooldown] {
        h.viewModel.currentIntervalSegment = Segment(kind: kind)
        assert(h.backdropColor == .white && h.intervalFg == .black)
    }
    h.viewModel.currentIntervalSegment = Segment(kind: .work)
    assert(h.backdropColor == .stridePrimary && h.intervalFg == .white)
    h.viewModel.intervalComplete = true
    assert(h.backdropColor == .white && h.intervalFg == .black)
    h.viewModel.isPaused = true
    assert(h.backdropColor == .stridePrimary)
}
// Exercise both graph palettes using the same component and default geometry.
let white = PaceBandGraphView(paces: [370, 375], targetMinSec: 360, targetMaxSec: 390)
let red = PaceBandGraphView(paces: [370, 375], targetMinSec: 360, targetMaxSec: 390,
    paceColor: .white, labelColor: .white, heartRateColor: .yellow, targetBandColor: .white)
assert(white.graphHeight == red.graphHeight && white.graphHeight == 150)
let hr = HeartRateGraphView(hrSamplesJSON: "[]", avgHeartRate: nil, maxHeartRate: nil, appearanceOverride: .white)
let speed = RunSpeedGraphView(samples: [], duration: 0, appearanceOverride: .white)
assert(hr.appearanceOverride == .white && speed.appearanceOverride == .white)
print("PASS: white treadmill phases, red work/pause, white completion, shared graph geometry and summary chart overrides")
'''
summary = (root/'Views/Run/RunSummaryView.swift').read_text()
assert 'private let appearance = RunLobbyAppearance.white' in summary
assert '@AppStorage' not in summary
assert 'StridePageBackdrop()' not in summary
assert 'RunReviewCharts(result: result, appearanceOverride: .white)' in summary
with tempfile.TemporaryDirectory(prefix='stride-run-appearance-') as directory:
    path = Path(directory)/'main.swift'
    path.write_text(code)
    binary = Path(directory)/'check'
    subprocess.run(['swiftc', str(path), '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
