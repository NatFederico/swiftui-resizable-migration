# swiftui-resizable-migration

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![GitHub Stars](https://img.shields.io/github/stars/NatFederico/swiftui-resizable-migration?style=flat)](https://github.com/NatFederico/swiftui-resizable-migration/stargazers)

> **Beta warning:** This skill targets the WWDC26 / iOS 27 resizable-window changes to SwiftUI and UIKit. The referenced APIs (`visibilityPriority`, `ToolbarOverflowMenu`, `topBarPinnedTrailing`, `toolbarMinimizeBehavior`) track the Xcode 27 beta shape — availability and exact behavior can shift between betas, so double-check against your installed SDK before shipping.

An agent skill that migrates SwiftUI (and SwiftUI+UIKit) code to work correctly under the WWDC26 change where iPhone apps become resizable — via iPhone Mirroring on Mac, and when running as iPhone-only apps in a resizable window on iPad.

This repository gives your AI agent an actionable audit-and-fix workflow: a static-analysis script that finds candidate anti-patterns across a Swift codebase, and a detailed toolbar migration guide for turning a flat button list into an explicit adaptive priority hierarchy.

## Who this is for
- iOS/iPadOS developers rebuilding against the iOS 27 / Xcode 27 SDK who need existing SwiftUI code re-checked for resizable-window assumptions.
- Teams supporting iPhone Mirroring on Mac, or iPhone-only apps running in a resizable window on iPad.
- Engineers untangling `userInterfaceIdiom`, `UIScreen.main`, and size-class code that conflated "what device am I" with "how much space do I have."
- Anyone auditing a SwiftUI toolbar for the new adaptive priority APIs (`visibilityPriority`, `ToolbarOverflowMenu`, `toolbarMinimizeBehavior`).

## How to Use This Skill

### Option A: Using skills.sh
Install this skill with a single command via the Agent Skills CLI:

```bash
npx skills add https://github.com/NatFederico/swiftui-resizable-migration --skill swiftui-resizable-migration
```

Then prompt your AI agent (e.g., Claude, Cursor, or Codex):
> *"I just watched the WWDC26 SwiftUI session — can you check `PhotoEditorView.swift` for anything that'll break now that iPhone apps can be resized?"*

### Option B: Claude Code Plugin

To install this skill for your personal use in Claude Code:

1. Add the marketplace:
```bash
/plugin marketplace add NatFederico/swiftui-resizable-migration
```

2. Install the skill:
```bash
/plugin install swiftui-resizable-migration@swiftui-resizable-migration
```

#### Project Configuration (For Teams)
To automatically provide this skill to everyone working in a repository, configure your project's `.claude/settings.json`:

```json
{
  "enabledPlugins": {
    "swiftui-resizable-migration@swiftui-resizable-migration": true
  },
  "extraKnownMarketplaces": {
    "swiftui-resizable-migration": {
      "source": {
        "source": "github",
        "repo": "NatFederico/swiftui-resizable-migration"
      }
    }
  }
}
```

### Option C: Manual Install (Claude Code / Codex / OpenAI-compatible tools)
1. **Clone** this repository.
2. **Copy or symlink** the `skills/swiftui-resizable-migration/` folder into your tool's designated skills directory:
```bash
# Claude Code, personal (available in every project)
cp -r skills/swiftui-resizable-migration ~/.claude/skills/

# Claude Code, project-scoped (checked into a specific repo, shared with your team)
cp -r skills/swiftui-resizable-migration <your-project>/.claude/skills/

# Codex CLI
cp -r skills/swiftui-resizable-migration "$CODEX_HOME/skills/swiftui-resizable-migration"
```
3. **Use your AI tool** as usual — Codex discovers any directory containing a `SKILL.md` under its skills paths (start a new session afterward so it re-scans), and Claude Code picks it up automatically.

### Option D: Claude.ai / Cowork
Upload `swiftui-resizable-migration.skill` from this repo — Settings → Capabilities → Skills → Upload, or drop it into a chat that offers a "Save skill" button.

**How to verify it's working**:
Your agent should first run (or reason through) the anti-pattern audit before editing anything, distinguish legitimate size-class usage (e.g. picking a sidebar vs. a tab bar) from pixel-width proxies that need fixing, apply the new toolbar priority APIs instead of ad hoc tweaks, and end its report with concrete next steps for you to verify by hand in Xcode 27's Live Preview or the resizable Simulator — as defined in the `SKILL.md` workflow.

## What's Inside

This skill covers the WWDC26 resizable-window surface area of SwiftUI and UIKit. Because the toolbar reference loads on demand, your agent gets targeted, context-efficient guidance exactly when it needs it.

- **The Mental Model Shift** — Why `userInterfaceIdiom`, `UIScreen.main`, size classes, and orientation no longer mean what they used to once a window can be freely resized.
- **Anti-Pattern Audit** — A static-analysis pass (`scripts/audit_resizability.py`) that flags idiom checks, screen-bounds reads, size-class-as-width-proxy patterns, crowded toolbars with no adaptive APIs, and the deprecated `UIRequiresFullScreen` key.
- **Fix Patterns** — A worked table mapping each anti-pattern to its fix: `GeometryReader`/`containerRelativeFrame`/`onGeometryChange` for measured geometry, `windowResizability` for minimum-size preferences, and `@Environment(\.appearsActive)` for custom chrome that should dim on window-inactive.
- **Toolbar Migration** — Turning a flat list of toolbar buttons into an explicit priority hierarchy with `visibilityPriority`, `ToolbarOverflowMenu`, and `topBarPinnedTrailing` (`references/toolbar-patterns.md`).
- **Legitimate-Use Guardrails** — Explicit guidance so the skill doesn't "fix" size-class code that's correctly being used for system-container decisions.
- **Reporting Discipline** — The skill can't run Xcode or a Simulator, so it's instructed to report what it changed, what it deliberately left alone, and what still needs manual verification, rather than implying it tested a resize.

## Skill Structure

```text
skills/swiftui-resizable-migration/
  SKILL.md                          - the skill itself: mental model, audit workflow, fix table
  scripts/
    audit_resizability.py           - static-analysis finder (no auto-fix)
  references/
    toolbar-patterns.md             - detailed toolbar before/after migration guide
  evals/
    evals.json                      - eval prompts used to validate the skill
    trigger-eval.json               - trigger/non-trigger cases for the skill description
    files/                          - sample fixture files (incl. a legitimate size-class case)
```

## Acknowledgments & Legal Disclaimer

This is an independent project and is not affiliated with, sponsored by, authorized by, or otherwise endorsed by Apple Inc. The technical guidance encoded in this skill is compiled for informational and educational purposes only, based on Apple's WWDC26 "What's New in SwiftUI" session and publicly available companion coverage of the resizable-window changes.

Apple, iOS, iPadOS, macOS, Xcode, and SwiftUI are trademarks of Apple Inc., registered in the U.S. and other countries.

## License

This skill is open-source and available under the MIT License. See the [LICENSE](LICENSE) file for more information.
