#!/usr/bin/env python3

import re
import sys
import shutil

filename = "README.md"
filename_backup = "README.md.backup"

# Markdown link pointing at a GitHub repository: ](https://github.com/<owner>/<repo>)
GITHUB_LINK_RE = re.compile(
    r'\]\(https://github\.com/'
    r'(?P<owner>[A-Za-z0-9_][A-Za-z0-9_.-]{0,99})/'
    r'(?P<repo>[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}?)'
    r'/?\)'
)


def is_link_line(line) -> bool:
    """Return true if the line is a link line."""
    if len(line) < 3 or line[0:3] != "- [":
        return False
    return True

def is_github_project(line) -> bool:
    if "https://github.com" in line:
        return True
    return False

def contains_star_badge(line) -> bool:
    if "https://img.shields.io/github/stars" in line:
        return True
    return False


def generate_badge_link(line) -> str:
    match = GITHUB_LINK_RE.search(line)
    if match is None:
        print("Skipping line without a parsable GitHub project link: " + line)
        return line
    owner, repo = match.group("owner"), match.group("repo")
    if ".." in owner or ".." in repo:
        print("Skipping line with a suspicious GitHub project link: " + line)
        return line
    project = f"{owner}/{repo}"
    print("The project handle of this line is " + project)
    insert_at = match.end()
    badge_link = " ![](https://img.shields.io/github/stars/" + project + ".svg?style=social)"
    if insert_at < len(line) and line[insert_at] != " ":
        badge_link += " "
    newline = line[:insert_at] + badge_link + line[insert_at:]
    print("The new line is " + newline)
    return newline


def generate_star_badge(line) -> str:
    """Add the GitHub star badge if it does not exist."""
    if not is_link_line(line) or not is_github_project(line):
        "Return other lines unchanged."
        return line
    if contains_star_badge(line):
        return line
    print("This line does not contain the star badge: " + line)
    return generate_badge_link(line)


def main() -> int:
    """Echo the input arguments to standard output"""
    lines = []
    with open(filename, "r") as f:
        for line in f:
            lines.append(generate_star_badge(line))
    shutil.copyfile(filename, filename_backup)
    with open(filename, "w") as f:
        for line in lines:
            f.write(line)
    return 0


if __name__ == '__main__':
    sys.exit(main())  # next section explains the use of sys.exit
