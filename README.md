# Ziyang Luo's Personal Website

Source of [chiyeunglaw.github.io](https://chiyeunglaw.github.io/), served by GitHub Pages.
Plain HTML, CSS and a little vanilla JavaScript: no framework and no build step.

## Pages

- **Home** (`index.html`): profile card with live impact numbers, About, Highlighted Projects,
  Latest News and Service & Talks.
- **Publications** (`research.html`): papers with Selected / All and topic filters,
  open-source projects and master thesis.
- **Contact** (`contact.html`): emails, WeChat and profiles.

## Structure

```
.
├── index.html            # Home
├── research.html         # Publications
├── contact.html          # Contact
├── styles.css            # Shared styles: theme colors, nav bar, footer
├── home.css / home.js    # Home page styles; live stars and citations, news toggle
├── pubs.css / pubs.js    # Publications styles and filters (pubs.css also styles Contact's header)
├── contact.css           # Contact page styles
├── images/               # Photo, logos and the share preview card (og-card.jpg)
├── llms.txt              # Curated index of the site for AI agents (llmstxt.org)
├── llms-full.txt         # The whole site as plain Markdown, incl. every publication
├── publications.bib      # BibTeX for every paper (used by the BibTeX buttons)
├── robots.txt / sitemap.xml
├── google_scholar_crawler/
│   ├── main.py           # Daily Google Scholar + GitHub stars snapshot
│   └── requirements.txt
└── .github/workflows/google_scholar_stats.yml
```

## Live numbers

- **GitHub stars** are fetched in the browser from the GitHub API for every element with
  `data-repo="owner/name"`.
- **Citations and h-index** come from `gs_data.json` on the `google-scholar-stats` branch,
  written once a day by the *Update Google Scholar stats* workflow. Elements use
  `data-gs="citedby"` / `data-gs="hindex"`, or `data-cite="<words in the paper title>"` for one paper.
- Every number has a fallback written in the HTML (`data-fallback`), shown if live data is unavailable.

To fetch Google Scholar reliably, add a `SERPAPI_KEY` repository secret (Settings → Secrets and
variables → Actions). Without it, the workflow tries Google Scholar directly, which often blocks
GitHub's servers; stars are still updated either way. The workflow runs at most once per UTC day;
tick **force** on a manual run to fetch again.

## For AI agents

`llms.txt`, `llms-full.txt` and `publications.bib` are generated from the pages, and the pages
carry schema.org JSON-LD (Person and highlighted projects on Home, one ScholarlyArticle per paper
on Publications). When you add a paper or change a project, update these files too.

## Theme

Light or dark follows the visitor's system setting until they use the toggle; that choice is
remembered in the browser.

## License

MIT License
