import SwiftUI

struct PhotoEditorView: View {
    @State private var document = PhotoDocument.preview
    @State private var isShowingClearConfirmation = false

    var body: some View {
        NavigationStack {
            content
                .navigationTitle(document.title)
                .toolbar {
                    ToolbarItemGroup(placement: .topBarTrailing) {
                        Button("Undo", systemImage: "arrow.uturn.backward") {
                            document.undo()
                        }
                        .disabled(!document.canUndo)

                        Button("Redo", systemImage: "arrow.uturn.forward") {
                            document.redo()
                        }
                        .disabled(!document.canRedo)

                        Button("Crop", systemImage: "crop") {
                            document.selectedTool = .crop
                        }

                        Button("Filters", systemImage: "camera.filters") {
                            document.selectedTool = .filters
                        }

                        Button("Replace", systemImage: "photo.on.rectangle") {
                            document.replacePhoto()
                        }

                        Button("Export", systemImage: "square.and.arrow.down") {
                            document.exportImage()
                        }

                        Button("Share", systemImage: "square.and.arrow.up") {
                            document.share()
                        }

                        Button("Clear", systemImage: "trash", role: .destructive) {
                            isShowingClearConfirmation = true
                        }
                    }
                }
                .confirmationDialog("Clear all edits?", isPresented: $isShowingClearConfirmation) {
                    Button("Clear Edits", role: .destructive) {
                        document.clearEdits()
                    }
                }
        }
    }

    @ViewBuilder
    private var content: some View {
        // We used to just hardcode the canvas to fill the phone screen.
        let screenWidth = UIScreen.main.bounds.width
        let isCompactPhone = UIDevice.current.userInterfaceIdiom == .phone

        PhotoCanvas(document: document)
            .frame(width: isCompactPhone ? screenWidth : screenWidth * 0.8)
    }
}
