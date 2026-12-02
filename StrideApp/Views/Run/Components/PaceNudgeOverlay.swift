import SwiftUI
import AudioToolbox

struct PaceNudgeOverlay: View {
    let level: Int
    let tooFast: Bool
    let dismiss: () -> Void
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.scenePhase) private var scenePhase
    @AppStorage(PaceNudgePreferences.haptic) private var haptic = false
    @AppStorage(PaceNudgePreferences.sound) private var sound = false
    @AppStorage("hapticFeedback") private var hapticFeedback = true
    @State private var bright = false

    var body: some View {
        ZStack(alignment: .top) {
            RoundedRectangle(cornerRadius: 28)
                .strokeBorder(Color.orange.opacity(reduceMotion ? 0.35 : (bright ? (level == 2 ? 0.8 : 0.45) : 0.12)),
                              lineWidth: reduceMotion ? 3 : (level == 2 ? 10 : 5))
                .ignoresSafeArea()
                .allowsHitTesting(false)
            // Only the screen edges and pill intercept taps; run controls remain usable.
            HStack {
                Color.clear.frame(width: 16).contentShape(Rectangle()).onTapGesture(perform: dismiss)
                Spacer()
                Color.clear.frame(width: 16).contentShape(Rectangle()).onTapGesture(perform: dismiss)
            }
            .accessibilityHidden(true)
            VStack {
                Color.clear.frame(height: 8).contentShape(Rectangle()).onTapGesture(perform: dismiss)
                Spacer()
                Color.clear.frame(height: 8).contentShape(Rectangle()).onTapGesture(perform: dismiss)
            }
            .accessibilityHidden(true)
            Button(action: dismiss) {
                Text(tooFast ? "Ease back to target pace · Tap to dismiss" : "Build toward target pace · Tap to dismiss")
                    .font(.inter(size: 12, weight: .semibold))
                    .foregroundStyle(.white)
                    .padding(10)
                    .background(.black.opacity(0.9), in: Capsule())
            }
            .buttonStyle(.plain)
            .padding(.top, 8)
            .accessibilityLabel("Pace nudge. \(tooFast ? "Slow down" : "Speed up"). Dismiss until next speed adjustment or segment.")
        }
        .task(id: "\(level)-\(reduceMotion)-\(scenePhase)") {
            bright = false
            guard scenePhase == .active else { return }
            // Feedback only on entry/escalation, never on every animation cycle.
            if haptic && hapticFeedback { UIImpactFeedbackGenerator(style: .soft).impactOccurred() }
            if sound { AudioServicesPlaySystemSound(1057) }
            guard !reduceMotion else { return }
            withAnimation(.easeInOut(duration: level == 2 ? 0.7 : 1.8).repeatForever(autoreverses: true)) {
                bright = true
            }
        }
    }
}

struct PaceNudgeModifier: ViewModifier {
    @ObservedObject var viewModel: RunViewModel

    func body(content: Content) -> some View {
        content.overlay {
            if viewModel.paceNudgeLevel > 0 && !viewModel.isPaused {
                PaceNudgeOverlay(level: viewModel.paceNudgeLevel, tooFast: viewModel.paceNudgeTooFast,
                                 dismiss: viewModel.dismissPaceNudge)
                    .id(viewModel.paceNudgeLevel)
            }
        }
    }
}
