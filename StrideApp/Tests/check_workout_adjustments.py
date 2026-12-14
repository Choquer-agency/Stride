"""Run parser and interval-engine regressions with the actual Swift source."""
from pathlib import Path
import os
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
def method(signature):
    source = (root / 'ViewModels/RunViewModel.swift').read_text()
    start = source.index(signature)
    opening = source.index('{', start)
    depth, end = 1, opening + 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return source[start:end].replace('private func', 'func')

code = (root / 'Services/IntervalWorkoutParser.swift').read_text()
code += (root / 'Services/GymSessionModel.swift').read_text()
code += 'struct RunMetricsCapture' + (root / 'Models/SyncModels.swift').read_text().split('struct RunMetricsCapture', 1)[1]
code += '''
struct UIImpactFeedbackGenerator {
    enum Style { case heavy }
    init(style: Style) {}
    func impactOccurred() {}
}
struct UINotificationFeedbackGenerator {
    enum Kind { case success }
    func notificationOccurred(_ kind: Kind) {}
}
final class IntervalCuePlayer {
    static let shared = IntervalCuePlayer()
    func countdown(_ second: Int) {}
    func completed() {}
}
struct VoiceCoachService {
    static func spokenDistance(_ km: Double) -> String { String(km) }
    var announcements = 0
    mutating func announcePacePhase(paceText: String, distanceKm: Double) { announcements += 1 }
    mutating func announceStridePreparation() { announcements += 1 }
}
final class Engine {
    var progressionSegments: [IntervalSegment] = [], progressionIndex = 0
    var lastPacePhaseChangeTime = -Double.infinity
    var pacePhaseAnnouncement: String?, targetPaceDescription: String?
    var voiceCoach = VoiceCoachService()
    var candidateZone = Zone.noTarget, candidateZoneSince = 0.0, distanceOnlyMode = false
    var isStrideWorkout = false
    var strideApproachAnnouncementIndex: Int?
    var basePaceMin: Double?, basePaceMax: Double?
    var isPaused = false, runStopped = false, intervalComplete = false
    var metricsCapture = RunMetricsCapture()
    var intervalSegments: [IntervalSegment] = []
    var isIntervalWorkout: Bool { !intervalSegments.isEmpty }
    var nextIntervalSegment: IntervalSegment? {
        let next = intervalIndex + 1
        return next < intervalSegments.count ? intervalSegments[next] : nil
    }
    var currentIntervalSegment: IntervalSegment? {
        return intervalIndex < intervalSegments.count ? intervalSegments[intervalIndex] : intervalSegments.last
    }
    var intervalIndex = 0, lastCountdownTick = -1
    var elapsedTime = 0.0, distance = 0.0
    var segmentStartTime = 0.0, segmentStartDistance = 0.0
    var intervalPhaseRemaining = 0.0, intervalPhaseDistanceDone = 0.0
    var targetPaceMinSec: Double?, targetPaceMaxSec: Double?
    enum Zone { case noTarget }
    var paceZone = Zone.noTarget
    var paceGuidanceStartedAt: Double?
    func resetPaceNudge() {}
    var remainingTimeSeconds: Double?
    var isPlannedRun = true, workoutCompleted = false
    var targetDistanceKm: Double?, targetDurationMinutes: Int?, plannedPaceDescription: String?
'''
for signature in ['var currentStepTarget:', 'func stepTarget(', 'var currentStepRemaining:', 'var nextStepPreview:', 'var stridePreparationCountdown:', 'var strideApproachMeters:', 'var secondsToNextStride:',
                  'private func updateProgressionPace()', 'private func updateIntervalEngine()',
                  'private func capturedStep(', 'private func capturedSteps()', 'private func advanceIntervalSegment()', 'private func applyIntervalPace(']:
    code += "\n" + method(signature) + "\n"
code += '''
}
// Display exact prescriptions, with ordered speed ranges and effort fallbacks.
assert(WorkoutStepTarget.plannedText(summary: "Easy", details: "8 km at RPE 3-4") == "RPE 3-4")
assert(WorkoutStepTarget.plannedText(summary: "6:00/km", details: "RPE 3") == "6:00/km")
assert(WorkoutStepTarget.plannedText(summary: nil, details: "10 km at RPE 8") == "RPE 8")
assert(WorkoutStepTarget(text: "5:00/km").display == "5:00 min/km")
assert(WorkoutStepTarget(text: "6:00-6:30/km").speed == "9.2-10.0 km/h")
assert(WorkoutStepTarget(text: "6:30-6:00 per km").pace == "6:00-6:30 min/km")
assert(WorkoutStepTarget(text: "5:59/km").speed == "10.0 km/h")
assert(WorkoutStepTarget(text: "RPE 7-8").display == "RPE 7-8")
assert(WorkoutStepTarget(text: "easy").speed == nil)
assert(WorkoutStepTarget(text: "").display == "Run by feel")
assert(WorkoutStepTarget(text: "0:00").speed == nil)
assert(WorkoutStepTarget(text: "5:99/km").pace == nil)
let pacedTrial = IntervalWorkoutParser.parse("Warm-up: 2 km at 6:00-6:30/km; Main set: 10 km time trial at 4:45-5:00/km (RPE 8); Cool-down: 1 km at 6:30/km")
assert(pacedTrial.count == 3 && pacedTrial[1].distanceKm == 10)
assert(WorkoutStepTarget(text: pacedTrial[1].paceText).display == "4:45-5:00 min/km")
let trial = IntervalWorkoutParser.parse("Warm-up: 2 km at 6:00-6:30/km; Time trial: 10 km at RPE 8-9; Cool-down: 1 km at 6:30/km")
assert(trial.count == 3 && trial[1].distanceKm == 10)
assert(WorkoutStepTarget(text: trial[1].paceText).display == "RPE 8-9")
let blocks = IntervalWorkoutParser.parse("Easy: 3 km at 6:00-6:30/km; MP block: 5 km at 5:00/km; Recovery: 2 min at RPE 2; Threshold: 10 min at 4:45/km; Cool-down: 1 km easy")
assert(blocks.count == 5 && blocks[2].durationSec == 120)
assert(WorkoutStepTarget(text: blocks[1].paceText).speed == "12.0 km/h")
let effortReps = IntervalWorkoutParser.parse("Warm-up: 5 min at RPE 2; Main set: 3 x 2 min at RPE 7 with 1 min jog at RPE 2; Cool-down: 5 min at RPE 2")
assert(effortReps.count == 7 && effortReps[1].paceText == "rpe 7" && effortReps[2].paceText == "rpe 2")
let displayEngine = Engine()
displayEngine.intervalSegments = trial
displayEngine.intervalPhaseDistanceDone = 0.5
assert(displayEngine.currentStepTarget.speed == "9.2-10.0 km/h")
assert(displayEngine.currentStepRemaining == "1.50 km left in step")
assert(displayEngine.nextStepPreview?.contains("RPE 8-9") == true)
displayEngine.advanceIntervalSegment()
assert(displayEngine.currentStepTarget.display == "RPE 8-9")
assert(displayEngine.targetPaceDescription == trial[1].paceText)
assert(displayEngine.targetPaceMinSec == nil && displayEngine.targetPaceMaxSec == nil)
assert(displayEngine.currentStepRemaining == "10.00 km left in step")
assert(displayEngine.nextStepPreview?.contains("6:30 /km") == true)
displayEngine.advanceIntervalSegment()
assert(displayEngine.currentStepTarget.speed == "9.2 km/h")
assert(displayEngine.nextStepPreview == nil)
assert(WorkoutStepTarget(text: "6:00-6:30/km").headline == "TARGET 6:00–6:30 /km")
assert(WorkoutStepTarget(text: "6:00-6:30/km").cue == nil)
let strideDisplay = Engine()
strideDisplay.isStrideWorkout = true
strideDisplay.plannedPaceDescription = "6:00-6:30/km"
strideDisplay.intervalSegments = IntervalWorkoutParser.strides("8 km with 6 × 20 sec strides in the final 2 km", totalKm: 8, easyPace: "6:00-6:30/km")
strideDisplay.intervalIndex = 2
assert(strideDisplay.currentStepTarget.headline == "TARGET RPE 8/10")
assert(strideDisplay.currentStepTarget.cue == "Fast and relaxed · Not a sprint")
assert(strideDisplay.currentStepTarget.paceRange == nil)
assert(strideDisplay.nextStepPreview == "Next: 1:00 easy recovery")
strideDisplay.intervalIndex = 3
assert(strideDisplay.currentStepTarget.headline == "TARGET 6:00–6:30 /km")
assert(strideDisplay.nextStepPreview == nil)
strideDisplay.intervalIndex = 4
assert(strideDisplay.currentStepTarget.pace != nil)
assert(strideDisplay.nextStepPreview == nil)
let timedDisplay = Engine()
timedDisplay.intervalSegments = effortReps
timedDisplay.intervalPhaseRemaining = 61
assert(timedDisplay.currentStepRemaining == "1:01 left in step")
let steadyDisplay = Engine()
steadyDisplay.targetPaceDescription = "6:00-6:30/km"
steadyDisplay.targetDistanceKm = 5
steadyDisplay.distance = 2
assert(steadyDisplay.currentStepTarget.speed == "9.2-10.0 km/h")
assert(steadyDisplay.currentStepRemaining == "3.00 km to go")
steadyDisplay.progressionSegments = blocks.filter { $0.distanceKm != nil }
steadyDisplay.progressionIndex = 1
assert(steadyDisplay.currentStepTarget.speed == "12.0 km/h")
assert(steadyDisplay.currentStepRemaining == "6.00 km left in step")
let strides = IntervalWorkoutParser.strides("6 km with 4 × 20 sec strides included in the final 2 km", totalKm: 6, easyPace: "6:00–6:30")
assert(strides.count == 12 && strides[0].distanceKm == 4)
assert(strides[0].paceBounds?.min == 360 && strides[0].paceBounds?.max == 390)
assert(IntervalWorkoutParser.strides("7 km with 4 × 20 sec strides included in the final 2 km", totalKm: 7, easyPace: "6:00-6:30/km")[0].paceBounds?.max == 390)
assert(strides[1].durationSec == 3 && strides[2].durationSec == 20)
assert(strides[3].durationSec == 60 && strides[2].paceBounds == nil)
assert(IntervalWorkoutParser.strides("Easy run", totalKm: 6, easyPace: nil).isEmpty)
let timed = IntervalWorkoutParser.parse("Warm-up: 2.5 km at 6:00–6:30/km; Main set: 10 × 1 min at roughly 4:45–5:00/km effort (RPE 7) with 1 min easy float between; Cool-down: 2.5 km at 6:00–6:30/km")
assert(timed.count == 21)
assert(timed[1].durationSec == 60 && timed[2].durationSec == 60)
let distance = IntervalWorkoutParser.parse("Warm-up: 2 km at 6:00/km (easy)\\nMain set: 3 × 2 km at 4:50/km (threshold) with 90 sec jog at 6:30/km between reps\\nCool-down: 2 km at 6:00/km (easy)")
assert(distance.count == 7)
assert(distance[1].distanceKm == 2 && distance[2].durationSec == 90)
assert(distance[2].paceText == "6:30")
assert(distance[0].paceBounds!.min == 345)
let metres = IntervalWorkoutParser.parse("Warm up: 10 minutes at 6:00/km; 6 x 400 m @ 4:30-4:45/km with 200 m jog; Cool down: 5 min at 6:30/km")
assert(metres.count == 13 && metres[0].durationSec == 600)
assert(metres[1].distanceKm == 0.4 && metres[2].distanceKm == 0.2)
let decimal = IntervalWorkoutParser.parse("4 X 1.5 MIN at 5:00/km with 30 SEC rest")
assert(decimal.count == 7 && decimal[0].durationSec == 90)
let tempo = IntervalWorkoutParser.parse("Total: 11 km\\nWarm-up: 2.5 km at 6:00–6:30/km\\nMain set: 6 km continuous at 5:00/km (RPE 7)\\nCool-down: 2.5 km at 6:00–6:30/km")
assert(tempo.count == 3 && tempo[1].distanceKm == 6 && tempo[1].paceText == "5:00")
let cruise = IntervalWorkoutParser.parse("Total: 9 km\\nWarm-up: 2 km at 6:00–6:30/km\\nMain set: 3 × 1.5 km at 5:00/km (RPE 7) with 90 sec jog at 6:30/km (0.25 km) between reps\\nCool-down: 2 km at 6:00–6:30/km")
assert(cruise.count == 7 && cruise[1].distanceKm == 1.5 && cruise[2].durationSec == 90)
assert(IntervalWorkoutParser.parse("Easy Run + Strides — Total: 7 km at 6:00–6:30/km, with 4 × 20 sec strides included in the final 2 km").isEmpty)
assert(IntervalWorkoutParser.parse("Easy run 9 km at 6:00/km").isEmpty)
assert(IntervalWorkoutParser.parse("6 x 1 min at 5:00/km").isEmpty)
assert(IntervalWorkoutParser.parse("0 x 1 min at 5:00/km with 1 min jog").isEmpty)
assert(IntervalWorkoutParser.parse(nil).isEmpty)
assert(IntervalWorkoutParser.parse("Warm-up: easy; 4 x 1 min at 5:00/km with 1 min jog").isEmpty)
assert(IntervalWorkoutParser.parse("4 x 1 min at 5:00/km with 1 min jog; 3 x 2 min at 4:30/km with 1 min jog").isEmpty)

let progression = IntervalWorkoutParser.progression("Long Run with MP Finish — Total: 24 km. First 21 km at 6:00–6:30/km, final 3 km at 5:30/km (adjusted MP, RPE 5–6).", totalKm: 24)
assert(progression.count == 2 && progression[0].distanceKm == 21)
assert(progression[0].paceBounds!.min == 360 && progression[1].paceBounds!.min == 315)
assert(IntervalWorkoutParser.progression("First 21 km at 6:00/km, final 3 km at 5:30/km", totalKm: 23).isEmpty)
assert(IntervalWorkoutParser.progression("Easy 24 km at 6:00/km", totalKm: 24).isEmpty)
let progressionEngine = Engine()
progressionEngine.progressionSegments = progression
progressionEngine.targetPaceMinSec = 360
progressionEngine.targetPaceMaxSec = 390
progressionEngine.distance = 20.99
progressionEngine.updateIntervalEngine()
assert(progressionEngine.targetPaceMinSec == 360 && progressionEngine.voiceCoach.announcements == 0)
progressionEngine.isPaused = true
progressionEngine.distance = 21.02
progressionEngine.updateIntervalEngine()
assert(progressionEngine.progressionIndex == 0)
progressionEngine.isPaused = false
progressionEngine.updateIntervalEngine()
assert(progressionEngine.targetPaceMinSec == 315 && progressionEngine.targetPaceMaxSec == 345)
assert(progressionEngine.targetPaceDescription == "5:30" && progressionEngine.pacePhaseAnnouncement != nil)
assert(progressionEngine.voiceCoach.announcements == 1 && !progressionEngine.intervalComplete)
progressionEngine.distance = 24
progressionEngine.updateIntervalEngine()
assert(progressionEngine.voiceCoach.announcements == 1)
let engine = Engine()
engine.intervalSegments = decimal
engine.elapsedTime = 89
engine.updateIntervalEngine()
assert(engine.intervalIndex == 0 && engine.intervalPhaseRemaining == 1)
engine.isPaused = true
engine.elapsedTime = 100
engine.updateIntervalEngine()
assert(engine.intervalIndex == 0)
engine.isPaused = false
engine.updateIntervalEngine()
assert(engine.intervalIndex == 1 && engine.intervalPhaseRemaining == 20)
assert(engine.targetPaceMinSec == nil)
engine.elapsedTime = 125
engine.updateIntervalEngine()
assert(engine.intervalIndex == 2 && engine.intervalPhaseRemaining == 85)
assert(engine.targetPaceMinSec == 285)
engine.elapsedTime = 1000
engine.updateIntervalEngine()
assert(engine.intervalComplete)
let strideEngine = Engine()
strideEngine.isStrideWorkout = true
strideEngine.basePaceMin = 360
strideEngine.basePaceMax = 390
strideEngine.intervalSegments = strides
strideEngine.distance = 3.86
strideEngine.updateIntervalEngine()
assert(strideEngine.strideApproachMeters == 140)
assert(strideEngine.voiceCoach.announcements == 1)
strideEngine.updateIntervalEngine()
assert(strideEngine.voiceCoach.announcements == 1)
strideEngine.distance = 4
strideEngine.updateIntervalEngine()
assert(strideEngine.intervalIndex == 1 && strideEngine.intervalPhaseRemaining == 3)
assert(strideEngine.stridePreparationCountdown == 3)
assert(strideEngine.targetPaceMinSec == 360 && strideEngine.targetPaceMaxSec == 390)
strideEngine.elapsedTime = 3
strideEngine.updateIntervalEngine()
assert(strideEngine.intervalIndex == 2 && strideEngine.intervalPhaseRemaining == 20)
assert(strideEngine.targetPaceMinSec == nil)
strideEngine.elapsedTime = 23
strideEngine.updateIntervalEngine()
assert(strideEngine.intervalIndex == 3 && strideEngine.intervalPhaseRemaining == 60)
assert(strideEngine.secondsToNextStride == 63)
assert(strideEngine.targetPaceMinSec == 360)
strideEngine.elapsedTime = 70
strideEngine.updateIntervalEngine()
assert(strideEngine.voiceCoach.announcements == 2 && strideEngine.secondsToNextStride == 16)
strideEngine.elapsedTime = 300
strideEngine.updateIntervalEngine()
assert(strideEngine.intervalComplete && strideEngine.targetPaceMinSec == 360)
let distEngine = Engine()
distEngine.intervalSegments = distance
distEngine.distance = 1.99
distEngine.updateIntervalEngine()
assert(distEngine.intervalIndex == 0)
distEngine.distance = 2
distEngine.updateIntervalEngine()
assert(distEngine.intervalIndex == 1 && distEngine.targetPaceMinSec == 275)
distEngine.distance = 4
distEngine.updateIntervalEngine()
assert(distEngine.intervalIndex == 2 && distEngine.intervalPhaseRemaining == 90)
assert(distEngine.targetPaceMinSec == 375)

// Run Bryce's complete prescription through observed transitions and inspect captured targets.
let bryce = Engine()
bryce.intervalSegments = IntervalWorkoutParser.parse("Warm-up: 2.5 km at 6:00-6:30/km; Main set: 3 x 2.5 km at 5:00-5:05/km with 400 m jog; Cool-down: 2.2 km at 6:00-6:30/km")
assert(bryce.intervalSegments.count == 7)
assert(bryce.capturedSteps().count == 7)
assert(bryce.capturedSteps()[1]["status"] as! String == "not_started")
for (index, phase) in bryce.intervalSegments.enumerated() {
    let km = phase.distanceKm!
    bryce.distance += km
    bryce.elapsedTime += km * (index % 2 == 1 ? 302 : 360)
    bryce.updateIntervalEngine()
}
// A final packet crosses the last distance boundary by one meter.
bryce.distance += 0.001
bryce.elapsedTime += 1
bryce.updateIntervalEngine()
let captured = bryce.capturedSteps()
assert(captured.count == 7 && bryce.intervalComplete)
assert(captured[1]["type"] as! String == "rep")
assert(captured[2]["type"] as! String == "recovery")
assert(captured[6]["type"] as! String == "cooldown")
let target = captured[1]["planned"] as! [String: Any]
assert(target["distance_m"] as! Double == 2500)
assert(target["pace_min_sec_per_km"] as! Double == 300)
assert(target["pace_max_sec_per_km"] as! Double == 305)
assert(captured[1]["start_time_s"] as! Double == 900)
assert(captured[1]["end_time_s"] as! Double == 1655)
assert(captured[1]["start_distance_m"] as! Double == 2500)
assert(captured[1]["end_distance_m"] as! Double == 5000)
assert(captured[6]["status"] as! String == "completed")
assert(progressionEngine.metricsCapture.completedSteps.count == 1)

for (item, unit) in [("DB Split Squat 3×8 @ 20 kg/hand", "lb each"),
                     ("Kettlebell swing 3×10 @ 25 kg", "lb"),
                     ("Medicine ball twist 3×12 @ 8 lbs", "kg"),
                     ("Med Ball twist 3×12 @ 8 lb", "kg"),
                     ("Back squat 3×8 @ 40 kg", "kg total incl. bar")] {
    let exercise = GymSessionModel.parseExercise(item)
    assert(exercise.weightSuffix == unit, item)
    assert(exercise.weightKg != nil, item)
}
assert(abs(GymSessionModel.parseExercise("DB Split Squat 3×8 @ 20 kg/hand").weightKg! - 45 * GymSessionModel.kilogramsPerPound) < 0.00001)
assert(abs(GymSessionModel.parseExercise("Barbell press 3×8 @ 40 lb").weightKg! - 40 * GymSessionModel.kilogramsPerPound) < 0.00001)
assert(GymSessionModel.equipmentUnits(in: "Landmine press 3×8 @ 20 kg") == "Landmine press 3×8 @ 20 kg plates on loaded end")
print("PASS: timed/distance intervals, recoveries, phase targets, pause, delayed ticks, completion, and equipment units")
'''
with tempfile.TemporaryDirectory() as directory:
    test = Path(directory) / 'main.swift'
    test.write_text(code)
    env = dict(os.environ, CLANG_MODULE_CACHE_PATH='/tmp/stride-swift-module-cache')
    subprocess.run(['swift', str(test)], check=True, env=env)
