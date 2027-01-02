// Shortwave "Drift" — tune to a random unplayed episode across the archive.
(function shortwaveDrift() {
  var btns = document.querySelectorAll('[data-drift-btn]');
  if (!btns.length) return;

  var root = document.body.getAttribute('data-root') || '/';
  if (root && root.charAt(root.length - 1) !== '/') root += '/';
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var seen = {};

  function loadEpisodes() {
    if (window.bbbLoadEpisodes) return window.bbbLoadEpisodes(root);
    return fetch(root + 'data/parsed_episodes.json').then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).then(function (data) {
      var eps = (data && data.episodes) || [];
      var total = eps.length;
      return eps.map(function (ep, idx) {
        var slug = ep.slug || 'episode';
        return {
          title: ep.title || '(untitled)', slug: slug,
          numStr: String(total - idx), audio: ep.audio || '',
          url: root + 'episodes/' + slug + '/'
        };
      });
    });
  }

  function pickRandom(list) {
    var pool = list.filter(function (e) { return !seen[e.slug]; });
    if (!pool.length) { seen = {}; pool = list; }
    var pick = pool[Math.floor(Math.random() * pool.length)];
    seen[pick.slug] = true;
    return pick;
  }

  function launch(btn, ep) {
    var navOnly = btn.getAttribute('data-drift-nav') === 'true';
    if (!navOnly && window.bbbPlayEpisode && ep.audio) {
      window.bbbPlayEpisode({
        src: ep.audio, title: ep.title, num: ep.numStr, url: ep.url, slug: ep.slug
      });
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
      var timer = setInterval(function () {
        steps++;
        btn.textContent = 'TUNING ' + (88 + Math.random() * 20).toFixed(1) + ' FM\u2026';
        if (steps >= 7) {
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
