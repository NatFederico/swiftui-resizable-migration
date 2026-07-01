---
name: swiftui-resizable-migration
description: Migrates SwiftUI (and SwiftUI+UIKit) apps to work correctly as resizable windows, per the WWDC26 changes where iPhone apps become resizable in iPhone Mirroring on Mac and when running as iPhone-only apps on iPad. Use whenever the user wants to "make my app resizable," "support iPhone Mirroring," "fix my app for iPad windowing," mentions toolbar/layout breaking when resized, references iOS 27 / Xcode 27 resizability, or has SwiftUI code to check that touches horizontalSizeClass, userInterfaceIdiom, UIScreen.main, windowResizability, or toolbar overflow. Also trigger proactively when reviewing/writing layout code using idiom, UIScreen.main/bounds, or size classes as a width proxy — exactly what WWDC26 broke, often before the user realizes it. This is a code-migration/audit skill, not a reference lookup — a standalone conceptual question like "difference between size class and idiom" doesn't need it unless there's actual code involved.
---

# Migrating a SwiftUI app to be resizable (WWDC26 / iOS 27)

## The mental model shift

Before iOS 27, an iPhone app could assume it owned a fixed canvas shaped like the physical screen. Starting with WWDC26, that assumption is gone: when an iPhone app runs through iPhone Mirroring on a Mac, or as an iPhone-only app on iPad, its window can be freely resized by the person using it. Rebuilding against the new SDK opts an app into this automatically — there's no flag to turn it off, so any app that reads its window's shape to make layout decisions needs to be re-checked.

The important distinction Apple is drawing is between **host semantics** (what kind of device/idiom you're told you're running under) and **available space** (how many points you actually have to lay out in right now). Several APIs that used to conflate these two things no longer do:

- **`userInterfaceIdiom` / `UIDevice.current.userInterfaceIdiom`** describes what the app *thinks* it is (phone vs. pad), not how much room it has. An iPhone app mirrored to a Mac or running on iPad still reports the phone idiom, even though its window may be wider than plenty of "regular" iPad layouts.
- **`UIScreen.main` and screen bounds** describe the physical display, not the app's window. In a resizable, multi-window world this was already shaky; now it's just wrong. Use the effective geometry of the window scene, or the actual size handed to a view (`GeometryReader`, `containerRelativeFrame`, `onGeometryChange`), instead.
- **`horizontalSizeClass` / `verticalSizeClass`** are still meaningful, but only as a *coarse, optional* trait — good for asking "should the system give me a sidebar/tab bar here?", bad for asking "am I at least 500pt wide?". An iPhone host can stay `.compact` even after the window is stretched wide, because size class expresses trait-environment semantics, not a continuous width sensor. Treat any code that branches on size class to pick pixel-level layout as suspect; it should branch on measured geometry instead, and reserve size class for the system-container questions it's actually good at.
- **Orientation** is now closer to a preference than a guarantee. A resizable window can change aspect ratio while the system still reports portrait, so don't gate layout on orientation when you really mean aspect ratio or width.

Keep this framing in your head while you work: **you're not making the app "support a new device," you're removing code that assumed it knew its own shape.** That's why a grep-first audit works so well here — the anti-patterns are a small, recognizable set of APIs.

## Workflow

### 1. Audit the codebase

Run the bundled scanner over the project (or the specific target the user points you at):

```bash
python3 scripts/audit_resizability.py <path-to-swift-sources>
```

It walks `.swift` files (and `Info.plist`) and reports every hit for the known anti-patterns — idiom checks, screen-bounds reads, size-class-as-width-proxy patterns, crowded toolbars with no adaptive APIs, and the deprecated `UIRequiresFullScreen` key — with file, line, matched code, and which fix pattern below applies. Treat this as your worklist, not a black box: read the surrounding code for every hit before touching it, because not every idiom or size-class read is wrong (e.g., choosing between a Tab Bar and a Sidebar presentation based on size class is exactly the kind of system-container decision size class is *for*). The script flags candidates; you decide.

For a small file the user hands you directly, it's fine to just read it and reason about the same patterns by hand instead of invoking the script.

### 2. Fix each finding

Work through the report and apply the matching fix from the table below. Prefer editing in place over rewriting whole files — most of these are surgical changes.

| Anti-pattern found | Why it breaks now | Fix |
|---|---|---|
| `UIDevice.current.userInterfaceIdiom == .phone` (or `.pad`) driving a layout choice | Idiom is host semantics, not shape. A resizable iPhone window can be wider than a "regular" iPad window. | Base the decision on measured geometry (`GeometryReader`, `containerRelativeFrame`, or `onGeometryChange(for:)`) or, for system-container questions only, on size class. |
| `UIScreen.main.bounds` / `UIScreen.main` used for sizing | Describes the physical display, not the app's window — never reliable for a resizable, possibly-mirrored window. | Read the window scene's effective geometry, or a view's actual size via `GeometryReader`/`onGeometryChange`. On the UIKit side, use `windowScene(_:didUpdateEffectiveGeometry:)`. |
| `horizontalSizeClass`/`verticalSizeClass` compared against a threshold to decide a *pixel-level* layout breakpoint (e.g. "switch to two columns above X") | Size class is coarse and can stay `.compact` on a stretched iPhone host. It's a trait signal, not a width sensor. | Measure the actual available width with `GeometryReader`/`ViewThatFits`/`containerRelativeFrame` and branch on that. Keep size class only for questions like "should the system offer a sidebar" where it's the right tool. |
| A `.toolbar { ... }` with many items and no `visibilityPriority`, `ToolbarOverflowMenu`, or pinned placement | Every item is treated as equally important, so the system decides what disappears first — often not what the product actually wants. | Group related primary actions in `ToolbarItemGroup` and mark the ones that must survive with `.visibilityPriority(.high)`; move low-frequency or destructive actions into `ToolbarOverflowMenu` on purpose; reserve `ToolbarItem(placement: .topBarPinnedTrailing)` for the one or two actions that must always stay visible (e.g. Share). See `references/toolbar-patterns.md` for a full before/after. |
| A view with custom "chrome" (status chips, custom titlebars, etc.) that doesn't dim/change when the window loses focus | System toolbar items handle the active/inactive window look for you automatically; custom content doesn't get this for free. | Read `@Environment(\.appearsActive)` and adjust opacity/styling for custom toolbar or chrome content. |
| `UIRequiresFullScreen` set in `Info.plist` | Deprecated; the system will ignore it going forward, and it signals the app still assumes it owns a fixed canvas. | Remove it and verify the layout actually adapts instead of relying on being locked full-screen (see Apple TN3192). |
| No stated window-size preference for a document/utility-style scene that clearly needs a minimum usable size | Without a preference, the system may let the window shrink below where the UI still works. | Express a preference, don't try to force a fixed size: `windowResizability(_:)` plus a content minimum size in SwiftUI, or `UISceneSizeRestrictions` on the UIKit side. Use `prefersInterfaceOrientationLocked` only for genuine orientation-locked content (e.g. a game), not as a layout crutch. |

For a scene that genuinely needs a usable minimum (a document editor, an inspector-heavy utility window), express it as a preference rather than reaching for a full-screen lock:

```swift
WindowGroup {
    ContentView()
}
.windowResizability(.contentSize)
// or, to allow resizing but not below a usable minimum:
.windowResizability(.contentMinSize)
```

On the UIKit side, the equivalent is `UISceneSizeRestrictions` on the scene's `sizeRestrictions`. Either way, this is a preference the system can still override, not a guarantee — don't treat it as a substitute for actually testing the small end of the size range.

For toolbar-heavy screens, read `references/toolbar-patterns.md` before editing — it walks through turning a flat list of toolbar buttons into an explicit priority hierarchy (which items are primary, which are overflow-on-purpose, which is pinned), which is almost always the real fix rather than just sprinkling on one modifier.

### 3. Report what you changed and what you couldn't verify

Since this environment can't run Xcode or an iOS Simulator, you can't visually confirm the resized layout looks right — say so plainly rather than implying you tested it. Summarize, per file: what anti-pattern was found, what you changed it to, and why. Flag anything you deliberately left alone (e.g. a size-class check that's actually a legitimate system-container decision) so the user isn't surprised by an "incomplete" audit.

End with concrete next steps for the user to verify on their own machine, since this is where the real check happens:
- Open the changed views in Xcode 27's Live Preview and use the resize handles to drag through a range of widths, including narrow-portrait-iPhone and wide-iPhone-on-iPad-style widths.
- Check the same views in the resizable iOS Simulator / Device Hub.
- Re-test with Dynamic Type turned up, VoiceOver on, and (if relevant) search active — adaptive toolbars interact with all three.

## Notes on API availability

The APIs referenced here (`visibilityPriority`, `ToolbarOverflowMenu`, `.topBarPinnedTrailing`, `toolbarMinimizeBehavior`, `appearsActive`) follow the WWDC26/Xcode 27 beta shape. Availability annotations and exact behavior can shift between betas, so when you add a usage, gate it with the iOS/iPadOS 27 availability the user's other code already assumes, and mention in your summary that they should double check against their installed SDK before shipping — don't present these as guaranteed-stable APIs.
