import SwiftUI

struct EmptyStateView: View {
    let onCreate: () -> Void
    @State private var pulse = false

    var body: some View {
        VStack(spacing: 28) {
            Spacer()

            ZStack {
                Circle()
                    .fill(AppTheme.accentSoft)
                    .frame(width: 120, height: 120)
                    .scaleEffect(pulse ? 1.08 : 1.0)

                Image(systemName: "book.closed.fill")
                    .font(.system(size: 44, weight: .light))
                    .foregroundStyle(AppTheme.accent)
                    .scaleEffect(pulse ? 1.04 : 0.96)
                    .animation(.easeInOut(duration: 2.2).repeatForever(autoreverses: true), value: pulse)
            }

            VStack(spacing: 10) {
                Text("Notbak")
                    .font(.notbakTitle(36, weight: .bold))
                    .foregroundStyle(AppTheme.ink)

                Text("Düşüncelerini, listelerini ve anılarını tek yerde tut.")
                    .font(.notbakBody(16))
                    .foregroundStyle(AppTheme.muted)
                    .multilineTextAlignment(.center)
                    .padding(.horizontal, 36)
            }

            Button(action: onCreate) {
                Text("İlk notunu yaz")
                    .font(.notbakBody(16, weight: .semibold))
                    .foregroundStyle(.white)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 16)
                    .background(
                        RoundedRectangle(cornerRadius: 14, style: .continuous)
                            .fill(AppTheme.accent)
                    )
            }
            .padding(.horizontal, 40)
            .padding(.top, 8)

            Spacer()
            Spacer()
        }
        .onAppear {
            withAnimation(.easeInOut(duration: 2.2).repeatForever(autoreverses: true)) {
                pulse = true
            }
        }
    }
}
