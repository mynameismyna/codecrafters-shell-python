import SwiftUI
import SwiftData

@main
struct NotbakApp: App {
    var body: some Scene {
        WindowGroup {
            ContentView()
        }
        .modelContainer(for: Note.self)
    }
}
