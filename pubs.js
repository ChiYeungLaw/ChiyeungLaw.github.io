// Publications page: Selected / All toggle and topic filters.
(function () {
    const list = document.getElementById('pub-list');
    if (!list) return;

    const items = Array.from(list.querySelectorAll('.pub'));
    const total = items.length;
    const countEl = document.getElementById('pubs-count');
    const emptyEl = document.getElementById('pubs-empty');
    const segBtns = Array.from(document.querySelectorAll('.seg-btn'));
    const topicBtns = Array.from(document.querySelectorAll('.topic'));

    let view = 'selected';
    let topic = 'all';

    function apply() {
        let shown = 0;
        items.forEach((li) => {
            const inView = view === 'all' || li.hasAttribute('data-selected');
            const topics = (li.dataset.topics || '').split(/\s+/);
            const inTopic = topic === 'all' || topics.includes(topic);
            const show = inView && inTopic;
            li.hidden = !show;
            if (show) shown += 1;
        });
        if (countEl) countEl.textContent = shown + ' of ' + total + ' papers';
        if (emptyEl) emptyEl.hidden = shown !== 0;
    }

    segBtns.forEach((btn) => btn.addEventListener('click', () => {
        view = btn.dataset.view;
        segBtns.forEach((b) => b.classList.toggle('active', b === btn));
        apply();
    }));

    topicBtns.forEach((btn) => btn.addEventListener('click', () => {
        topic = btn.dataset.topic;
        topicBtns.forEach((b) => b.classList.toggle('active', b === btn));
        apply();
    }));

    apply();
})();

// BibTeX: copy one entry from publications.bib to the clipboard.
(function () {
    const buttons = Array.from(document.querySelectorAll('.pub-bib'));
    if (!buttons.length) return;
    let entries = null;

    async function load() {
        if (entries) return entries;
        const text = await fetch('publications.bib').then((r) => r.text());
        entries = {};
        text.split(/\n(?=@)/).forEach((chunk) => {
            const m = chunk.match(/^@\w+\{([^,]+),/);
            if (m) entries[m[1]] = chunk.trim();
        });
        return entries;
    }

    buttons.forEach((btn) => btn.addEventListener('click', async () => {
        const label = btn.lastChild;
        try {
            const all = await load();
            const entry = all[btn.dataset.bibkey];
            if (!entry) throw new Error('missing');
            await navigator.clipboard.writeText(entry);
            label.textContent = 'Copied';
            btn.classList.add('done');
        } catch (e) {
            window.open('publications.bib', '_blank');
            return;
        }
        setTimeout(() => { label.textContent = 'BibTeX'; btn.classList.remove('done'); }, 1600);
    }));
})();
