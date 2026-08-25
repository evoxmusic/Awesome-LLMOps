def test_is_link_line_handles_list_and_short_lines(star_badges):
    assert star_badges.is_link_line("- [x](https://example.com)") is True
    assert star_badges.is_link_line("- [") is True
    assert star_badges.is_link_line("- ") is False
    assert star_badges.is_link_line("* [x](https://example.com)") is False
    assert star_badges.is_link_line("") is False


def test_is_github_project(star_badges):
    assert star_badges.is_github_project("- [x](https://github.com/o/r)") is True
    assert star_badges.is_github_project("- [x](https://example.com/o/r)") is False


def test_contains_star_badge(star_badges):
    assert (
        star_badges.contains_star_badge(
            "- [x](https://github.com/o/r) ![](https://img.shields.io/github/stars/o/r.svg)"
        )
        is True
    )
    assert star_badges.contains_star_badge("- [x](https://github.com/o/r)") is False
    assert star_badges.contains_star_badge("https://img.shields.io/github/stars") is True


def test_generate_badge_link_inserts_badge_after_project_link(star_badges):
    line = "- [x](https://github.com/o/r) - desc"
    expected = (
        "- [x](https://github.com/o/r) "
        "![](https://img.shields.io/github/stars/o/r.svg?style=social) - desc"
    )

    assert star_badges.generate_badge_link(line) == expected


def test_generate_badge_link_adds_space_when_needed(star_badges):
    line = "- [x](https://github.com/o/r)- desc"
    expected = (
        "- [x](https://github.com/o/r) "
        "![](https://img.shields.io/github/stars/o/r.svg?style=social) - desc"
    )

    assert star_badges.generate_badge_link(line) == expected


def test_generate_star_badge_passes_through_lines_without_new_badge(star_badges):
    non_link = "A paragraph\n"
    github_less = "- [x](https://example.com/o/r)\n"
    already_badged = (
        "- [x](https://github.com/o/r) "
        "![](https://img.shields.io/github/stars/o/r.svg)\n"
    )

    assert star_badges.generate_star_badge(non_link) == non_link
    assert star_badges.generate_star_badge(github_less) == github_less
    assert star_badges.generate_star_badge(already_badged) == already_badged


def test_generate_star_badge_adds_badge_to_github_link(star_badges):
    line = "- [x](https://github.com/o/r)\n"

    result = star_badges.generate_star_badge(line)

    assert (
        "https://img.shields.io/github/stars/o/r.svg?style=social" in result
    )


def test_main_creates_backup_and_rewrites_file(star_badges, monkeypatch, tmp_path):
    filename = tmp_path / "README.md"
    filename_backup = tmp_path / "README.md.backup"
    original = "- [x](https://github.com/o/r)\nOther text\n"
    filename.write_text(original, encoding="utf-8")
    monkeypatch.setattr(star_badges, "filename", str(filename))
    monkeypatch.setattr(star_badges, "filename_backup", str(filename_backup))

    assert star_badges.main() == 0
    assert filename_backup.read_text(encoding="utf-8") == original
    rewritten = filename.read_text(encoding="utf-8")
    assert "https://img.shields.io/github/stars/o/r.svg?style=social" in rewritten
    assert "Other text\n" in rewritten
