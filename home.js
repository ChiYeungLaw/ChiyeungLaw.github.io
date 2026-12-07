// Live impact numbers for the homepage.
// - GitHub stars: fetched live in the browser from the GitHub API, with the daily
//   snapshot in gs_data.json as the fallback.
// - Google Scholar: read from gs_data.json, which the "Update Google Scholar stats"
//   GitHub Action refreshes daily on the google-scholar-stats branch.
// Every number has a fallback already written in the HTML, so the page still
// reads correctly if either source is unavailable.
// About terminal: type the command, then reveal the agent's output line by line
// the first time the terminal scrolls into view. Without JS, or with reduced
// motion, everything is simply shown.
(function () {
    const term = document.getElementById('about-term');
    if (!term || !('IntersectionObserver' in window)) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    const lines = Array.from(term.querySelectorAll('.tl'));
    const typed = term.querySelector('.t-typed');
    const full = typed ? typed.dataset.text : '';
    term.classList.add('is-animating');

    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

    async function run() {
        lines[0].classList.add('on');
        if (typed) {
            typed.textContent = '';
            for (let i = 1; i <= full.length; i += 1) {
                typed.textContent = full.slice(0, i);
                await sleep(32);
            }
        }
        await sleep(300);
        for (let i = 1; i < lines.length; i += 1) {
            lines[i].classList.add('on');
            const isAnswerBlock = lines[i].querySelector('.t-key');
            await sleep(isAnswerBlock ? 120 : 260);
        }
        term.classList.remove('is-animating');
    }

    const io = new IntersectionObserver((entries) => {
        if (entries.some((e) => e.isIntersecting)) {
            io.disconnect();
            run();
        }
    }, { threshold: 0.35 });
    io.observe(term);
})();

// News: show the latest few updates, with a button to expand the rest.
(function () {
    const timeline = document.getElementById('news-timeline');
    const toggle = document.getElementById('news-toggle');
    if (!timeline || !toggle) return;
    const total = Number(toggle.dataset.total);
    if (total <= 4) { timeline.classList.remove('collapsed'); toggle.hidden = true; return; }
    toggle.addEventListener('click', () => {
        const collapsed = timeline.classList.toggle('collapsed');
        toggle.textContent = collapsed ? 'Show all ' + total + ' updates' : 'Show fewer';
        toggle.setAttribute('aria-expanded', String(!collapsed));
    });
})();

(function () {
    const SCHOLAR_JSON = 'https://raw.githubusercontent.com/ChiYeungLaw/ChiyeungLaw.github.io/google-scholar-stats/gs_data.json';
    const CACHE_MS = 6 * 60 * 60 * 1000;
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    const fmtFull = (n) => Number(n).toLocaleString('en-US');
    const fmtShort = (n) => {
        if (n < 1000) return String(n);
        const k = n / 1000;
        return (k >= 100 ? Math.round(k) : Math.round(k * 10) / 10) + 'k';
    };

    function cacheGet(key) {
        try {
            const v = JSON.parse(localStorage.getItem(key));
            if (v && Date.now() - v.t < CACHE_MS) return v.d;
        } catch (e) { /* storage unavailable */ }
        return null;
    }

    function cacheSet(key, d) {
        try { localStorage.setItem(key, JSON.stringify({ t: Date.now(), d })); } catch (e) { /* ignore */ }
    }

    async function cachedFetch(url, key, pick) {
        const hit = cacheGet(key);
        if (hit) return hit;
        const res = await fetch(url, { cache: 'no-cache' });
        if (!res.ok) throw new Error(res.status);
        const data = pick(await res.json());
        cacheSet(key, data);
        return data;
    }

    function reveal(el) {
        const chip = el.closest('.chip');
        if (chip) chip.hidden = false;
    }

    // Animate a number from 0 up to its value. setValue() can change the target
    // while the animation runs (e.g. when live data arrives), and the animation
    // ends on the latest value.
    function setValue(el, to, fmt) {
        el._target = to;
        el._fmt = fmt;
        if (!el._animating) el.textContent = fmt(to);
    }

    function countUp(el, to, fmt) {
        el._target = to;
        el._fmt = fmt;
        if (reduceMotion || !to) { el.textContent = fmt(to); return; }
        el._animating = true;
        const start = performance.now();
        const dur = 1100;
        const step = (now) => {
            const p = Math.min(1, (now - start) / dur);
            const eased = 1 - Math.pow(1 - p, 3);
            el.textContent = el._fmt(Math.round(el._target * eased));
            if (p < 1) requestAnimationFrame(step);
            else el._animating = false;
        };
        requestAnimationFrame(step);
    }

    // ---------- GitHub stars ----------
    const repoEls = Array.from(document.querySelectorAll('[data-repo]'));
    const stars = {};
    repoEls.forEach((el) => {
        if (el.dataset.fallback) stars[el.dataset.repo] = Number(el.dataset.fallback);
    });

    const totalEls = document.querySelectorAll('[data-stars-total]');
    const sumStars = () => Object.values(stars).reduce((a, b) => a + b, 0);
    totalEls.forEach((el) => countUp(el, sumStars(), fmtShort));

    // Live GitHub numbers win; the daily snapshot in gs_data.json fills in any
    // repository the live request could not reach; HTML fallbacks come last.
    const live = new Set();
    const applyStars = (repo, n) => {
        stars[repo] = n;
        document.querySelectorAll('[data-repo="' + repo + '"]').forEach((el) => {
            el.textContent = fmtShort(n);
            reveal(el);
        });
    };

    const repos = Array.from(new Set(repoEls.map((el) => el.dataset.repo)));
    const liveStars = Promise.all(repos.map((repo) =>
        cachedFetch('https://api.github.com/repos/' + repo, 'gh-stars:' + repo, (d) => ({ stars: d.stargazers_count }))
            .then((d) => {
                if (typeof d.stars !== 'number') return;
                live.add(repo);
                applyStars(repo, d.stars);
            })
            .catch(() => { /* fall back to the daily snapshot */ })
    ));

    // ---------- Google Scholar (+ daily star snapshot) ----------
    const gsEls = document.querySelectorAll('[data-gs]');
    gsEls.forEach((el) => countUp(el, Number(el.dataset.fallback), fmtFull));

    const snapshot = cachedFetch(SCHOLAR_JSON, 'gs-data', (d) => d)
        .then((d) => {
            gsEls.forEach((el) => {
                const v = d[el.dataset.gs];
                if (typeof v === 'number' && v > 0) setValue(el, v, fmtFull);
            });

            if (d.updated) {
                const when = new Date(d.updated).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
                document.querySelectorAll('[data-gs-updated]').forEach((el) => {
                    el.textContent = 'Google Scholar · updated ' + when;
                });
            }

            const pubs = Array.isArray(d.publications) ? d.publications : Object.values(d.publications || {});
            document.querySelectorAll('[data-cite]').forEach((el) => {
                const key = el.dataset.cite.toLowerCase();
                let best = 0;
                pubs.forEach((p) => {
                    if ((p.title || '').toLowerCase().includes(key)) best = Math.max(best, p.citations || 0);
                });
                if (best > 0) {
                    el.textContent = fmtFull(best);
                    reveal(el);
                }
            });

            Object.entries(d.stars || {}).forEach(([repo, n]) => {
                if (!live.has(repo) && typeof n === 'number' && repos.includes(repo)) applyStars(repo, n);
            });
        })
        .catch(() => { /* keep fallback */ });

    Promise.allSettled([liveStars, snapshot]).then(() => {
        totalEls.forEach((el) => setValue(el, sumStars(), fmtShort));
    });
})();
