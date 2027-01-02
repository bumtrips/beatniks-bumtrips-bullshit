// Episode player: ?t= deep-links, resume memory, speed/seek, MediaSession, sticky mini-player.
(function playerController() {
  var RATES = [1, 1.25, 1.5, 2];
  var KEY_RATE = 'bbb.rate', KEY_LAST = 'bbb.last', POS_PREFIX = 'bbb.pos.';
  function storeGet(k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } }
  function storeSet(k, v) { try { window.localStorage.setItem(k, v); } catch (e) {} }
  function storeDel(k) { try { window.localStorage.removeItem(k); } catch (e) {} }

  function parseTimeParam(val) {
    if (!val) return 0;
    if (/^\d+$/.test(val)) return parseInt(val, 10);
    var m = val.match(/^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s?)?$/i);
    return m ? (parseInt(m[1] || '0', 10) * 3600 + parseInt(m[2] || '0', 10) * 60 + parseInt(m[3] || '0', 10)) : 0;
  }
  function formatTimeParam(secs) {
    var s = Math.max(0, Math.floor(secs)), h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
    return (h > 0 ? h + 'h' : '') + (m > 0 || h > 0 ? m + 'm' : '') + r + 's';
  }
  function formatClock(secs) {
    var s = Math.max(0, Math.floor(secs)), h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
    var pad = function (n) { return n < 10 ? '0' + n : String(n); };
    return h > 0 ? (h + ':' + pad(m) + ':' + pad(r)) : (m + ':' + pad(r));
  }
  function fallbackCopy(text, done) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.className = 'sr-only';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); done(); } catch (e) {}
    document.body.removeChild(ta);
  }
  function copyText(text, statusEl, msg) {
    function done() {
      if (!statusEl) return;
      statusEl.textContent = msg;
      setTimeout(function () { statusEl.textContent = ''; }, 2400);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done).catch(function () { fallbackCopy(text, done); });
    } else {
      fallbackCopy(text, done);
    }
  }

  var rate = parseFloat(storeGet(KEY_RATE) || '1');
  if (RATES.indexOf(rate) < 0) rate = 1;
  function applyRateTo(el) { if (el) try { el.playbackRate = rate; } catch (e) {} }
  function syncSpeedBtns() {
    var btns = document.querySelectorAll('[data-speed-btn]');
    for (var i = 0; i < btns.length; i++) {
      btns[i].textContent = rate + '\u00D7';
      btns[i].setAttribute('aria-label', 'Playback speed ' + rate + 'x \u2014 click to change');
    }
  }
  function seekAudio(el, delta) {
    if (!el || !el.getAttribute('src')) return;
    var next = Math.max(0, (el.currentTime || 0) + delta);
    if (isFinite(el.duration)) next = Math.min(el.duration, next);
    el.currentTime = next;
  }
  function setMediaSession(title, num, el) {
    if (!('mediaSession' in navigator) || typeof MediaMetadata === 'undefined') return;
    try {
      navigator.mediaSession.metadata = new MediaMetadata({
        title: (num ? '\u2116 ' + num + ' \u00B7 ' : '') + (title || 'Episode'),
        artist: 'Beatniks, Bumtrips, Bullshit', album: 'bumtrips.com'
      });
      navigator.mediaSession.setActionHandler('play', function () { el.play().catch(function () {}); });
      navigator.mediaSession.setActionHandler('pause', function () { el.pause(); });
      navigator.mediaSession.setActionHandler('seekbackward', function () { seekAudio(el, -15); });
      navigator.mediaSession.setActionHandler('seekforward', function () { seekAudio(el, 15); });
    } catch (e) {}
  }
  function saveProgress(meta, el) {
    if (!meta || !meta.slug || !el) return;
    var t = Math.floor(el.currentTime || 0), dur = el.duration;
    if (t < 5 || (isFinite(dur) && dur > 0 && t / dur >= 0.95)) { storeDel(POS_PREFIX + meta.slug); return; }
    storeSet(POS_PREFIX + meta.slug, String(t));
    if (meta.src) {
      storeSet(KEY_LAST, JSON.stringify({
        slug: meta.slug, title: meta.title || 'Episode', num: meta.num || '',
        src: meta.src, url: meta.url || '', time: t
      }));
    }
  }
  function seekWhenReady(el, sec, onDone) {
    if (!sec || sec <= 0) return;
    var go = function () {
      if (!isFinite(el.duration) || sec < el.duration) { el.currentTime = sec; if (onDone) onDone(); }
    };
    if (el.readyState >= 1) go();
    else {
      if (el.preload === 'none') { el.preload = 'metadata'; el.load(); }
      el.addEventListener('loadedmetadata', go, { once: true });
    }
  }

  var epAudio = document.querySelector('[data-ep-audio]');
  var mini = document.getElementById('mini-player');
  var miniTitle = document.getElementById('mini-player-title');
  var miniAudio = document.getElementById('mini-player-audio');
  var miniClose = document.getElementById('mini-player-close');
  var heroAudio = document.querySelector('.featured-ep-audio');
  var currentMeta = null, lastSaveTs = 0;

  function activeAudio() {
    if (epAudio) return epAudio;
    if (miniAudio && mini && !mini.hidden && miniAudio.getAttribute('src')) return miniAudio;
    return (heroAudio && !heroAudio.paused) ? heroAudio : (heroAudio || miniAudio || null);
  }
  function syncPlayButtons() {
    var btns = document.querySelectorAll('[data-play-src]');
    var playingSrc = (miniAudio && !miniAudio.paused) ? miniAudio.getAttribute('src') : '';
    for (var i = 0; i < btns.length; i++) {
      var on = !!(playingSrc && btns[i].getAttribute('data-play-src') === playingSrc);
      btns[i].setAttribute('aria-pressed', on ? 'true' : 'false');
      btns[i].textContent = on ? '\u275A\u275A Pause' : '\u25B6 Play';
    }
  }
  function wireRateAndSave(el, getMeta) {
    if (!el) return;
    applyRateTo(el);
    el.addEventListener('play', function () {
      applyRateTo(el);
      var m = getMeta();
      if (m) setMediaSession(m.title, m.num, el);
      syncPlayButtons();
    });
    el.addEventListener('pause', function () { saveProgress(getMeta(), el); syncPlayButtons(); });
    el.addEventListener('timeupdate', function () {
      var now = Date.now();
      if (now - lastSaveTs >= 5000) { lastSaveTs = now; saveProgress(getMeta(), el); }
    });
    el.addEventListener('ended', function () {
      var m = getMeta();
      if (m && m.slug) storeDel(POS_PREFIX + m.slug);
      syncPlayButtons();
    });
  }

  if (epAudio) {
    var epSlug = epAudio.getAttribute('data-ep-slug') || '';
    var epH1 = document.querySelector('h1');
    var epMeta = { slug: epSlug, title: epH1 ? epH1.textContent.trim() : 'Episode', num: '', src: epAudio.getAttribute('src') || '', url: window.location.pathname };
    var statusEl = document.querySelector('.ep-copy-status');
    var startSec = parseTimeParam(new URLSearchParams(window.location.search).get('t') || '');
    var savedSec = epSlug ? parseInt(storeGet(POS_PREFIX + epSlug) || '0', 10) : 0;
    if (startSec > 0) seekWhenReady(epAudio, startSec);
    else if (savedSec >= 5) seekWhenReady(epAudio, savedSec, function () { if (statusEl) statusEl.textContent = 'Resumed at ' + formatClock(savedSec); });
    var copyLinkBtn = document.querySelector('[data-copy-link]');
    var copyTimeBtn = document.querySelector('[data-copy-time]');
    var baseUrl = window.location.origin + window.location.pathname;
    if (copyLinkBtn) copyLinkBtn.addEventListener('click', function () { copyText(baseUrl, statusEl, 'Link copied'); });
    if (copyTimeBtn) {
      var syncTimeBtn = function () { copyTimeBtn.disabled = !(epAudio.currentTime >= 1); };
      epAudio.addEventListener('timeupdate', syncTimeBtn);
      epAudio.addEventListener('seeked', syncTimeBtn);
      copyTimeBtn.addEventListener('click', function () {
        var t = formatTimeParam(epAudio.currentTime || 0);
        copyText(baseUrl + '?t=' + t, statusEl, 'Copied at ' + t);
      });
    }
    wireRateAndSave(epAudio, function () { return epMeta; });
  }

  document.addEventListener('click', function (e) {
    var t = e.target && e.target.closest ? e.target : null;
    if (!t) return;
    var seekBtn = t.closest('[data-seek]');
    if (seekBtn) { seekAudio(activeAudio(), parseInt(seekBtn.getAttribute('data-seek') || '0', 10)); return; }
    if (t.closest('[data-speed-btn]')) {
      rate = RATES[(RATES.indexOf(rate) + 1) % RATES.length];
      storeSet(KEY_RATE, String(rate));
      applyRateTo(epAudio); applyRateTo(miniAudio); applyRateTo(heroAudio);
      syncSpeedBtns();
    }
  });
  syncSpeedBtns();
  if (!mini || !miniTitle || !miniAudio || !miniClose) return;

  function playInMini(ep, startSec) {
    if (!ep || !ep.src) return;
    if (heroAudio && !heroAudio.paused) heroAudio.pause();
    currentMeta = { slug: ep.slug || '', title: ep.title || 'Episode', num: ep.num || '', src: ep.src, url: ep.url || '#episodes' };
    miniTitle.textContent = (ep.num ? '\u2116\u00A0' + ep.num + ' \u00B7 ' : '') + (ep.title || 'Episode');
    miniTitle.href = currentMeta.url;
    var sameSrc = miniAudio.getAttribute('src') === ep.src;
    if (!sameSrc) miniAudio.setAttribute('src', ep.src);
    mini.hidden = false;
    document.body.classList.add('has-mini-player');
    var resumeAt = (typeof startSec === 'number' && startSec > 0) ? startSec : (ep.slug ? parseInt(storeGet(POS_PREFIX + ep.slug) || '0', 10) : 0);
    if (!sameSrc && resumeAt >= 5) seekWhenReady(miniAudio, resumeAt);
    applyRateTo(miniAudio);
    miniAudio.play().catch(function () {});
  }
  window.bbbPlayEpisode = playInMini;
  wireRateAndSave(miniAudio, function () { return currentMeta; });
  if (heroAudio) heroAudio.addEventListener('play', function () { if (!miniAudio.paused) miniAudio.pause(); applyRateTo(heroAudio); });

  document.addEventListener('click', function (e) {
    var btn = e.target && e.target.closest ? e.target.closest('[data-play-src]') : null;
    if (!btn) return;
    var src = btn.getAttribute('data-play-src');
    if (miniAudio.getAttribute('src') === src && !mini.hidden) {
      if (miniAudio.paused) miniAudio.play().catch(function () {}); else miniAudio.pause();
      return;
    }
    playInMini({ src: src, title: btn.getAttribute('data-play-title') || 'Episode', num: btn.getAttribute('data-play-num') || '', url: btn.getAttribute('data-play-url') || '#episodes', slug: btn.getAttribute('data-play-slug') || '' });
  });
  miniClose.addEventListener('click', function () {
    saveProgress(currentMeta, miniAudio);
    miniAudio.pause();
    miniAudio.removeAttribute('src');
    miniAudio.load();
    mini.hidden = true;
    document.body.classList.remove('has-mini-player');
    syncPlayButtons();
  });

  var resumeSlot = document.getElementById('resume-slot');
  if (resumeSlot) {
    try {
      var last = JSON.parse(storeGet(KEY_LAST) || 'null');
      var savedPos = (last && last.slug) ? parseInt(storeGet(POS_PREFIX + last.slug) || '0', 10) : 0;
      if (last && last.src && savedPos >= 5) {
        var rBtn = document.createElement('button');
        rBtn.type = 'button';
        rBtn.className = 'resume-btn';
        rBtn.textContent = '\u25B6 Resume ' + (last.num ? '\u2116 ' + last.num + ' \u00B7 ' : '') + formatClock(savedPos) + ' \u2014 ' + (last.title || 'Episode');
        rBtn.addEventListener('click', function () { playInMini(last, savedPos); });
        resumeSlot.textContent = '';
        resumeSlot.appendChild(rBtn);
        resumeSlot.hidden = false;
      }
    } catch (e) {}
  }
})();
