## { MODULE

##
## === DEPENDENCIES
##

## stdlib
from pathlib import Path

##
## === CONSTANTS
##

INDEX_FILENAME: str = "README.md"

_HEADER: str = """\
# Rules

Generated index of all rule files in `~/.rules/`. Read this to find relevant
conventions without traversing the directory tree. When applying a rule, state
which file it came from.

Files in `~/.rules/` are symlinks; the canonical source is `{rules_dir}/`. To add or modify a rule, edit the source and re-run the following from `{repo_dir}/`:

```bash
uv run system-configs apply --links-only
```

---

"""

##
## === INDEX
##


def index_rules(
    *,
    source_dir: Path,
    shown_rules_dir: str,
    shown_repo_dir: str,
) -> str:
    """
    Return the text of an index with the title and first lines of every rule file, in order of path.

    The two shown folders are where the user finds the rules, such as `~/repos/SystemConfigs`.
    """
    entries: list[str] = []
    for rule_path in sorted(source_dir.rglob("*.md")):
        if rule_path.name != INDEX_FILENAME:
            relative_path = rule_path.relative_to(source_dir).as_posix()
            title, description = _read_opening(rule_path=rule_path)
            if title == "":
                heading = f"## [`{relative_path}`]({relative_path})"
            else:
                heading = f"## [`{relative_path}`]({relative_path}): {title}"
            entries.append(f"{heading}\n\n{description}\n")
    header = _HEADER.format(
        rules_dir=shown_rules_dir,
        repo_dir=shown_repo_dir,
    )
    return header + "\n".join(entries)


def _read_opening(
    *,
    rule_path: Path,
) -> tuple[str, str]:
    """Return the title of a rule file, and the text between it and the first rule or section."""
    title = ""
    description_lines: list[str] = []
    for line in rule_path.read_text(encoding="utf-8").splitlines():
        if title == "":
            if line.startswith("# "):
                title = line.removeprefix("# ").strip()
        elif line.startswith(("---", "## ")):
            break
        elif line.strip() != "":
            description_lines.append(line.strip())
    return title, " ".join(description_lines)


## } MODULE
