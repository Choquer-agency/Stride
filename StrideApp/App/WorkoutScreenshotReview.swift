#if DEBUG && targetEnvironment(simulator)
import SwiftUI
import SwiftData
import UIKit

/// Simulator-only review of real screens. Never authenticates, records, saves, or connects hardware.
struct WorkoutScreenshotReview: View {
    private struct Case: Identifiable {
        var id: Int
        var key: String
        var workout: Workout
        var screen: String
        var step: Int
        var label: String
        var target: String
        var schedules: [String]
    }
    @State private var cases: [Case] = []
    @State private var selected = 0
    @StateObject private var model = RunViewModel()
    private var documents: URL { FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0] }

    var body: some View {
        Group {
            if cases.indices.contains(selected) {
                let item = cases[selected]
                NavigationStack {
                    if item.screen == "detail" {
                        WorkoutDetailView(workout: item.workout, onComplete: {})
                    } else if item.screen.hasPrefix("gym") {
                        GymWorkoutPlayerView(workout: item.workout, onFinished: { _ in },
                            screenshotStageIndex: item.step, screenshotPreview: item.screen == "gym-preview")
                    } else if item.screen == "outdoor" {
                        OutdoorRunView(viewModel: model, onStartRun: {}, onFinishRun: {})
                    } else if item.screen == "summary" {
                        RunSummaryView(result: model.buildRunResult(), score: 97, shoes: [], onSave: { _,_,_,_,_ in })
                    } else {
                        RunView(viewModel: model, onFinishRun: {})
                    }
                }
                .id(selected)
            } else { Color.white }
        }
        .task {
            buildCases()
            var lastRequest = ""
            while !Task.isCancelled {
                let request = (try? String(contentsOf: documents.appendingPathComponent("screenshot-request.txt"), encoding: .utf8)) ?? ""
                if request != lastRequest {
                    lastRequest = request
                    let parts = request.split(separator: ":")
                    if let first = parts.first, let index = Int(first), cases.indices.contains(index) {
                        if parts.count > 1 && parts[1] == "bottom" { scrollToBottom() }
                        else { select(index) }
                    }
                }
                try? await Task.sleep(for: .milliseconds(100))
            }
        }
        .onOpenURL { url in
            guard url.host == "ui-review" else { return }
            let parts = url.pathComponents.filter { $0 != "/" }
            if let first = parts.first, let index = Int(first), cases.indices.contains(index) {
                if parts.last == "bottom" {
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) { scrollToBottom() }
                } else {
                    select(index)
                }
            }
        }
    }

    private func select(_ index: Int) {
        let item = cases[index]
        model.configureScreenshot(workout: item.workout, step: item.step)
        model.configureScreenshotVariation(item.screen)
        selected = index
    }

    private func buildCases() {
        guard cases.isEmpty, let content = try? String(contentsOf: documents.appendingPathComponent("screenshot-plan.txt"), encoding: .utf8) else { return }
        UserDefaults.standard.set("white", forKey: RunLobbyAppearance.storageKey)
        let f = DateFormatter(); f.locale = Locale(identifier: "en_US_POSIX"); f.dateFormat = "yyyy-MM-dd"
        let start = f.date(from: "2026-12-14")!, end = f.date(from: "2027-01-17")!
        let weeks = PlanParser.parse(content: content, startDate: f.date(from: "2026-08-06")!, raceDate: end)
        var result: [Case] = []
        var keys: [String: Int] = [:]
        var schedule: [[String: Any]] = []
        func add(_ workout: Workout, _ screen: String, _ step: Int, _ label: String, _ target: String, key: String) {
            let occurrence = "\(f.string(from: workout.date)) · \(workout.title) · \(workout.distanceDisplay ?? "Gym")"
            if let i = keys[key] {
                if !result[i].schedules.contains(occurrence) { result[i].schedules.append(occurrence) }
            } else {
                keys[key] = result.count
                result.append(Case(id: result.count, key: key, workout: workout, screen: screen, step: step,
                                   label: label, target: target, schedules: [occurrence]))
            }
        }
        let preview = RunViewModel()
        for value in weeks.flatMap(\.workouts).filter({ $0.date >= start && $0.date <= end }).sorted(by: { $0.date < $1.date }) {
            let w = Workout(date: value.date, workoutType: value.workoutType, title: value.title,
                details: value.details, distanceKm: value.distanceKm, durationMinutes: value.durationMinutes,
                paceDescription: value.paceDescription)
            guard w.workoutType != .rest else { continue }
            let gym = [.gym, .crossTraining, .mobility].contains(w.workoutType)
            preview.loadPlannedWorkout(w)
            let steps = preview.screenshotSteps
            let base = gym || !steps.isEmpty ? (w.title + "|" + (w.details ?? "")) : "\(w.workoutType.rawValue)|\(w.title)|\(w.paceDescription ?? "")"
            let before = result.count
            add(w, "detail", 0, "Before the session", "Full prescription", key: base + "|detail")
            var phases: [[String: Any]] = []
            if gym {
                let stages = GymSessionModel.stages(fromPrescription: w.details ?? w.title)
                for (index, stage) in stages.enumerated() {
                    let detail: String
                    switch stage.kind {
                    case .timed(let seconds): detail = "\(seconds) seconds"
                    case .manual(let text): detail = text
                    case .reps(let reps, _, let suffix): detail = "\(reps) reps · \(GymSessionModel.displayLoad(stage.loadKg ?? 0, suffix: suffix))"
                    }
                    let key = "gym|\(stage.exerciseName)|\(stage.sideLabel ?? "")|\(detail)|\(stage.loadKg ?? 0)|\(stage.loadSuffix)"
                    if stage.exerciseName.hasPrefix("SkiErg"), index == 0 || !stages[index - 1].exerciseName.hasPrefix("SkiErg") {
                        let group = stages.dropFirst(index).prefix { $0.exerciseName.hasPrefix("SkiErg") }
                        let previewKey = group.map { "\($0.exerciseName)|\(String(describing: $0.kind))" }.joined(separator: ";")
                        add(w, "gym-preview", index, "\(stage.sectionLabel) · SkiErg overview", "\(group.count) phases", key: "ski-preview|" + previewKey)
                    }
                    add(w, "gym-stage", index, "\(stage.exerciseName) \(stage.sideLabel ?? "")", detail, key: key)
                    phases.append(["label": stage.exerciseName, "target": detail])
                }
                add(w, "gym-complete", stages.count, "Gym session complete", "Finish Session", key: "gym-complete")
            } else {
                if steps.isEmpty {
                    add(w, "run", 0, "Standard run", preview.currentStepTarget.display, key: base + "|run")
                } else {
                    for (index, phase) in steps.enumerated() {
                        preview.configureScreenshot(workout: w, step: index)
                        let label = "\(phase.displayLabel) · \(phase.distanceKm.map { "\($0) km" } ?? phase.durationSec.map { "\(Int($0)) seconds" } ?? "")"
                        add(w, "run", index, label, preview.currentStepTarget.display, key: base + "|phase-\(index)")
                        phases.append(["label": phase.displayLabel, "target": preview.currentStepTarget.display,
                                       "distanceKm": phase.distanceKm as Any? ?? NSNull(), "durationSeconds": phase.durationSec as Any? ?? NSNull()])
                    }
                }
                if w.workoutType == .race {
                    add(w, "outdoor", 0, "Race · outdoor screen", preview.currentStepTarget.display, key: "race-outdoor")
                }
                add(w, "summary", max(0, steps.count - 1), "Run complete · example data", "Always white", key: "summary|\(w.workoutType.rawValue)")
                if before == 0 {
                    add(w, "run-paused", 0, "Paused run", "Resume / hold to end", key: "run-paused")
                    for variant in ["nudge-slow-gentle", "nudge-slow-strong", "nudge-fast-gentle", "nudge-fast-strong"] {
                        add(w, variant, 0, variant.replacingOccurrences(of: "-", with: " "), "Pace cue · example state", key: variant)
                    }
                }
                if !steps.isEmpty {
                    add(w, "run-finished", steps.count - 1, "Structured workout complete", "White completion state", key: "run-finished")
                }
            }
            schedule.append(["date": f.string(from: w.date), "title": w.title, "type": w.workoutType.rawValue,
                "details": w.details ?? "", "distanceKm": w.distanceKm as Any? ?? NSNull(),
                "phases": phases, "newScreens": result.count - before])
        }
        if let completed = result.firstIndex(where: { $0.screen == "run-finished" }),
           let threshold = result.first(where: { $0.workout.title == "Threshold Blocks" }) {
            result[completed].workout = threshold.workout
            preview.loadPlannedWorkout(threshold.workout)
            result[completed].step = preview.screenshotSteps.count - 1
        }
        cases = result
        let manifest: [String: Any] = ["from": "2026-12-14", "through": "2027-01-17", "requestedThrough": "2027-01-12",
            "note": "Real SwiftUI screens with actual plan parsing. Live readings are simulated. Repeated easy screens and identical gym exercises are shared. All structured run reps are retained. Five extra race-week days included.",
            "schedule": schedule,
            "screens": result.map { ["id": $0.id, "file": String(format: "%03d.png", $0.id), "screen": $0.screen,
                "label": $0.label, "target": $0.target, "workout": $0.workout.title, "details": $0.workout.details ?? "",
                "schedules": $0.schedules, "bottom": $0.screen.hasPrefix("gym") || $0.screen == "detail"] as [String: Any] }]
        if let data = try? JSONSerialization.data(withJSONObject: manifest, options: [.prettyPrinted, .sortedKeys]) {
            try? data.write(to: documents.appendingPathComponent("screenshot-manifest.json"))
        }
        if !cases.isEmpty { select(0) }
    }

    private func scrollToBottom() {
        func visit(_ view: UIView) {
            if let scroll = view as? UIScrollView, scroll.contentSize.height > scroll.bounds.height + 10 {
                scroll.setContentOffset(CGPoint(x: 0, y: max(0, scroll.contentSize.height - scroll.bounds.height + scroll.adjustedContentInset.bottom)), animated: false)
            }
            view.subviews.forEach(visit)
        }
        UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.flatMap(\.windows).filter(\.isKeyWindow).forEach(visit)
    }
}
#endif
