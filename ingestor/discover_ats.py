"""
Auto-discover new Greenhouse, Lever, Ashby, and SmartRecruiters board slugs
from Google Alerts RSS feeds and append them to companies.yaml.

Usage:
    python discover_ats.py --rss "https://www.google.com/alerts/feeds/..."
"""
import argparse
import re
from pathlib import Path
from typing import Dict, Set

import feedparser
import yaml

ATS_PATTERNS = {
    "greenhouse": re.compile(r"boards\.greenhouse\.io/([a-zA-Z0-9_-]+)"),
    "lever": re.compile(r"jobs\.lever\.co/([a-zA-Z0-9_-]+)"),
    "ashby": re.compile(r"jobs\.ashbyhq\.com/([a-zA-Z0-9_-]+)"),
    "smartrecruiters": re.compile(r"jobs\.smartrecruiters\.com/([a-zA-Z0-9_-]+)"),
}


def discover_from_rss(rss_url: str, companies_path: str = "companies.yaml") -> Dict[str, Set[str]]:
    feed = feedparser.parse(rss_url)
    discovered: Dict[str, Set[str]] = {k: set() for k in ATS_PATTERNS}

    for entry in feed.entries:
        blob = f"{entry.get('link', '')} {entry.get('summary', '')}"
        for ats, pattern in ATS_PATTERNS.items():
            for match in pattern.findall(blob):
                discovered[ats].add(match.strip())

    path = Path(companies_path)
    data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    data = data or {}

    added_total = 0
    for ats, slugs in discovered.items():
        existing = set(data.get(ats, []))
        new_slugs = slugs - existing
        if new_slugs:
            data[ats] = sorted(existing | new_slugs)
            added_total += len(new_slugs)

    if added_total > 0:
        path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")

    print(f"Discovered and added {added_total} new ATS slugs to {companies_path}.")
    return discovered


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Discover ATS slugs from Google Alerts RSS")
    parser.add_argument("--rss", required=True, help="Google Alerts RSS feed URL")
    parser.add_argument("--config", default="companies.yaml", help="Path to companies.yaml")
    args = parser.parse_args()
    discover_from_rss(args.rss, args.config)
