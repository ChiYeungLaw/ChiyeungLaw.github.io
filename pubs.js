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

// BibTeX: copy this paper's entry (stored on its button) to the clipboard.
// It copies synchronously inside the click, so it also works in Safari and
// when the page is opened as a local file. If copying is blocked, the entry
// is shown in a small box to copy by hand.
(function () {
    const buttons = Array.from(document.querySelectorAll('.pub-bib'));
    if (!buttons.length) return;

    function legacyCopy(text) {
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.setAttribute('readonly', '');
        ta.style.cssText = 'position:fixed;top:-1000px;opacity:0';
        document.body.appendChild(ta);
        ta.select();
        let ok = false;
        try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
        ta.remove();
        return ok;
    }

    function showBox(btn, text) {
        let box = btn.parentElement.querySelector('.bib-box');
        if (!box) {
            box = document.createElement('textarea');
            box.className = 'bib-box';
            box.readOnly = true;
            box.rows = Math.min(14, text.split('\n').length + 3);
            btn.parentElement.appendChild(box);
        }
        box.value = text;
        box.focus();
        box.select();
        box.scrollTop = 0;
    }

    function done(btn) {
        const label = btn.lastChild;
        label.textContent = 'Copied';
        btn.classList.add('done');
        setTimeout(() => { label.textContent = 'BibTeX'; btn.classList.remove('done'); }, 1600);
    }

    buttons.forEach((btn) => btn.addEventListener('click', () => {
        const text = btn.dataset.bib || '';
        if (!text) return;
        if (navigator.clipboard && window.isSecureContext) {
            navigator.clipboard.writeText(text).then(
                () => done(btn),
                () => (legacyCopy(text) ? done(btn) : showBox(btn, text))
            );
        } else if (legacyCopy(text)) {
            done(btn);
        } else {
            showBox(btn, text);
        }
    }));
})();
