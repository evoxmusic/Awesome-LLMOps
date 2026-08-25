#!/usr/bin/env python3
"""
Script to check GitHub repository activity and identify stale projects.
Addresses issue #133: Sort by Activity

This script extracts all GitHub repositories from README.md and checks their
last update date using the GitHub API. It generates a report of inactive
projects that haven't been updated in the specified threshold.
"""

import sys
import os
from datetime import datetime, timezone

from llmops_utils import (
    README_FILE,
    extract_github_repos,
    find_readme,
    get_repo_info,
)

INACTIVE_MONTHS_THRESHOLD = 12  # Projects inactive for more than 12 months


def calculate_months_since(date_str: str) -> int:
    """Calculate months since the given ISO date string."""
    if not date_str:
        return -1
    try:
        date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        diff = now - date
        return diff.days // 30
    except ValueError:
        return -1


def format_date(date_str: str | None) -> str:
    """Format an ISO date string as YYYY-MM-DD."""
    return date_str[:10] if date_str else 'unknown'


def print_section(title: str) -> None:
    """Print a report section header."""
    print(f"\n{title}")
    print("-" * 60)


def main():
    # Check for GitHub token
    token = os.environ.get('GITHUB_TOKEN')
    if not token:
        print("Note: GITHUB_TOKEN not set. API rate limits apply (60 requests/hour).")
        print("Set GITHUB_TOKEN environment variable for higher limits.\n")
    
    readme_path = find_readme()
    if readme_path is None:
        print(f"Error: {README_FILE} not found")
        return 1
    
    print(f"Extracting GitHub repositories from {readme_path}...")
    with open(readme_path, 'r', encoding='utf-8') as f:
        repos = extract_github_repos(f.read())
    print(f"Found {len(repos)} unique GitHub repositories.\n")
    
    # Collect activity data
    inactive_repos = []
    active_repos = []
    archived_repos = []
    error_repos = []
    
    for i, (full_name, owner, repo) in enumerate(repos):
        print(f"[{i+1}/{len(repos)}] Checking {full_name}...", end=' ', flush=True)
        
        info = get_repo_info(owner, repo, token)
        
        if 'error' in info:
            print(f"Error: {info['message']}")
            error_repos.append((full_name, info['message']))
            if info['error'] == 'rate_limited':
                print("\nRate limit exceeded. Set GITHUB_TOKEN to continue.")
                break
            continue
        
        # Check if archived
        if info.get('archived', False):
            print("Archived")
            archived_repos.append((full_name, info.get('pushed_at', 'unknown')))
            continue
        
        # Check last push date
        pushed_at = info.get('pushed_at')
        months_inactive = calculate_months_since(pushed_at)
        
        if months_inactive >= INACTIVE_MONTHS_THRESHOLD:
            print(f"Inactive ({months_inactive} months)")
            inactive_repos.append((full_name, pushed_at, months_inactive, info.get('stargazers_count', 0)))
        else:
            print(f"Active ({months_inactive} months since last push)")
            active_repos.append((full_name, pushed_at, months_inactive, info.get('stargazers_count', 0)))
    
    # Generate report
    print("\n" + "=" * 60)
    print("ACTIVITY REPORT")
    print("=" * 60)
    
    print(f"\n📊 Summary:")
    print(f"   Total repositories checked: {len(repos)}")
    print(f"   ✅ Active (< {INACTIVE_MONTHS_THRESHOLD} months): {len(active_repos)}")
    print(f"   ⚠️  Inactive (≥ {INACTIVE_MONTHS_THRESHOLD} months): {len(inactive_repos)}")
    print(f"   📦 Archived: {len(archived_repos)}")
    print(f"   ❌ Errors: {len(error_repos)}")
    
    if inactive_repos:
        print_section(f"⚠️  INACTIVE PROJECTS (no updates in {INACTIVE_MONTHS_THRESHOLD}+ months):")
        # Sort by months inactive, descending
        inactive_repos.sort(key=lambda x: x[2], reverse=True)
        for full_name, pushed_at, months, stars in inactive_repos:
            print(f"   {full_name}")
            print(f"      Last push: {format_date(pushed_at)} ({months} months ago) | ⭐ {stars}")
    
    if archived_repos:
        print_section("📦 ARCHIVED PROJECTS:")
        for full_name, pushed_at in archived_repos:
            print(f"   {full_name} (last push: {format_date(pushed_at)})")
    
    if error_repos:
        print_section("❌ PROJECTS WITH ERRORS:")
        for full_name, error in error_repos:
            print(f"   {full_name}: {error}")
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
