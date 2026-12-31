"""Validate the selected release and print Docker metadata-action rules."""

from pathlib import Path
import re
import sys


def release_rules(tag, changelog):
    number = r"(?:0|[1-9][0-9]*)"
    match = re.fullmatch(rf"v({number})\.({number})\.({number})(-sg\.[1-9][0-9]*)?", tag)
    if not match or len(tag) > 129:
        raise ValueError("Expected vMAJOR.MINOR.PATCH or vMAJOR.MINOR.PATCH-sg.N")
    version = tag[1:]
    headings = re.findall(r"^## \[([^\]]+)\](?: - \d{4}-\d{2}-\d{2})?$", changelog, re.M)
    if not headings or headings[0] != version or headings.count(version) != 1:
        raise ValueError("Tag must match the newest unique versioned changelog section")

    major, minor, _, fork = match.groups()
    aliases = [version, "latest"]
    if not fork:
        aliases.extend([f"{major}.{minor}", major])
    return [f"type=raw,value={alias}" for alias in aliases]


if __name__ == "__main__":
    rules = release_rules(sys.argv[1], Path("CHANGELOG.md").read_text(encoding="utf-8"))
    print(*rules, sep="\n")
