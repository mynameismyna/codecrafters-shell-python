import SwiftUI
import SwiftData

struct ContentView: View {
    @Environment(\.modelContext) private var modelContext
    @Query(sort: [
        SortDescriptor(\Note.isPinned, order: .reverse),
        SortDescriptor(\Note.updatedAt, order: .reverse)
    ]) private var notes: [Note]

    @State private var searchText = ""
    @State private var path = NavigationPath()
    @State private var stagedNotes: [UUID: Note] = [:]
    @State private var appear = false

    private var filteredNotes: [Note] {
        let query = searchText.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !query.isEmpty else { return notes }
        return notes.filter {
            $0.title.localizedCaseInsensitiveContains(query)
                || $0.content.localizedCaseInsensitiveContains(query)
        }
    }

    var body: some View {
        NavigationStack(path: $path) {
            ZStack {
                PaperBackground()
                    .ignoresSafeArea()

                Group {
                    if notes.isEmpty && searchText.isEmpty {
                        EmptyStateView(onCreate: createNote)
                            .opacity(appear ? 1 : 0)
                            .offset(y: appear ? 0 : 12)
                    } else {
                        notesList
                    }
                }
            }
            .navigationTitle("Notbak")
            .navigationBarTitleDisplayMode(.large)
            .searchable(text: $searchText, prompt: "Notlarda ara")
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button(action: createNote) {
                        Image(systemName: "square.and.pencil")
                            .font(.system(size: 17, weight: .semibold))
                            .foregroundStyle(AppTheme.accent)
                    }
                    .accessibilityLabel("Yeni not")
                }
            }
            .navigationDestination(for: UUID.self) { id in
                if let note = resolveNote(id: id) {
                    NoteEditorView(note: note)
                } else {
                    Text("Not bulunamadı")
                        .foregroundStyle(AppTheme.muted)
                }
            }
            .onAppear {
                withAnimation(.easeOut(duration: 0.55)) {
                    appear = true
                }
            }
        }
        .tint(AppTheme.accent)
        .sensoryFeedback(.impact(flexibility: .soft), trigger: path.count)
    }

    private var notesList: some View {
        List {
            if filteredNotes.isEmpty {
                ContentUnavailableView(
                    "Sonuç yok",
                    systemImage: "magnifyingglass",
                    description: Text("“\(searchText)” ile eşleşen not bulunamadı.")
                )
                .listRowBackground(Color.clear)
                .listRowSeparator(.hidden)
            } else {
                ForEach(filteredNotes) { note in
                    Button {
                        path.append(note.id)
                    } label: {
                        NoteRowView(note: note)
                    }
                    .buttonStyle(.plain)
                    .listRowInsets(EdgeInsets(top: 8, leading: 16, bottom: 8, trailing: 16))
                    .listRowBackground(Color.clear)
                    .listRowSeparator(.hidden)
                    .swipeActions(edge: .trailing, allowsFullSwipe: true) {
                        Button(role: .destructive) {
                            delete(note)
                        } label: {
                            Label("Sil", systemImage: "trash")
                        }
                    }
                    .swipeActions(edge: .leading) {
                        Button {
                            togglePin(note)
                        } label: {
                            Label(
                                note.isPinned ? "Sabiti kaldır" : "Sabitle",
                                systemImage: note.isPinned ? "pin.slash" : "pin"
                            )
                        }
                        .tint(AppTheme.pin)
                    }
                }
            }
        }
        .listStyle(.plain)
        .scrollContentBackground(.hidden)
        .opacity(appear ? 1 : 0)
        .animation(.easeOut(duration: 0.4), value: appear)
    }

    private func resolveNote(id: UUID) -> Note? {
        notes.first { $0.id == id } ?? stagedNotes[id]
    }

    private func createNote() {
        let note = Note()
        modelContext.insert(note)
        stagedNotes[note.id] = note
        path.append(note.id)
    }

    private func delete(_ note: Note) {
        stagedNotes.removeValue(forKey: note.id)
        modelContext.delete(note)
    }

    private func togglePin(_ note: Note) {
        note.isPinned.toggle()
        note.updatedAt = .now
    }
}

/// Kağıt hissi veren hafif gradyan arka plan.
private struct PaperBackground: View {
    var body: some View {
        LinearGradient(
            colors: [
                AppTheme.paper,
                Color(red: 0.90, green: 0.93, blue: 0.92),
                AppTheme.paper
            ],
            startPoint: .topLeading,
            endPoint: .bottomTrailing
        )
        .overlay {
            GeometryReader { geo in
                Canvas { context, size in
                    for i in stride(from: 0, to: Int(size.height), by: 28) {
                        var path = Path()
                        path.move(to: CGPoint(x: 0, y: CGFloat(i)))
                        path.addLine(to: CGPoint(x: size.width, y: CGFloat(i)))
                        context.stroke(
                            path,
                            with: .color(AppTheme.ink.opacity(0.03)),
                            lineWidth: 1
                        )
                    }
                }
                .frame(width: geo.size.width, height: geo.size.height)
            }
            .allowsHitTesting(false)
        }
    }
}

#Preview {
    ContentView()
        .modelContainer(for: Note.self, inMemory: true)
}
