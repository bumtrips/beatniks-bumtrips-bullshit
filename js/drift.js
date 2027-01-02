// Shortwave "Drift" — tune to a random unplayed episode across the archive.
(function shortwaveDrift() {
  var btns = document.querySelectorAll('[data-drift-btn]');
  if (!btns.length) return;

  var root = document.body.getAttribute('data-root') || '/';
  if (root && root.charAt(root.length - 1) !== '/') root += '/';
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var cache = null;
  var loading = null;
  var seen = {};

  function slugify(title) {
    return (title || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || 'episode';
  }

  function padNum(n) {
    var s = String(n);
    while (s.length < 3) s = '0' + s;
    return s;
  }

  function loadEpisodes() {
    if (cache) return Promise.resolve(cache);
    if (loading) return loading;
    loading = fetch(root + 'data/parsed_episodes.json')
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (data) {
        var eps = (data && data.episodes) || [];
        var total = eps.length;
        cache = eps.map(function (ep, idx) {
          var slug = ep.slug || slugify(ep.title);
          return {
            title: ep.title || '(untitled)',
            slug: slug,
            num: padNum(total - idx),
            src: ep.audio || '',
            url: root + 'episodes/' + slug + '/'
          };
        });
        loading = null;
        return cache;
      })
      .catch(function (err) {
        loading = null;
        throw err;
      });
    return loading;
  }

  function pickRandom(list) {
    var pool = list.filter(function (e) { return !seen[e.slug]; });
    if (!pool.length) {
      seen = {};
      pool = list;
    }
    var pick = pool[Math.floor(Math.random() * pool.length)];
    seen[pick.slug] = true;
    return pick;
  }

  function launch(btn, ep) {
    var navOnly = btn.getAttribute('data-drift-nav') === 'true';
    if (!navOnly && window.bbbPlayEpisode && ep.src) {
      window.bbbPlayEpisode(ep);
      return;
    }
    window.location.href = ep.url;
  }

  function onDriftClick(btn) {
    var origLabel = btn.getAttribute('data-orig-label') || btn.textContent;
    btn.setAttribute('data-orig-label', origLabel);
    btn.disabled = true;
    btn.classList.add('drift-scanning');

    loadEpisodes().then(function (list) {
      if (!list.length) throw new Error('Empty');
      var pick = pickRandom(list);
      if (reduce) {
        btn.disabled = false;
        btn.classList.remove('drift-scanning');
        btn.textContent = origLabel;
        launch(btn, pick);
        return;
      }
      var steps = 0;
      var maxSteps = 7;
      var timer = setInterval(function () {
        steps++;
        var freq = (88 + Math.random() * 20).toFixed(1);
        btn.textContent = 'TUNING ' + freq + ' FM\u2026';
        if (steps >= maxSteps) {
          clearInterval(timer);
          btn.disabled = false;
          btn.classList.remove('drift-scanning');
          btn.textContent = origLabel;
          launch(btn, pick);
        }
      }, 75);
    }).catch(function () {
      btn.disabled = false;
      btn.classList.remove('drift-scanning');
      btn.textContent = origLabel;
      window.location.href = root + 'episodes/';
    });
  }

  for (var i = 0; i < btns.length; i++) {
    btns[i].addEventListener('click', function () { onDriftClick(this); });
  }
})();
