"""Daily stats for the homepage.

Writes google_scholar_crawler/results/gs_data.json with:
  - Google Scholar: total citations, h-index, i10-index and per-paper citations
  - GitHub stars for every repository the homepage shows (data-repo="owner/name")

Google Scholar source:
  - If the SERPAPI_KEY secret is set, use SerpApi's Google Scholar Author API
    (one request per run, well within the free monthly quota).
  - Otherwise try Google Scholar directly with `scholarly`. Scholar usually blocks
    GitHub-hosted runners, so this often fails; the run then keeps the previous
    citation data and only updates stars.

Runs at most once per UTC day: if today's Scholar data and stars were already
fetched successfully, the run does nothing (set FORCE=true to override).

The workflow restores the previous gs_data.json first, so if one source fails,
the other is still updated and the failed one keeps its last good values.
The homepage (home.js) reads this file from the google-scholar-stats branch.
"""
import json
import os
import re
import sys
import urllib.parse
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


def fetch_scholar_serpapi(api_key):
    query = urllib.parse.urlencode({
        "engine": "google_scholar_author",
        "author_id": SCHOLAR_ID,
        "hl": "en",
        "num": 100,
        "api_key": api_key,
    })
    with urllib.request.urlopen(f"https://serpapi.com/search.json?{query}", timeout=60) as resp:
        res = json.load(resp)
    if res.get("error"):
        raise RuntimeError(f"SerpApi: {res['error']}")

    table = {}
    for row in res.get("cited_by", {}).get("table", []):
        for key, val in row.items():
            table[key] = val.get("all") if isinstance(val, dict) else val
    citedby = table.get("citations") or 0
    if citedby <= 0:
        raise RuntimeError("SerpApi returned no citation count")

    publications = [
        {
            "title": art.get("title", ""),
            "year": art.get("year", ""),
            "citations": (art.get("cited_by") or {}).get("value") or 0,
        }
        for art in res.get("articles", [])
    ]
    publications.sort(key=lambda p: p["citations"], reverse=True)

    return {
        "name": res.get("author", {}).get("name", ""),
        "citedby": citedby,
        "hindex": table.get("h_index", 0),
        "i10index": table.get("i10_index", 0),
        "cites_per_year": {str(g.get("year")): g.get("citations") for g in res.get("cited_by", {}).get("graph", [])},
        "publications": publications,
        "source": "serpapi",
        "updated": now(),
    }


def fetch_scholar_direct():
    from scholarly import scholarly

    author = scholarly.search_author_id(SCHOLAR_ID)
    scholarly.fill(author, sections=["basics", "indices", "counts", "publications"])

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
        "source": "scholarly",
        "updated": now(),
    }


class _AlreadyFetched(Exception):
    pass


def fetch_scholar():
    api_key = os.environ.get("SERPAPI_KEY", "").strip()
    if api_key:
        return fetch_scholar_serpapi(api_key)
    return fetch_scholar_direct()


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


def fetched_today(timestamp):
    return bool(timestamp) and timestamp[:10] == now()[:10]


def main():
    data = load_previous()
    force = os.environ.get("FORCE", "").strip().lower() == "true"

    scholar_done = fetched_today(data.get("updated")) and not force
    stars_done = fetched_today(data.get("stars_updated")) and not force
    if scholar_done and stars_done:
        print("Already updated today (UTC); skipping. Run with force to override.")
        set_output("scholar_status", "skipped")
        set_output("changed", "false")
        return

    has_key = bool(os.environ.get("SERPAPI_KEY", "").strip())
    scholar_ok = False
    try:
        if scholar_done:
            print("Google Scholar already fetched today (UTC); not calling it again.")
            raise _AlreadyFetched()
        data.update(fetch_scholar())
        scholar_ok = True
    except _AlreadyFetched:
        pass
    except Exception as err:
        print(f"Google Scholar fetch failed: {err}", file=sys.stderr)
        if has_key:
            print(f"::error::SerpApi could not fetch Google Scholar: {err}")
        else:
            print("::warning::Google Scholar blocked this run (no SERPAPI_KEY secret set). "
                  "Citations kept their previous values; GitHub stars were still updated.")

    repos = repos_on_homepage()
    stars = {} if stars_done else fetch_stars(repos)
    if stars:
        merged = {r: n for r, n in data.get("stars", {}).items() if r in repos}
        merged.update(stars)
        data["stars"] = merged
        data["stars_updated"] = now()

    if scholar_done:
        status = "skipped"
    else:
        status = "ok" if scholar_ok else ("error" if has_key else "blocked")
    set_output("scholar_status", status)

    if not scholar_ok and not stars:
        set_output("changed", "false")
        if scholar_done or stars_done:
            print("Nothing new to fetch today; keeping the previous data.")
            return
        sys.exit("Nothing could be fetched; keeping the previous data.")
    set_output("changed", "true")

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(
        f"Scholar: {'updated' if scholar_ok else ('already updated today' if scholar_done else 'kept previous')} "
        f"(citations {data.get('citedby', 'n/a')}, h-index {data.get('hindex', 'n/a')}); "
        f"stars updated for {len(stars)}/{len(repos)} repos."
    )


if __name__ == "__main__":
    main()
