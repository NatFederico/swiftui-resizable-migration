# Toolbar patterns for resizable windows

A toolbar that looks fine on a fixed iPhone screen tends to get weird once the window can be any width: the system has to decide what to hide, and it doesn't know your product's priorities unless you tell it. The fix is almost never "one modifier" — it's writing the command hierarchy down explicitly.

## The question to ask

Don't ask "how do I keep every toolbar item visible?" Ask: which commands must stay visible, which should adapt, and which belong in overflow *on purpose*? A flat `ToolbarItemGroup` full of buttons answers none of those questions, so the system falls back to guessing.

## Before: a flat, equally-weighted toolbar

```swift
.toolbar {
    ToolbarItemGroup(placement: .topBarTrailing) {
        Button("Undo", systemImage: "arrow.uturn.backward") { document.undo() }
        Button("Redo", systemImage: "arrow.uturn.forward") { document.redo() }
        Button("Crop", systemImage: "crop") { document.selectedTool = .crop }
        Button("Filters", systemImage: "camera.filters") { document.selectedTool = .filters }
        Button("Replace", systemImage: "photo.on.rectangle") { document.replacePhoto() }
        Button("Export", systemImage: "square.and.arrow.down") { document.exportImage() }
        Button("Share", systemImage: "square.and.arrow.up") { document.share() }
        Button("Clear", systemImage: "trash", role: .destructive) { isShowingClearConfirmation = true }
    }
}
```

Two problems: every command is treated as equally important, so if space gets tight the system may hide something the product actually needs front-and-center; and overflow happens *accidentally* — a command ends up hidden because the toolbar ran out of room, not because anyone decided it belonged there.

## Step 1: Write down the hierarchy as product behavior, before touching code

For example:
1. Undo/Redo should almost always stay visible — they're a pair, group them.
2. Share is the one action that must always be reachable — pin it.
3. Crop/Filters/Adjust are useful but can wait for more room.
4. Replace, Export, and the destructive Clear action are fine one tap deeper — put them in overflow on purpose.

## Step 2: Group and prioritize the must-stay items

```swift
var undoRedoItems: some ToolbarContent {
    ToolbarItemGroup(placement: .topBarLeading) {
        Button("Undo", systemImage: "arrow.uturn.backward") { document.undo() }
            .disabled(!document.canUndo)
        Button("Redo", systemImage: "arrow.uturn.forward") { document.redo() }
            .disabled(!document.canRedo)
    }
    .visibilityPriority(.high)
}
```

`visibilityPriority` doesn't pin the group — SwiftUI can still adapt it away under extreme constraints — it just means lower-priority items move into overflow first. Default priority is `.automatic`.

## Step 3: Move secondary/destructive commands into overflow deliberately

```swift
var overflowItems: some ToolbarContent {
    ToolbarOverflowMenu {
        Button("Replace Photo", systemImage: "photo.on.rectangle") { document.replacePhoto() }
        Button("Export Image", systemImage: "square.and.arrow.down") { document.exportImage() }
        Divider()
        Button("Clear Edits", systemImage: "trash", role: .destructive) { isShowingClearConfirmation = true }
    }
}
```

This isn't just about saving space — it keeps destructive actions out of accidental-tap range next to Undo/Redo.

## Step 4: Pin the one action that must never disappear

```swift
var shareItem: some ToolbarContent {
    ToolbarItem(placement: .topBarPinnedTrailing) {
        Button("Share", systemImage: "square.and.arrow.up") { document.share() }
            .disabled(!document.canShare)
    }
}
```

Reserve pinned trailing placement for one or two commands. If everything is pinned, nothing is. Note that pinned items can still move into overflow when search is active and space is short — test that combination explicitly.

## Step 5: Use size classes only for the broad "is there room for optional tools" call — not exact widths

```swift
@Environment(\.horizontalSizeClass) private var horizontalSizeClass
@Environment(\.verticalSizeClass) private var verticalSizeClass

private var hasRoomForEditingTools: Bool {
    horizontalSizeClass == .regular || verticalSizeClass == .compact
}
```

This replaces `UIDevice.current.userInterfaceIdiom == .phone` checks, which answer the wrong question — a resizable iPhone window doesn't map cleanly to the old "phone screen" mental model. Size classes are intentionally coarse and can report `nil`; pick an explicit fallback, and if you need an exact width (not just "is there room"), measure geometry directly instead.

## Step 6: Dim custom toolbar content when the window is inactive

System toolbar items already do this; custom content (status chips, etc.) needs to opt in:

```swift
@Environment(\.appearsActive) private var appearsActive

ToolbarItem(placement: .principal) {
    Text(document.isEdited ? "Edited" : "Saved")
        .opacity(appearsActive ? 1 : 0.45)
}
```

Keep custom principal-area content small — a status chip is fine, a whole dashboard there becomes its own resizability problem.

## Step 7 (optional): Let the toolbar minimize on scroll when vertical space matters more

For a screen where scrolling through content (an inspector, a filmstrip, a comment thread) is the primary workflow:

```swift
.toolbarMinimizeBehavior(.onScrollDown, for: .navigationBar)
```

Only reach for this when hiding the bar actually helps the scroll workflow — if people need a toolbar command every few seconds, a bar that keeps ducking away will feel like it's dodging them.

## Production checklist

1. List every command; mark it primary, secondary, overflow, or destructive.
2. Group related primary commands with `ToolbarItemGroup`.
3. Apply `.visibilityPriority(.high)` to the group that must survive tight widths.
4. Move low-frequency commands into `ToolbarOverflowMenu` — don't let the system decide by accident.
5. Reserve `.topBarPinnedTrailing` for the one trailing action that truly needs it.
6. Replace idiom checks with size-class-for-broad-decisions or geometry-for-exact-decisions.
7. Add `@Environment(\.appearsActive)` handling for any custom toolbar/chrome content.
8. Add `.toolbarMinimizeBehavior` only where scrolling is the primary workflow.
9. Tell the user to resize-test in Xcode 27 Live Preview and the resizable Simulator — this skill can't do that for them.
