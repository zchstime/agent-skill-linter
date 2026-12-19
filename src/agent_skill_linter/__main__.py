import argparse, json, re
from pathlib import Path

RULES = [
    ("error", "missing-title", lambda p, t: not re.search(r"^#\s+\S", t, re.M), "Add a level-one title."),
    ("error", "missing-description", lambda p, t: "description:" not in t[:800].lower(), "Add a concise description to the frontmatter."),
    ("warning", "vague-trigger", lambda p, t: not re.search(r"\b(use when|trigger|适用|当用户)\b", t, re.I), "Explain exactly when the skill should be used."),
    ("warning", "unsafe-delete", lambda p, t: bool(re.search(r"\brm\s+-rf\b", t)) and "confirm" not in t.lower(), "Require confirmation before destructive commands."),
    ("warning", "absolute-user-path", lambda p, t: bool(re.search(r"/(?:Users|home)/[^/\s]+", t)), "Avoid machine-specific absolute paths."),
    ("info", "long-file", lambda p, t: len(t.splitlines()) > 500, "Move detailed reference material out of SKILL.md."),
]

def duplicate_keys(text):
    """Check simple top-level keys in the opening YAML block."""
    lines = text.splitlines()
    if not lines or lines[0].rstrip() != "---":
        return
    seen = {}
    for line, raw in enumerate(lines[1:], 2):
        if raw.rstrip() in {"---", "..."}:
            break
        match = re.match(r"""^([\w.-]+|"[\w.-]+"|'[\w.-]+')[ \t]*:(?:\s|$)""", raw)
        if not match:
            continue
        key = match.group(1).strip("'\"")
        if key in seen:
            yield key, seen[key], line
        else:
            seen[key] = line


def lint(path):
    text = Path(path).read_text(errors="replace")
    findings = [{"severity": s, "rule": r, "path": str(path), "message": m} for s, r, test, m in RULES if test(path, text)]
    if not text.startswith("---"):
        findings.insert(0, {"severity": "warning", "rule": "missing-frontmatter", "path": str(path), "message": "Start with YAML frontmatter."})
    for key, first, line in duplicate_keys(text):
        findings.append({"severity": "error", "rule": "duplicate-key", "path": str(path),
                         "message": f"{key} on line {line} repeats line {first}."})
    return findings

def scan(root):
    root = Path(root)
    paths = [root] if root.is_file() else sorted(root.rglob("SKILL.md"))
    return [item for path in paths for item in lint(path)]

def markdown(items):
    if not items: return "# Agent Skill Lint\n\n✅ No findings.\n"
    return "# Agent Skill Lint\n\n" + "\n".join(f"- **{x['severity'].upper()} {x['rule']}** — `{x['path']}`: {x['message']}" for x in items) + "\n"

def main(argv=None):
    p=argparse.ArgumentParser(description="Lint agent skill files for quality and safety"); sub=p.add_subparsers(dest="cmd",required=True)
    s=sub.add_parser("scan"); s.add_argument("path"); s.add_argument("--format",choices=("markdown","json"),default="markdown"); s.add_argument("--output")
    a=p.parse_args(argv); items=scan(a.path); out=json.dumps(items,indent=2) if a.format=="json" else markdown(items)
    if a.output: Path(a.output).write_text(out)
    else: print(out)
    return 1 if any(x["severity"]=="error" for x in items) else 0

if __name__ == "__main__": raise SystemExit(main())
