import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from urllib.error import HTTPError, URLError

import pytest


def test_extract_github_repos_extracts_deduplicates_and_ignores_other_urls(
    check_activity, tmp_path
):
    readme = tmp_path / "README.md"
    readme.write_text(
        """
- [First](https://github.com/Owner/Repo)
- [Duplicate](https://github.com/owner/repo)
Bare URL: https://github.com/another/project]
Quoted URL: https://github.com/Third/Thing"
Other URL: https://gitlab.com/not/github
""",
        encoding="utf-8",
    )

    assert check_activity.extract_github_repos(readme) == [
        ("Owner/Repo", "Owner", "Repo"),
        ("another/project", "another", "project"),
        ("Third/Thing", "Third", "Thing"),
    ]


def test_extract_github_repos_empty_file_returns_empty_list(check_activity, tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text("", encoding="utf-8")

    assert check_activity.extract_github_repos(readme) == []


class Response:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


def test_get_repo_info_success_and_authorization_header(check_activity, monkeypatch):
    captured = {}

    def request_factory(url, headers):
        captured["url"] = url
        captured["headers"] = headers
        return SimpleNamespace(url=url, headers=headers)

    monkeypatch.setattr(check_activity, "Request", request_factory)
    monkeypatch.setattr(
        check_activity,
        "urlopen",
        lambda request, timeout: Response({"pushed_at": "2024-01-01T00:00:00Z"}),
    )

    assert check_activity.get_repo_info("owner", "repo", "token-value") == {
        "pushed_at": "2024-01-01T00:00:00Z"
    }
    assert captured["url"] == "https://api.github.com/repos/owner/repo"
    assert captured["headers"]["Authorization"] == "token token-value"

    assert check_activity.get_repo_info("owner", "repo") == {
        "pushed_at": "2024-01-01T00:00:00Z"
    }
    assert "Authorization" not in captured["headers"]


@pytest.mark.parametrize(
    ("exception", "expected_error"),
    [
        (
            HTTPError(
                "https://api.github.com/repos/o/r",
                404,
                "missing",
                hdrs=None,
                fp=None,
            ),
            "not_found",
        ),
        (
            HTTPError(
                "https://api.github.com/repos/o/r",
                403,
                "forbidden",
                hdrs=None,
                fp=None,
            ),
            "rate_limited",
        ),
        (
            HTTPError(
                "https://api.github.com/repos/o/r",
                500,
                "server error",
                hdrs=None,
                fp=None,
            ),
            "http_error",
        ),
        (URLError("network down"), "url_error"),
        (RuntimeError("unexpected"), "unknown"),
    ],
)
def test_get_repo_info_error_categories(
    check_activity, monkeypatch, exception, expected_error
):
    monkeypatch.setattr(check_activity, "Request", lambda url, headers: object())

    def raise_error(request, timeout):
        raise exception

    monkeypatch.setattr(check_activity, "urlopen", raise_error)

    result = check_activity.get_repo_info("owner", "repo")

    assert result["error"] == expected_error
    assert "message" in result


def test_calculate_months_since_invalid_dates_return_minus_one(check_activity):
    assert check_activity.calculate_months_since(None) == -1
    assert check_activity.calculate_months_since("") == -1
    assert check_activity.calculate_months_since("not a date") == -1


def test_calculate_months_since_z_timestamp(check_activity):
    timestamp = datetime.now(timezone.utc) - timedelta(days=95)
    timestamp_string = timestamp.isoformat().replace("+00:00", "Z")
    expected = (datetime.now(timezone.utc) - timestamp).days // 30

    assert check_activity.calculate_months_since(timestamp_string) == expected


def test_calculate_months_since_just_now_is_zero(check_activity):
    timestamp = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    assert check_activity.calculate_months_since(timestamp) == 0


def test_main_reports_all_repository_categories(check_activity, monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    (tmp_path / "README.md").write_text(
        "\n".join(
            [
                "https://github.com/o/active",
                "https://github.com/o/inactive",
                "https://github.com/o/archived",
                "https://github.com/o/error",
                "https://github.com/o/no-response",
                "https://github.com/o/rate",
            ]
        ),
        encoding="utf-8",
    )
    recent = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    old = (datetime.now(timezone.utc) - timedelta(days=13 * 30)).isoformat()
    results = {
        "active": {"archived": False, "pushed_at": recent},
        "inactive": {"archived": False, "pushed_at": old},
        "archived": {"archived": True, "pushed_at": old},
        "error": {"error": "http_error", "message": "server failure"},
        "no-response": None,
        "rate": {"error": "rate_limited", "message": "API limit"},
    }

    def fake_get_repo_info(owner, repo, token=None):
        return results[repo]

    monkeypatch.setattr(check_activity, "get_repo_info", fake_get_repo_info)

    assert check_activity.main() == 0
    output = capsys.readouterr().out
    assert "Active" in output
    assert "Inactive" in output
    assert "Archived" in output
    assert "No response" in output
    assert "Errors" in output
    assert "Rate limit exceeded" in output


def test_main_returns_one_when_readme_is_missing(check_activity, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(check_activity, "README_FILE", "README.md")
    monkeypatch.setattr(
        check_activity, "__file__", str(tmp_path / "scripts" / "check-activity.py")
    )

    assert check_activity.main() == 1
