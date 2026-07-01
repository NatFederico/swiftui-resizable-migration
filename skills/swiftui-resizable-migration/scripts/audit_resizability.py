#!/usr/bin/env python3
"""
audit_resizability.py

Scans a directory of Swift source (and Info.plist files) for the patterns that
break under WWDC26/iOS 27 resizable windows (iPhone Mirroring on Mac, iPhone-only
apps running resizably on iPad). This is a *finder*, not an auto-fixer: it flags
candidates with file/line/context so a human (or the calling agent) can judge
whether each hit is actually a problem before editing anything.

Usage:
    python3 audit_resizability.py <path> [--json]

<path> can be a single file or a directory (scanned recursively).
"""

import argparse
import json
import re
import sys
from pathlib import Path

# Each pattern: (id, regex, category, why, fix_hint)
PATTERNS = [
    (
        "idiom-check",
        re.compile(r"userInterfaceIdiom|UI_USER_INTERFACE_IDIOM"),
        "userInterfaceIdiom used",
        "Idiom describes host semantics (phone vs. pad), not window shape. A resizable "
        "iPhone window can be wider than a 'regular' iPad window.",
        "Base the decision on measured geometry, or on size class if it's genuinely a "
        "system-container question (e.g. sidebar vs. tab bar).",
    ),
    (
        "screen-bounds",
        re.compile(r"UIScreen\.main"),
        "UIScreen.main used",
        "Describes the physical display, not the app's window. Unreliable for a "
        "resizable, possibly-mirrored window.",
        "Use GeometryReader / onGeometryChange(for:) for a view's actual size, or the "
        "window scene's effective geometry (windowScene(_:didUpdateEffectiveGeometry:)) "
        "on the UIKit side.",
    ),
    (
        "requires-full-screen",
        re.compile(r"UIRequiresFullScreen"),
        "UIRequiresFullScreen in Info.plist",
        "Deprecated; the system ignores it going forward and it signals the app still "
        "assumes a fixed canvas (see Apple TN3192).",
        "Remove the key and verify the layout actually adapts instead of relying on "
        "being locked full-screen.",
    ),
]

# Crowded-toolbar heuristic is handled separately since it needs to look at a
# whole `.toolbar { ... }` block rather than a single line.
TOOLBAR_OPEN = re.compile(r"\.toolbar\s*\{")
BUTTON_LINE = re.compile(r"\bButton\s*\(")
ADAPTIVE_APIS = re.compile(
    r"visibilityPriority|ToolbarOverflowMenu|topBarPinnedTrailing|toolbarMinimizeBehavior"
)

# Size-class usage is also handled separately, because a plain regex on the
# literal property name (`horizontalSizeClass == .regular`) misses the very
# common case where a project aliases it to a shorter local name, e.g.:
#     @Environment(\.horizontalSizeClass) private var hSizeClass
# So: first find every declared alias for horizontalSizeClass/verticalSizeClass
# in the file, then look for comparisons against any of those aliases (plus
# the canonical property names themselves, in case they're read some other
# way, e.g. via an EnvironmentValues instance).
SIZE_CLASS_ALIAS_DECL = re.compile(
    r"@Environment\(\\\.(horizontalSizeClass|verticalSizeClass)\)\s*"
    r"(?:private\s+|fileprivate\s+|internal\s+)?var\s+(\w+)"
)


def find_size_class_aliases(text: str) -> dict:
    """Map each declared local name back to which size class it aliases."""
    aliases = {"horizontalSizeClass": "horizontalSizeClass", "verticalSizeClass": "verticalSizeClass"}
    for m in SIZE_CLASS_ALIAS_DECL.finditer(text):
        canonical, local_name = m.group(1), m.group(2)
        aliases[local_name] = canonical
    return aliases


def scan_size_class_usage(path: Path, text: str, findings: list):
    aliases = find_size_class_aliases(text)
    # Build one pattern that matches a comparison against any known alias,
    # longest names first so e.g. "hSizeClass2" doesn't get cut short by "hSizeClass".
    names = sorted(aliases.keys(), key=len, reverse=True)
    pattern = re.compile(
        r"\b(" + "|".join(re.escape(n) for n in names) + r")\s*(==|!=)\s*\.(compact|regular)\b"
    )
    for line_no, line in enumerate(text.splitlines(), start=1):
        m = pattern.search(line)
        if not m:
            continue
        local_name = m.group(1)
        canonical = aliases[local_name]
        alias_note = f" (aliases {canonical})" if local_name != canonical else ""
        findings.append(
            {
                "id": "size-class-threshold",
                "category": "size class compared for a layout branch",
                "file": str(path),
                "line": line_no,
                "match": line.strip() + alias_note,
                "why": (
                    "Size class is a coarse trait signal, not a width sensor. An "
                    "iPhone host can stay .compact even after the window is "
                    "stretched wide."
                ),
                "fix_hint": (
                    "If this is picking a system-container presentation (sidebar "
                    "vs tab bar, column count offered by NavigationSplitView) it "
                    "may be fine as-is -- read the surrounding code. If it's "
                    "approximating a pixel-level breakpoint, measure geometry "
                    "directly instead."
                ),
            }
        )


def find_matching_brace(text: str, open_idx: int) -> int:
    """Given the index of an opening '{', return the index of its matching '}'."""
    depth = 0
    for i in range(open_idx, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return i
    return len(text) - 1


def scan_toolbars(path: Path, text: str, findings: list):
    for m in TOOLBAR_OPEN.finditer(text):
        open_idx = m.end() - 1
        close_idx = find_matching_brace(text, open_idx)
        block = text[open_idx : close_idx + 1]
        button_count = len(BUTTON_LINE.findall(block))
        has_adaptive_api = bool(ADAPTIVE_APIS.search(block))
        if button_count >= 5 and not has_adaptive_api:
            line_no = text.count("\n", 0, m.start()) + 1
            findings.append(
                {
                    "id": "crowded-toolbar",
                    "category": "toolbar with many items and no adaptive API",
                    "file": str(path),
                    "line": line_no,
                    "match": f"{button_count} Button(...) calls inside this .toolbar block",
                    "why": (
                        "Every item is treated as equally important, so the system "
                        "decides what disappears first when space is tight."
                    ),
                    "fix_hint": (
                        "Group primary actions with ToolbarItemGroup + "
                        ".visibilityPriority(.high); move low-frequency/destructive "
                        "actions into ToolbarOverflowMenu; reserve "
                        ".topBarPinnedTrailing for the one action that must always "
                        "show. See references/toolbar-patterns.md."
                    ),
                }
            )


def scan_file(path: Path, findings: list):
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return

    for line_no, line in enumerate(text.splitlines(), start=1):
        for pid, pattern, category, why, fix_hint in PATTERNS:
            if pid == "requires-full-screen" and path.suffix != ".plist":
                continue
            if pid != "requires-full-screen" and path.suffix != ".swift":
                continue
            if pattern.search(line):
                findings.append(
                    {
                        "id": pid,
                        "category": category,
                        "file": str(path),
                        "line": line_no,
                        "match": line.strip(),
                        "why": why,
                        "fix_hint": fix_hint,
                    }
                )

    if path.suffix == ".swift":
        scan_toolbars(path, text, findings)
        scan_size_class_usage(path, text, findings)


def collect_files(root: Path):
    if root.is_file():
        yield root
        return
    for ext in ("*.swift", "*.plist"):
        yield from root.rglob(ext)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="File or directory to scan")
    parser.add_argument(
        "--json", action="store_true", help="Emit machine-readable JSON instead of text"
    )
    args = parser.parse_args()

    root = Path(args.path)
    if not root.exists():
        print(f"error: path does not exist: {root}", file=sys.stderr)
        sys.exit(1)

    findings = []
    for f in collect_files(root):
        scan_file(f, findings)

    findings.sort(key=lambda f: (f["file"], f["line"]))

    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
        return

    if not findings:
        print("No resizability anti-patterns found by the static scan.")
        print(
            "(This only catches known patterns -- still worth a manual pass over "
            "layout code that reads geometry, orientation, or idiom.)"
        )
        return

    print(f"Found {len(findings)} potential resizability issue(s):\n")
    for f in findings:
        print(f"[{f['id']}] {f['file']}:{f['line']}")
        print(f"    match : {f['match']}")
        print(f"    why   : {f['why']}")
        print(f"    fix   : {f['fix_hint']}")
        print()


if __name__ == "__main__":
    main()
