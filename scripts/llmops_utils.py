#!/usr/bin/env python3
"""Shared helpers for the Awesome-LLMOps maintenance scripts."""

import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

README_FILE = "README.md"
GITHUB_URL_PREFIX = "https://github.com/"
STAR_BADGE_URL_PREFIX = "https://img.shields.io/github/stars"
GITHUB_API_URL = "https://api.github.com"
USER_AGENT = "Awesome-LLMOps-Scripts"

GITHUB_REPO_PATTERN = re.compile(
    r'https://github\.com/([a-zA-Z0-9_.-]+)/([a-zA-Z0-9_.-]+)'
)


def find_readme(readme_file: str = README_FILE) -> str | None:
    """Return the path to the README, looking in the CWD then the repo root."""
    candidates = [
        readme_file,
        os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', readme_file),
    ]
    for candidate in candidates:
        if os.path.exists(candidate):
            return candidate
    return None


def read_readme_lines(readme_path: str) -> list[str]:
    """Read the README as a list of lines, keeping line endings."""
    with open(readme_path, 'r', encoding='utf-8') as f:
        return f.readlines()


def is_github_project(line: str) -> bool:
    """Return True if the line references a GitHub project."""
    return GITHUB_URL_PREFIX.rstrip('/') in line


def contains_star_badge(line: str) -> bool:
    """Return True if the line already carries a GitHub star badge."""
    return STAR_BADGE_URL_PREFIX in line


def clean_repo_name(repo: str) -> str:
    """Strip markdown punctuation that a URL regex may capture."""
    return repo.rstrip(')]"\'')


def extract_github_repos(content: str) -> list[tuple[str, str, str]]:
    """
    Extract unique GitHub repositories referenced in the given markdown text.
    Returns a list of (full_name, owner, repo) tuples in order of appearance.
    """
    repos = []
    seen = set()
    for match in GITHUB_REPO_PATTERN.finditer(content):
        owner, repo = match.groups()
        repo = clean_repo_name(repo)
        full_name = f"{owner}/{repo}"
        key = full_name.lower()
        if key not in seen:
            seen.add(key)
            repos.append((full_name, owner, repo))
    return repos


def github_api_get(path: str, token: str | None = None, timeout: int = 10) -> dict:
    """
    Perform a GET against the GitHub API.
    Returns the decoded payload, or a dict with an 'error' key on failure.
    """
    headers = {
        'Accept': 'application/vnd.github.v3+json',
        'User-Agent': USER_AGENT,
    }
    if token:
        headers['Authorization'] = f'token {token}'

    try:
        req = Request(f"{GITHUB_API_URL}/{path.lstrip('/')}", headers=headers)
        with urlopen(req, timeout=timeout) as response:
            return json.loads(response.read().decode('utf-8'))
    except HTTPError as e:
        if e.code == 404:
            return {'error': 'not_found', 'message': 'Repository not found'}
        if e.code == 403:
            return {'error': 'rate_limited', 'message': 'API rate limit exceeded'}
        return {'error': 'http_error', 'message': str(e)}
    except URLError as e:
        return {'error': 'url_error', 'message': str(e)}
    except Exception as e:  # noqa: BLE001 - report any failure to the caller
        return {'error': 'unknown', 'message': str(e)}


def get_repo_info(owner: str, repo: str, token: str | None = None) -> dict:
    """Get repository metadata (pushed_at, archived, stargazers_count, ...)."""
    return github_api_get(f"repos/{owner}/{repo}", token)
