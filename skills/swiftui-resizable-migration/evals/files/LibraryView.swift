import SwiftUI

struct LibraryView: View {
    @State private var albums: [Album] = Album.samples
    @State private var selectedAlbum: Album?

    var body: some View {
        Group {
            if UIDevice.current.userInterfaceIdiom == .pad {
                NavigationSplitView {
                    List(albums, selection: $selectedAlbum) { album in
                        Text(album.title).tag(album)
                    }
                } detail: {
                    if let selectedAlbum {
                        AlbumDetailView(album: selectedAlbum)
                    } else {
                        Text("Select an album")
                    }
                }
            } else {
                NavigationStack {
                    List(albums) { album in
                        NavigationLink(album.title, value: album)
                    }
                    .navigationDestination(for: Album.self) { album in
                        AlbumDetailView(album: album)
                    }
                }
            }
        }
    }
}

struct AlbumDetailView: View {
    let album: Album

    var body: some View {
        VStack {
            let bounds = UIScreen.main.bounds
            Text(album.title)
            Text("Available width: \(Int(bounds.width))")
        }
        .padding()
    }
}
