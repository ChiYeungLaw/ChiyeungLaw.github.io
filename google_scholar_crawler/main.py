"""Fetch Google Scholar stats for the homepage.

Writes google_scholar_crawler/results/gs_data.json with total citations,
h-index, i10-index and per-paper citation counts. The homepage (home.js)
reads this file from the google-scholar-stats branch.
"""
import json
import os
import sys
from datetime import datetime, timezone

from scholarly import ProxyGenerator, scholarly

SCHOLAR_ID = os.environ.get("GOOGLE_SCHOLAR_ID", "VI8NeJEAAAAJ")
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def fetch_author():
    author = scholarly.search_author_id(SCHOLAR_ID)
    scholarly.fill(author, sections=["basics", "indices", "counts", "publications"])
    return author


def main():
    try:
        author = fetch_author()
    except Exception as err:  # Google Scholar often blocks CI IPs; retry via free proxies.
        print(f"Direct fetch failed ({err}); retrying through free proxies.", file=sys.stderr)
        pg = ProxyGenerator()
        pg.FreeProxies()
        scholarly.use_proxy(pg)
        author = fetch_author()

    citedby = author.get("citedby") or 0
    if citedby <= 0:
        sys.exit("Google Scholar returned no citation count; keeping the previous data.")

    publications = [
        {
            "title": pub.get("bib", {}).get("title", ""),
            "year": pub.get("bib", {}).get("pub_year", ""),
            "citations": pub.get("num_citations", 0),
        }
        for pub in author.get("publications", [])
    ]
    publications.sort(key=lambda p: p["citations"], reverse=True)

    data = {
        "name": author.get("name", ""),
        "citedby": citedby,
        "hindex": author.get("hindex", 0),
        "i10index": author.get("i10index", 0),
        "cites_per_year": author.get("cites_per_year", {}),
        "publications": publications,
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "gs_data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Saved: {citedby} citations, h-index {data['hindex']}, {len(publications)} publications.")


if __name__ == "__main__":
    main()
