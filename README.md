# swiftui-resizable-migration

An agent skill that migrates SwiftUI (and SwiftUI+UIKit) code to work correctly under the WWDC26 change where iPhone apps become resizable — via iPhone Mirroring on Mac, and when running as iPhone-only apps in a resizable window on iPad.

It teaches a coding agent to:

- Recognize the anti-patterns that WWDC26 broke: `userInterfaceIdiom`/`UIDevice.current.userInterfaceIdiom` used for layout, `UIScreen.main`/screen bounds used for sizing, size classes used as a pixel-width proxy instead of a system-container signal, crowded toolbars with no adaptive priority, and the deprecated `UIRequiresFullScreen` Info.plist key.
- Tell those apart from *legitimate* uses of the same APIs (e.g. `horizontalSizeClass` choosing between a sidebar and a tab bar is exactly what size class is for, and shouldn't be "fixed" away).
- Apply the new toolbar APIs (`visibilityPriority`, `ToolbarOverflowMenu`, `topBarPinnedTrailing`, `toolbarMinimizeBehavior`) with an explicit command hierarchy instead of a flat button list.
- Report what changed, what was deliberately left alone, and what still needs to be verified by hand (Xcode 27 Live Preview / the resizable Simulator — this skill can't visually test a resize).

It ships with a static analysis script (`scripts/audit_resizability.py`) that finds candidate issues across a Swift codebase, and a detailed toolbar migration guide (`references/toolbar-patterns.md`).

The skill is written in the [SKILL.md](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills) format — a plain-text file with YAML frontmatter plus optional bundled scripts/references. This format is a cross-agent standard: the same folder works, unmodified, in both Claude and OpenAI's Codex CLI.

## Repo layout

```
.claude-plugin/plugin.json         # Claude Code plugin manifest (marketplace metadata)
skills/swiftui-resizable-migration/
├── SKILL.md                       # the skill itself
├── scripts/audit_resizability.py  # static-analysis finder (no auto-fix)
├── references/toolbar-patterns.md # detailed toolbar before/after guide
└── evals/                         # test prompts + sample fixture files used to validate the skill
swiftui-resizable-migration.skill  # pre-packaged zip for Claude's "Save skill" upload flow
```

## Installing in Claude

**Claude.ai / Cowork:** upload `swiftui-resizable-migration.skill` from this repo — Settings → Capabilities → Skills → Upload, or drop it into a chat that offers a "Save skill" button.

**Claude Code — as a plugin:**

```
/plugin marketplace add NatFederico/swiftui-resizable-migration
/plugin install swiftui-resizable-migration@swiftui-resizable-migration
```

**Claude Code — manual copy:** copy the folder into your skills directory:

```bash
# personal (available in every project)
cp -r skills/swiftui-resizable-migration ~/.claude/skills/

# project-scoped (checked into a specific repo, shared with your team)
cp -r skills/swiftui-resizable-migration <your-project>/.claude/skills/
```

## Installing in OpenAI Codex CLI

Codex CLI discovers any directory containing a `SKILL.md` under its skills paths — no conversion needed:

```bash
# personal
mkdir -p ~/.codex/skills
cp -r skills/swiftui-resizable-migration ~/.codex/skills/

# project-scoped
mkdir -p <your-project>/.codex/skills
cp -r skills/swiftui-resizable-migration <your-project>/.codex/skills/
```

Start a new Codex session afterward so it re-scans the skills directory.

## Trying it out

Point either agent at a SwiftUI file or project and ask something like:

> "I just watched the WWDC26 SwiftUI session — can you check `PhotoEditorView.swift` for anything that'll break now that iPhone apps can be resized?"

See `skills/swiftui-resizable-migration/evals/` for the fixture files and prompts used to build and test this skill, including a case specifically checking that the skill doesn't over-fix legitimate size-class usage.

## Status

Based on Apple's WWDC26 "What's new in SwiftUI" session and companion coverage of the resizable-window changes. The referenced APIs (`visibilityPriority`, `ToolbarOverflowMenu`, `topBarPinnedTrailing`, `toolbarMinimizeBehavior`) track the Xcode 27 beta shape — double check exact availability against your installed SDK before shipping.
