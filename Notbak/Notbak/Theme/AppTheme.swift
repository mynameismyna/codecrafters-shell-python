import SwiftUI

/// Notbak görsel kimliği.
/// Teal (deniz yeşili-mavi) vurgu + taş gri zemin: okunaklı, sakin bir defter hissi.
enum AppTheme {
    static let ink = Color(red: 0.12, green: 0.16, blue: 0.18)
    static let muted = Color(red: 0.38, green: 0.44, blue: 0.46)
    static let paper = Color(red: 0.94, green: 0.95, blue: 0.94)
    static let paperElevated = Color(red: 0.98, green: 0.99, blue: 0.98)
    static let accent = Color(red: 0.05, green: 0.45, blue: 0.47)
    static let accentSoft = Color(red: 0.05, green: 0.45, blue: 0.47).opacity(0.12)
    static let pin = Color(red: 0.72, green: 0.42, blue: 0.18)
    static let stroke = Color(red: 0.12, green: 0.16, blue: 0.18).opacity(0.08)

    static let tagColors: [String: Color] = [
        "ink": Color(red: 0.12, green: 0.16, blue: 0.18),
        "teal": Color(red: 0.05, green: 0.45, blue: 0.47),
        "moss": Color(red: 0.28, green: 0.42, blue: 0.30),
        "clay": Color(red: 0.62, green: 0.38, blue: 0.28),
        "slate": Color(red: 0.35, green: 0.42, blue: 0.52)
    ]

    static let tagOrder = ["ink", "teal", "moss", "clay", "slate"]
}

extension Font {
    /// Başlıklar için serif tasarım — sistem New York fontunu kullanır.
    static func notbakTitle(_ size: CGFloat, weight: Font.Weight = .semibold) -> Font {
        .system(size: size, weight: weight, design: .serif)
    }

    static func notbakBody(_ size: CGFloat, weight: Font.Weight = .regular) -> Font {
        .system(size: size, weight: weight, design: .default)
    }
}
