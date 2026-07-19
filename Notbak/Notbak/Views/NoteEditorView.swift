import SwiftUI
import SwiftData

struct NoteEditorView: View {
    @Bindable var note: Note
    @Environment(\.dismiss) private var dismiss
    @Environment(\.modelContext) private var modelContext

    @State private var titleText: String = ""
    @State private var bodyText: String = ""
    @FocusState private var focusedField: Field?
    @State private var showDeleteConfirm = false
    @State private var appear = false

    private enum Field {
        case title, body
    }

    var body: some View {
        ZStack {
            AppTheme.paper.ignoresSafeArea()

            VStack(spacing: 0) {
                colorPicker
                    .padding(.horizontal, 20)
                    .padding(.top, 8)
                    .opacity(appear ? 1 : 0)
                    .offset(y: appear ? 0 : -8)

                TextField("Başlık", text: $titleText)
                    .font(.notbakTitle(28, weight: .bold))
                    .foregroundStyle(AppTheme.ink)
                    .focused($focusedField, equals: .title)
                    .padding(.horizontal, 20)
                    .padding(.top, 16)
                    .submitLabel(.next)
                    .onSubmit { focusedField = .body }

                TextEditor(text: $bodyText)
                    .font(.notbakBody(17))
                    .foregroundStyle(AppTheme.ink)
                    .scrollContentBackground(.hidden)
                    .focused($focusedField, equals: .body)
                    .padding(.horizontal, 16)
                    .padding(.top, 8)
            }
        }
        .navigationBarTitleDisplayMode(.inline)
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) {
                Menu {
                    Button {
                        note.isPinned.toggle()
                        persist()
                    } label: {
                        Label(
                            note.isPinned ? "Sabiti kaldır" : "Sabitle",
                            systemImage: note.isPinned ? "pin.slash" : "pin"
                        )
                    }

                    Button(role: .destructive) {
                        showDeleteConfirm = true
                    } label: {
                        Label("Notu sil", systemImage: "trash")
                    }
                } label: {
                    Image(systemName: "ellipsis.circle")
                        .foregroundStyle(AppTheme.accent)
                }
            }
        }
        .confirmationDialog(
            "Bu not silinsin mi?",
            isPresented: $showDeleteConfirm,
            titleVisibility: .visible
        ) {
            Button("Sil", role: .destructive) {
                modelContext.delete(note)
                dismiss()
            }
            Button("Vazgeç", role: .cancel) {}
        }
        .onAppear {
            titleText = note.title
            bodyText = note.content
            focusedField = note.title.isEmpty && note.content.isEmpty ? .title : .body
            withAnimation(.easeOut(duration: 0.35)) {
                appear = true
            }
        }
        .onChange(of: titleText) { _, newValue in
            note.title = newValue
            persist()
        }
        .onChange(of: bodyText) { _, newValue in
            note.content = newValue
            persist()
        }
        .onDisappear {
            pruneIfEmpty()
        }
    }

    private var colorPicker: some View {
        HStack(spacing: 12) {
            ForEach(AppTheme.tagOrder, id: \.self) { tag in
                let color = AppTheme.tagColors[tag] ?? AppTheme.ink
                Button {
                    withAnimation(.spring(response: 0.35, dampingFraction: 0.7)) {
                        note.colorTag = tag
                        persist()
                    }
                } label: {
                    Circle()
                        .fill(color)
                        .frame(width: 22, height: 22)
                        .overlay {
                            if note.colorTag == tag {
                                Circle()
                                    .strokeBorder(.white, lineWidth: 2)
                                    .padding(3)
                            }
                        }
                        .overlay {
                            Circle()
                                .stroke(AppTheme.ink.opacity(0.12), lineWidth: 1)
                        }
                        .scaleEffect(note.colorTag == tag ? 1.15 : 1.0)
                }
                .buttonStyle(.plain)
                .accessibilityLabel("Renk: \(tag)")
            }
            Spacer()
            Text(note.updatedAt.formatted(date: .abbreviated, time: .shortened))
                .font(.notbakBody(12, weight: .medium))
                .foregroundStyle(AppTheme.muted)
        }
    }

    private func persist() {
        note.updatedAt = .now
    }

    private func pruneIfEmpty() {
        let emptyTitle = note.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        let emptyBody = note.content.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        if emptyTitle && emptyBody {
            modelContext.delete(note)
        }
    }
}
