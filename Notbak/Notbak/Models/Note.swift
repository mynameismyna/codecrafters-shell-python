import Foundation
import SwiftData

/// Notbak'taki tek bir not kaydı.
/// SwiftData: Apple'ın modern yerel veritabanı katmanı; UserDefaults'tan daha güçlü,
/// Core Data'ya göre SwiftUI ile daha doğal entegre olur.
@Model
final class Note {
    @Attribute(.unique) var id: UUID
    var title: String
    var content: String
    var createdAt: Date
    var updatedAt: Date
    var isPinned: Bool
    var colorTag: String

    init(
        title: String = "",
        content: String = "",
        isPinned: Bool = false,
        colorTag: String = "ink"
    ) {
        self.id = UUID()
        self.title = title
        self.content = content
        self.createdAt = .now
        self.updatedAt = .now
        self.isPinned = isPinned
        self.colorTag = colorTag
    }

    var previewText: String {
        let trimmed = content.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return "Boş not" }
        return trimmed
    }

    var displayTitle: String {
        let trimmed = title.trimmingCharacters(in: .whitespacesAndNewlines)
        if !trimmed.isEmpty { return trimmed }
        let firstLine = content
            .split(separator: "\n", omittingEmptySubsequences: true)
            .first
            .map(String.init)?
            .trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
        return firstLine.isEmpty ? "Adsız not" : firstLine
    }
}
