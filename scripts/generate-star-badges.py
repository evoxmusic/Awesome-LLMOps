#!/usr/bin/env python3

import sys
import shutil

from llmops_utils import (
    GITHUB_URL_PREFIX,
    README_FILE,
    STAR_BADGE_URL_PREFIX,
    contains_star_badge,
    find_readme,
    is_github_project,
    read_readme_lines,
)

BACKUP_SUFFIX = ".backup"


def is_link_line(line) -> bool:
    """Return true if the line is a link line."""
    if len(line) < 3 or line[0:3] != "- [":
        return False
    return True


def generate_badge_link(line) -> str:
    first_right_middle_bracket = line.find("]")
    # The text should be `](https://github.com/<>/<>)`
    right_bracket = line[first_right_middle_bracket:].find(")") + first_right_middle_bracket
    project = line[first_right_middle_bracket + 2 + len(GITHUB_URL_PREFIX):right_bracket]
    print("The project handle of this line is " + project)
    badge_link = f" ![]({STAR_BADGE_URL_PREFIX}/{project}.svg?style=social)"
    if line[right_bracket+1] != " ":
        badge_link += " "
    newline = line[:right_bracket+1] + badge_link + line[right_bracket+1:]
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
    readme_path = find_readme()
    if readme_path is None:
        print(f"Error: {README_FILE} not found")
        return 1
    lines = [generate_star_badge(line) for line in read_readme_lines(readme_path)]
    shutil.copyfile(readme_path, readme_path + BACKUP_SUFFIX)
    with open(readme_path, "w", encoding="utf-8") as f:
        f.writelines(lines)
    return 0


if __name__ == '__main__':
    sys.exit(main())  # next section explains the use of sys.exit
