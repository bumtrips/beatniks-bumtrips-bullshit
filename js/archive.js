// Shared cached episode loader (deduplicates fetches between archive drawer & Drift).
(function sharedEpisodeLoader() {
  var promise = null;
  function slugify(t) {
    return (t || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || 'episode';
  }
  function fmtDate(pub) {
    if (!pub) return '\u2014';
    var d = new Date(pub);
    return isNaN(d.getTime()) ? (String(pub).slice(0, 10) || '\u2014') : d.toISOString().slice(0, 10);
  }
  function fmtDur(dur) {
    if (!dur) return '\u2014';
    var p = String(dur).split(':');
    if (p.length === 3) {
      var h = parseInt(p[0], 10), m = parseInt(p[1], 10);
      if (!isNaN(h) && !isNaN(m)) return h + 'h ' + (m < 10 ? '0' : '') + m + 'm';
    }
    if (p.length === 2) {
      var mm = parseInt(p[0], 10), ss = parseInt(p[1], 10);
      if (!isNaN(mm) && !isNaN(ss)) return mm + ':' + (ss < 10 ? '0' : '') + ss;
    }
    return dur;
  }
  function padNum(n) { var s = String(n); while (s.length < 3) s = '0' + s; return s; }

  window.bbbLoadEpisodes = function (root) {
    if (promise) return promise;
    var base = root || document.body.getAttribute('data-root') || '/';
    if (base && base.charAt(base.length - 1) !== '/') base += '/';
    promise = fetch(base + 'data/parsed_episodes.json').then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).then(function (parsed) {
      var eps = (parsed && parsed.episodes) || [];
      var total = eps.length;
      return eps.map(function (ep, idx) {
        var num = total - idx, numStr = padNum(num), date = fmtDate(ep.pub);
        var title = ep.title || '(untitled)', slug = ep.slug || slugify(title);
        return {
          title: title, slug: slug, url: base + 'episodes/' + slug + '/',
          audio: ep.audio || '', link: ep.link || '', guid: ep.guid || '',
          numStr: numStr, date: date, dur: fmtDur(ep.duration),
          haystack: (title + ' ' + (ep.excerpt || '') + ' ' + date + ' ' + numStr + ' ' + num).toLowerCase()
        };
      });
    }).catch(function (err) { promise = null; throw err; });
    return promise;
  };
})();

// Lazy-loaded searchable archive drawer over data/parsed_episodes.json.
(function archiveDrawer() {
  var toggleBtn = document.getElementById('archive-toggle');
  var panel = document.getElementById('archive-panel');
  var searchEl = document.getElementById('archive-search');
  var statusEl = document.getElementById('archive-status');
  var listEl = document.getElementById('archive-list');
  var moreBtn = document.getElementById('archive-more');
  if (!toggleBtn || !panel || !searchEl || !statusEl || !listEl || !moreBtn) return;

  var PAGE_SIZE = 25, loaded = false, loading = false;
  var allEps = [], appleMap = {}, filtered = [], shown = 0;

  function makePill(href, label, epTitle) {
    var li = document.createElement('li'), a = document.createElement('a');
    a.href = href; a.rel = 'noopener';
    a.setAttribute('aria-label', 'Listen to "' + epTitle + '" on ' + label);
    var dot = document.createElement('span');
    dot.className = 'ep-plat-dot'; dot.setAttribute('aria-hidden', 'true');
    a.appendChild(dot); a.appendChild(document.createTextNode(label));
    li.appendChild(a);
    return li;
  }
  function makePlayBtn(ep) {
    var li = document.createElement('li'), btn = document.createElement('button');
    btn.type = 'button'; btn.className = 'ep-play-btn';
    btn.setAttribute('data-play-src', ep.audio);
    btn.setAttribute('data-play-title', ep.title);
    btn.setAttribute('data-play-num', ep.numStr);
    btn.setAttribute('data-play-url', ep.url);
    btn.setAttribute('data-play-slug', ep.slug);
    btn.setAttribute('aria-label', 'Play "' + ep.title + '" inline');
    btn.textContent = '\u25B6 Play';
    li.appendChild(btn);
    return li;
  }
  function renderSlice(reset) {
    if (reset) { listEl.textContent = ''; shown = 0; }
    var end = Math.min(shown + PAGE_SIZE, filtered.length);
    var frag = document.createDocumentFragment();
    for (var i = shown; i < end; i++) {
      var ep = filtered[i], li = document.createElement('li');
      li.className = 'archive-item';
      var main = document.createElement('div'); main.className = 'archive-item-main';
      var h3 = document.createElement('h3'); h3.className = 'archive-item-title';
      var link = document.createElement('a');
      link.href = ep.url; link.textContent = '\u2116\u00A0' + ep.numStr + ' \u00B7 ' + ep.title;
      h3.appendChild(link);
      var meta = document.createElement('p'); meta.className = 'archive-item-meta';
      meta.textContent = ep.date + ' \u00B7 ' + ep.dur;
      main.appendChild(h3); main.appendChild(meta); li.appendChild(main);
      var ul = document.createElement('ul'); ul.className = 'ep-platforms';
      ul.setAttribute('aria-label', 'Listen on');
      if (ep.audio) ul.appendChild(makePlayBtn(ep));
      if (ep.link) ul.appendChild(makePill(ep.link, 'Spotify', ep.title));
      var ap = ep.guid ? appleMap[ep.guid] : null;
      if (ap && ap.apple_id && ap.slug) {
        ul.appendChild(makePill(
          'https://podcasts.apple.com/us/podcast/' + encodeURIComponent(ap.slug) +
          '/id1663479533?i=' + encodeURIComponent(ap.apple_id) + '&uo=4',
          'Apple Podcasts', ep.title
        ));
      }
      li.appendChild(ul); frag.appendChild(li);
    }
    listEl.appendChild(frag);
    shown = end;
    statusEl.textContent = filtered.length === 0
      ? 'No episodes match that search.'
      : ('Showing ' + shown + ' of ' + filtered.length + ' episodes.');
    moreBtn.hidden = shown >= filtered.length;
  }
  function matchesAllTerms(hay, terms) {
    for (var i = 0; i < terms.length; i++) if (hay.indexOf(terms[i]) === -1) return false;
    return true;
  }
  function applyFilter() {
    var q = searchEl.value.trim().toLowerCase();
    var terms = q ? q.split(/\s+/).filter(Boolean) : [];
    filtered = terms.length ? allEps.filter(function (ep) { return matchesAllTerms(ep.haystack, terms); }) : allEps;
    renderSlice(true);
  }
  function loadData() {
    if (loaded || loading) return;
    loading = true;
    statusEl.textContent = 'Loading archive\u2026';
    Promise.all([
      window.bbbLoadEpisodes('./'),
      fetch('data/apple_episode_ids.json').then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; })
    ]).then(function (res) {
      allEps = res[0]; appleMap = res[1] || {};
      loaded = true; loading = false;
      applyFilter();
    }).catch(function () {
      loading = false;
      statusEl.textContent = 'Could not load archive data \u2014 use Spotify or RSS above.';
    });
  }
  toggleBtn.addEventListener('click', function () {
    var opening = panel.hidden;
    panel.hidden = !opening;
    toggleBtn.setAttribute('aria-expanded', opening ? 'true' : 'false');
    if (opening) { loadData(); searchEl.focus(); }
  });
  searchEl.addEventListener('input', applyFilter);
  moreBtn.addEventListener('click', function () { renderSlice(false); });
})();

// Static list filter + vibe chips for /episodes/index.html (lazy search cache).
(function staticEpisodesFilter() {
  var input = document.querySelector('[data-static-filter]');
  if (!input) return;
  var list = document.querySelector(input.getAttribute('data-static-filter'));
  if (!list) return;
  var statusEl = document.getElementById('episodes-filter-status');
  var items = Array.prototype.slice.call(list.children);
  var chips = Array.prototype.slice.call(document.querySelectorAll('.vibe-chip[data-vibe]'));
  var activeVibe = 'all';
  var textCache = null;

  function ensureTextCache() {
    if (textCache) return textCache;
    textCache = items.map(function (el) { return (el.textContent || '').toLowerCase(); });
    return textCache;
  }
  function update() {
    var q = input.value.trim().toLowerCase();
    var terms = q ? q.split(/\s+/).filter(Boolean) : [];
    var cache = terms.length ? ensureTextCache() : null;
    var shown = 0;
    for (var i = 0; i < items.length; i++) {
      var tags = ' ' + (items[i].getAttribute('data-ep-tags') || '') + ' ';
      var ok = activeVibe === 'all' || tags.indexOf(' ' + activeVibe + ' ') !== -1;
      if (ok && cache) {
        for (var j = 0; j < terms.length; j++) if (cache[i].indexOf(terms[j]) === -1) { ok = false; break; }
      }
      items[i].hidden = !ok;
      if (ok) shown++;
    }
    if (statusEl) {
      statusEl.textContent = (terms.length || activeVibe !== 'all')
        ? ('Showing ' + shown + ' matching of ' + items.length + ' episodes.')
        : ('Showing all ' + items.length + ' episodes.');
    }
  }
  input.addEventListener('input', update);
  for (var c = 0; c < chips.length; c++) {
    chips[c].addEventListener('click', function () {
      activeVibe = this.getAttribute('data-vibe') || 'all';
      for (var k = 0; k < chips.length; k++) chips[k].setAttribute('aria-pressed', chips[k] === this ? 'true' : 'false');
      update();
    });
  }
})();
