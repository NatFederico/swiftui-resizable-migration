import SwiftUI

/// Top-level navigation container. On regular-width environments we show a
/// persistent sidebar; on compact-width environments we fall back to a tab bar.
/// This is a deliberate, system-container-style decision -- exactly the kind of
/// thing size classes are meant for -- so it should NOT be "fixed" away.
struct NavAdaptiveView: View {
    @Environment(\.horizontalSizeClass) private var horizontalSizeClass
    @State private var selectedTab: AppTab = .home

    var body: some View {
        if horizontalSizeClass == .regular {
            NavigationSplitView {
                SidebarView(selection: $selectedTab)
            } detail: {
                DetailView(tab: selectedTab)
            }
        } else {
            TabView(selection: $selectedTab) {
                ForEach(AppTab.allCases) { tab in
                    DetailView(tab: tab)
                        .tabItem { Label(tab.title, systemImage: tab.icon) }
                        .tag(tab)
                }
            }
        }
    }
}

/// Separately, this helper was written assuming it could measure the phone's
/// physical screen to lay out a fixed-height header. This one IS a real bug.
struct DetailView: View {
    let tab: AppTab

    var body: some View {
        let headerHeight = UIScreen.main.bounds.height * 0.15
        VStack {
            Color.accentColor.frame(height: headerHeight)
            Text(tab.title)
            Spacer()
        }
    }
}

struct SidebarView: View {
    @Binding var selection: AppTab
    var body: some View {
        List(AppTab.allCases, selection: $selection) { tab in
            Label(tab.title, systemImage: tab.icon).tag(tab)
        }
    }
}

enum AppTab: String, CaseIterable, Identifiable {
    case home, library, settings
    var id: String { rawValue }
    var title: String { rawValue.capitalized }
    var icon: String {
        switch self {
        case .home: return "house"
        case .library: return "books.vertical"
        case .settings: return "gear"
        }
    }
}
