import Foundation

/// Sample-driven state machine. Time is active-run time; gaps never count as inaction.
struct PaceNudgeEngine {
    private var segmentID: String?
    private var anchorSpeed: Double?
    private var offTargetSince: TimeInterval?
    private var lastSampleTime: TimeInterval?
    private var dismissed = false

    mutating func dismiss() { dismissed = true }

    mutating func update(time: TimeInterval, segmentID: String, kind: IntervalSegment.Kind?,
                         target: ClosedRange<Double>?, pace: Double, speedMps: Double,
                         speedChangeTolerance: Double = 0.05, enabled: Bool = true,
                         gentleAfter: Double = 20, strongAfter: Double = 45) -> Int {
        let eligible: Bool
        if let kind {
            if case .work = kind { eligible = true } else { eligible = false }
        } else {
            eligible = true
        }
        guard enabled, eligible, let target, pace.isFinite, pace > 0,
              speedMps.isFinite, speedMps > 0 else {
            self = PaceNudgeEngine()
            return 0
        }
        if self.segmentID != segmentID || lastSampleTime.map({ time - $0 > 5 || time < $0 }) == true {
            self = PaceNudgeEngine()
            self.segmentID = segmentID
        }
        lastSampleTime = time
        let changed = anchorSpeed.map { abs(speedMps - $0) >= speedChangeTolerance } ?? false
        if anchorSpeed == nil || changed { anchorSpeed = speedMps }
        if changed {
            dismissed = false
            offTargetSince = nil
        }
        guard !target.contains(pace) else {
            offTargetSince = nil
            return 0
        }
        if offTargetSince == nil { offTargetSince = time }
        guard !dismissed, !changed else { return 0 }
        let duration = time - (offTargetSince ?? time)
        let gentle = gentleAfter.isFinite ? max(5, gentleAfter) : 20
        let strong = strongAfter.isFinite ? max(gentle + 5, strongAfter) : max(gentle + 5, 45)
        if duration >= strong { return 2 }
        return duration >= gentle ? 1 : 0
    }
}

/// Shared keys keep the settings UI and run pipeline on the same persisted defaults.
enum PaceNudgePreferences {
    static let enabled = "paceNudgeEnabled"
    static let gentle = "paceNudgeGentleSeconds"
    static let strong = "paceNudgeStrongSeconds"
    static let haptic = "paceNudgeHaptic"
    static let sound = "paceNudgeSound"

    static let defaults: UserDefaults = {
        UserDefaults.standard.register(defaults: [enabled: true, gentle: 20.0, strong: 45.0,
                                                haptic: false, sound: false])
        return .standard
    }()
}
