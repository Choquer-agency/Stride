import SwiftUI

struct PaceNudgeSettingsSection: View {
    @AppStorage(PaceNudgePreferences.enabled) private var enabled = true
    @AppStorage(PaceNudgePreferences.gentle) private var gentle = 20.0
    @AppStorage(PaceNudgePreferences.strong) private var strong = 45.0
    @AppStorage(PaceNudgePreferences.haptic) private var haptic = false
    @AppStorage(PaceNudgePreferences.sound) private var sound = false

    var body: some View {
        Section {
            Toggle("Pace nudge", isOn: $enabled)
            if enabled {
                Stepper("Gentle cue after \(Int(gentle)) seconds", value: $gentle, in: 5...120, step: 5)
                    .onChange(of: gentle) { _, value in
                        if strong < value + 5 { strong = value + 5 }
                    }
                Stepper("Stronger cue after \(Int(strong)) seconds", value: $strong, in: (gentle + 5)...180, step: 5)
                Toggle("Subtle haptic", isOn: $haptic)
                Toggle("Sound", isOn: $sound)
            }
        } header: {
            Text("Pace nudge")
        } footer: {
            Text("A screen-edge cue appears when you stay outside your segment's target pace without changing speed. Tap the cue to dismiss until your next adjustment or segment. Treadmill cues use reported speed without a calibration offset.")
        }
    }
}
