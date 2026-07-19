import SwiftUI

struct NoteRowView: View {
    let note: Note

    private var tagColor: Color {
        AppTheme.tagColors[note.colorTag] ?? AppTheme.ink
    }

    var body: some View {
        HStack(alignment: .top, spacing: 14) {
            RoundedRectangle(cornerRadius: 2, style: .continuous)
                .fill(tagColor)
                .frame(width: 3)
                .padding(.vertical, 4)

            VStack(alignment: .leading, spacing: 6) {
                HStack(alignment: .firstTextBaseline, spacing: 8) {
                    Text(note.displayTitle)
                        .font(.notbakTitle(18, weight: .semibold))
                        .foregroundStyle(AppTheme.ink)
                        .lineLimit(1)

                    if note.isPinned {
                        Image(systemName: "pin.fill")
                            .font(.system(size: 11, weight: .semibold))
                            .foregroundStyle(AppTheme.pin)
                            .transition(.scale.combined(with: .opacity))
                    }

                    Spacer(minLength: 0)

                    Text(note.updatedAt.formatted(.relative(presentation: .named)))
                        .font(.notbakBody(12, weight: .medium))
                        .foregroundStyle(AppTheme.muted)
                }

                Text(note.previewText)
                    .font(.notbakBody(14))
                    .foregroundStyle(AppTheme.muted)
                    .lineLimit(2)
                    .multilineTextAlignment(.leading)
            }
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 14)
        .background(
            RoundedRectangle(cornerRadius: 14, style: .continuous)
                .fill(AppTheme.paperElevated)
                .shadow(color: AppTheme.ink.opacity(0.06), radius: 8, y: 3)
        }
        .overlay(
            RoundedRectangle(cornerRadius: 14, style: .continuous)
                .stroke(AppTheme.stroke, lineWidth: 1)
        )
        .contentShape(RoundedRectangle(cornerRadius: 14, style: .continuous))
    }
}
