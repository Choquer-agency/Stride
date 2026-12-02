"""Compile actual capture, persistence and sync builder; inspect JSON sent over the wire."""
from pathlib import Path
import os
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
    return source[start:end]


code = 'import Foundation\nimport CoreFoundation\nenum WorkoutType: String, Codable { case easyRun = "easy_run" }\n'
for file, signature in [
    ('Models/Workout.swift', 'struct CodableKilometerSplit'),
    ('Views/Run/RunView.swift', 'struct KilometerSplit'),
    ('ViewModels/RunViewModel.swift', 'struct RunResult'),
    ('ViewModels/RunViewModel.swift', 'struct CodableHRSample'),
    ('ViewModels/RunViewModel.swift', 'struct RunSpeedSample'),
    ('ViewModels/RunViewModel.swift', 'struct RunInclineSample'),
    ('Services/APIService.swift', 'struct AnyJSONDict'),
    ('Services/APIService.swift', 'struct AnyJSONValue'),
    ('Services/APIService.swift', 'struct WorkoutEdit'),
    ('Services/APIService.swift', 'struct WorkoutSnapshot'),
]:
    code += declaration(file, signature) + '\n'
code += (root / 'Models/RoutePoint.swift').read_text() + '\n'
# Model fields and initializer are compiled without the Xcode-only SwiftData macro.
code += (root / 'Models/RunLog.swift').read_text().replace('import SwiftData', '').replace('@Model', '') + '\n'
for name in ['RunElevationSample', 'RunNumericSample', 'RunMetricSplit', 'RunTreadmillMetrics',
             'RunSyncMetrics', 'RunSyncPayload', 'RunMetricsCapture']:
    code += declaration('Models/SyncModels.swift', 'struct ' + name) + '\n'
for file in ['Models/WorkoutSample.swift', 'Models/ParsedTreadmillSample.swift', 'Services/FTMSTreadmillDataParser.swift']:
    code += (root / file).read_text() + '\n'
code += 'final class Builder {\nvar metricsCapture = RunMetricsCapture()\nvar elapsedTime = 0.0\n'
code += declaration('ViewModels/RunViewModel.swift', 'private func recordTreadmillMetrics').replace('private func', 'func') + '\n'
for signature in ['private func decodeJSON', 'private func buildMetrics']:
    code += declaration('Services/RunSyncService.swift', signature).replace('private func', 'func') + '\n'
code += '}\n'
code += r'''
let raw = Builder()
// Speed 12 km/h, console distance 700 m, incline 1%, HR 150 bpm.
let packet = Data([0x0c, 0x01, 0xb0, 0x04, 0xbc, 0x02, 0, 10, 0, 0, 0, 150])
raw.recordTreadmillMetrics(FTMSTreadmillDataParser.parse(data: packet))
assert(raw.metricsCapture.streams["treadmill.distance_samples"]![0]["value"] == 700)
assert(raw.metricsCapture.streams["treadmill.reported_incline_samples"]![0]["value"] == 1)
assert(raw.metricsCapture.streams["treadmill.reported_speed_samples"]![0]["value"] == 12)
assert(raw.metricsCapture.streams["treadmill.heart_rate_samples"]![0]["value"] == 150)
raw.elapsedTime = 1
raw.recordTreadmillMetrics(FTMSTreadmillDataParser.parse(data: Data([1, 0])))
assert(raw.metricsCapture.streams["treadmill.distance_samples"]!.count == 1)
var capture = RunMetricsCapture()
for t in [0.0, 0.2, 0.8, 1, 1.2, 2] {
    capture.record("treadmill.reported_speed_samples", t: t, value: 12)
    capture.record("treadmill.reported_incline_samples", t: t, value: 1)
    capture.record("treadmill.distance_samples", t: t, value: 700 + t * 3)
    capture.record("distance_samples", t: t, value: t * 3)
    capture.record("pace_samples", t: t, value: 302)
    capture.record("cadence_samples", t: t, value: 170)
    capture.record("power_samples", t: t, value: 250)
}
capture.record("power_samples", t: 3, value: .nan)
capture.record("power_samples", t: 3, value: nil)
let step: [String: Any] = ["step_index": 0, "type": "rep", "planned": ["distance_m": 2500,
    "pace_min_sec_per_km": 300, "pace_max_sec_per_km": 305], "start_time_s": 0,
    "end_time_s": 755, "start_distance_m": 0, "end_distance_m": 2500]
let log = RunLog(distanceKm: 2.5, durationSeconds: 755, avgPaceSecPerKm: 302,
    dataSource: "bluetooth_ftms", treadmillBrand: "AssaultRunner",
    hrSamplesJSON: "[{\"t\":0,\"bpm\":150}]")
log.capturedMetricsJSON = capture.json(steps: [step])
log.speedSamplesJSON = "[{\"t\":0,\"kmh\":12}]"
log.inclineSamplesJSON = "[{\"t\":0,\"percent\":1}]"
let metrics = Builder().buildMetrics(for: log)
let encoded = try JSONEncoder().encode(metrics)
let wire = String(data: encoded, encoding: .utf8)!
assert(!wire.contains(":false") && !wire.contains(":true"))
let decoded = try JSONDecoder().decode(AnyJSONDict.self, from: encoded).raw
let treadmill = decoded["treadmill"] as! [String: Any]
let distance = treadmill["distance_samples"] as! [[String: Any]]
assert(distance.count == 3 && (distance[0]["value"] as! NSNumber).doubleValue == 700)
let incline = treadmill["reported_incline_samples"] as! [[String: Any]]
assert((incline[1]["t"] as! NSNumber).doubleValue == 1 && (incline[1]["value"] as! NSNumber).doubleValue == 1)
assert((treadmill["speed_samples"] as! [[String: Any]])[0]["kmh"] as! Int == 12)
assert((decoded["hr_samples"] as! [[String: Any]])[0]["bpm"] as! Int == 150)
assert((decoded["segments"] as! [[String: Any]])[0]["step_index"] as! Int == 0)
assert((decoded["power_samples"] as! [[String: Any]]).count == 3)
// Exercise the actual request envelope, including the metrics_json field name.
let payload = RunSyncPayload(id: log.id.uuidString, completedAt: "2026-12-02T16:22:00Z",
    distanceKm: 2.5, durationSeconds: 755, avgPaceSecPerKm: 302, kmSplitsJson: nil,
    elevationGainM: nil, elevationLossM: nil, metricsJson: metrics, metricsBackfillOnly: false,
    feedbackRating: nil, notes: nil, plannedWorkoutTitle: "Cruise Intervals",
    plannedWorkoutType: "intervals", plannedDistanceKm: 13, completionScore: nil,
    planName: nil, weekNumber: nil, dataSource: "bluetooth_ftms", treadmillBrand: "AssaultRunner",
    shoeId: nil, avgHeartRate: 150, maxHeartRate: 150, hrSamplesJson: log.hrSamplesJSON)
let request = try JSONSerialization.jsonObject(with: JSONEncoder().encode(payload)) as! [String: Any]
assert(request["metrics_json"] is [String: Any])
let outdoor = RunLog(distanceKm: 1, durationSeconds: 300, avgPaceSecPerKm: 300, dataSource: "gps")
outdoor.speedSamplesJSON = log.speedSamplesJSON
outdoor.routeJSON = "[{\"latitude\":49,\"longitude\":-123,\"altitude\":50,\"timestamp\":0,\"speed\":3}]"
outdoor.capturedMetricsJSON = capture.json(steps: [])
let gps = Builder().buildMetrics(for: outdoor).raw
assert(gps["speed_samples"] != nil && gps["cadence_samples"] != nil && gps["power_samples"] != nil)
assert(gps["route_points"] != nil && gps["elevation_profile"] != nil)
assert(Builder().buildMetrics(for: RunLog(distanceKm: 1, durationSeconds: 300, avgPaceSecPerKm: 300)).raw["treadmill"] == nil)
let result = RunResult(distanceKm: 2.5, durationSeconds: 755, avgPaceSecPerKm: 302,
    kmSplits: [], plannedWorkoutId: nil, plannedWorkoutTitle: nil, plannedWorkoutType: nil,
    targetDistanceKm: nil, targetPaceDescription: nil, targetDurationMinutes: nil,
    dataSource: "bluetooth_ftms", treadmillBrand: "AssaultRunner", routeJSON: nil,
    elevationGainMeters: nil, elevationLossMeters: nil, avgHeartRate: 150, maxHeartRate: 150,
    hrSamplesJSON: log.hrSamplesJSON, capturedMetricsJSON: log.capturedMetricsJSON,
    totalPauseDurationSeconds: 0, completedPauseDurations: [])
let restored = try JSONDecoder().decode(RunResult.self, from: JSONEncoder().encode(result))
assert(restored.capturedMetricsJSON == log.capturedMetricsJSON)
var legacyResult = try JSONSerialization.jsonObject(with: JSONEncoder().encode(result)) as! [String: Any]
legacyResult.removeValue(forKey: "capturedMetricsJSON")
let legacyDecoded = try JSONDecoder().decode(RunResult.self, from: JSONSerialization.data(withJSONObject: legacyResult))
assert(legacyDecoded.capturedMetricsJSON == nil)
print("PASS: captured streams, independent sampling, raw treadmill fields, step targets, outdoor metrics and sync JSON")
'''
with tempfile.TemporaryDirectory(prefix='stride-run-metrics-') as directory:
    source = Path(directory) / 'main.swift'
    source.write_text(code)
    binary = Path(directory) / 'check'
    env = dict(os.environ, CLANG_MODULE_CACHE_PATH='/tmp/stride-swift-module-cache')
    subprocess.run(['swiftc', str(source), '-o', str(binary)], check=True, env=env)
    subprocess.run([str(binary)], check=True, env=env)
