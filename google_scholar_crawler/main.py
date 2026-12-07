"""Daily stats for the homepage.

Writes google_scholar_crawler/results/gs_data.json with:
  - Google Scholar: total citations, h-index, i10-index and per-paper citations
  - GitHub stars for every repository the homepage shows (data-repo="owner/name")

The workflow restores the previous gs_data.json first, so if one source fails,
the other is still updated and the failed one keeps its last good values.
The homepage (home.js) reads this file from the google-scholar-stats branch.
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone

SCHOLAR_ID = os.environ.get("GOOGLE_SCHOLAR_ID", "VI8NeJEAAAAJ")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "results")
OUT_FILE = os.path.join(OUT_DIR, "gs_data.json")
INDEX_HTML = os.path.join(HERE, "..", "index.html")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_previous():
    try:
        with open(OUT_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def fetch_scholar():
    from scholarly import ProxyGenerator, scholarly

    def fetch():
        author = scholarly.search_author_id(SCHOLAR_ID)
        scholarly.fill(author, sections=["basics", "indices", "counts", "publications"])
        return author

    try:
        author = fetch()
    except Exception as err:  # Google Scholar often blocks CI IPs; retry via free proxies.
        print(f"Direct Scholar fetch failed ({err}); retrying through free proxies.", file=sys.stderr)
        pg = ProxyGenerator()
        pg.FreeProxies()
        scholarly.use_proxy(pg)
        author = fetch()

    citedby = author.get("citedby") or 0
    if citedby <= 0:
        raise RuntimeError("Google Scholar returned no citation count")

    publications = [
        {
            "title": pub.get("bib", {}).get("title", ""),
            "year": pub.get("bib", {}).get("pub_year", ""),
            "citations": pub.get("num_citations", 0),
        }
        for pub in author.get("publications", [])
    ]
    publications.sort(key=lambda p: p["citations"], reverse=True)

    return {
        "name": author.get("name", ""),
        "citedby": citedby,
        "hindex": author.get("hindex", 0),
        "i10index": author.get("i10index", 0),
        "cites_per_year": author.get("cites_per_year", {}),
        "publications": publications,
        "updated": now(),
    }


def repos_on_homepage():
    with open(INDEX_HTML, encoding="utf-8") as f:
        html = f.read()
    return sorted(set(re.findall(r'data-repo="([\w.-]+/[\w.-]+)"', html)))


def fetch_stars(repos):
    token = os.environ.get("GITHUB_TOKEN")
    stars = {}
    for repo in repos:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{repo}",
            headers={"Accept": "application/vnd.github+json", "User-Agent": "homepage-stats"},
        )
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                count = json.load(resp).get("stargazers_count")
            if isinstance(count, int):
                stars[repo] = count
        except Exception as err:
            print(f"GitHub stars for {repo} failed: {err}", file=sys.stderr)
    return stars


def set_output(key, value):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"{key}={value}\n")


def main():
    data = load_previous()

    scholar_ok = False
    try:
        data.update(fetch_scholar())
        scholar_ok = True
    except Exception as err:
        print(f"Google Scholar fetch failed: {err}", file=sys.stderr)

    repos = repos_on_homepage()
    stars = fetch_stars(repos)
    if stars:
        merged = {r: n for r, n in data.get("stars", {}).items() if r in repos}
        merged.update(stars)
        data["stars"] = merged
        data["stars_updated"] = now()

    set_output("scholar_ok", str(scholar_ok).lower())

    if not scholar_ok and not stars:
        sys.exit("Nothing could be fetched; keeping the previous data.")

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(
        f"Scholar: {'updated' if scholar_ok else 'kept previous'} "
        f"(citations {data.get('citedby', 'n/a')}, h-index {data.get('hindex', 'n/a')}); "
        f"stars updated for {len(stars)}/{len(repos)} repos."
    )


if __name__ == "__main__":
    main()
