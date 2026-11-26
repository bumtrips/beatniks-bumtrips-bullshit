// Single-episode timestamp deep-linking + share buttons + homepage sticky mini-player.
(function playerController() {
  function parseTimeParam(val) {
    if (!val) return 0;
    if (/^\d+$/.test(val)) return parseInt(val, 10);
    var m = val.match(/^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s?)?$/i);
    if (!m) return 0;
    var h = parseInt(m[1] || '0', 10);
    var min = parseInt(m[2] || '0', 10);
    var s = parseInt(m[3] || '0', 10);
    return h * 3600 + min * 60 + s;
  }

  function formatTimeParam(secs) {
    var s = Math.max(0, Math.floor(secs));
    var h = Math.floor(s / 3600);
    var m = Math.floor((s % 3600) / 60);
    var r = s % 60;
    var out = '';
    if (h > 0) out += h + 'h';
    if (m > 0 || h > 0) out += m + 'm';
    return out + r + 's';
  }

  function copyText(text, statusEl, msg) {
    function done() {
      if (!statusEl) return;
      statusEl.textContent = msg;
      setTimeout(function () { statusEl.textContent = ''; }, 2400);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done).catch(function () {});
      return;
    }
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.left = '-9999px';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); done(); } catch (e) {}
    document.body.removeChild(ta);
  }

  // 1. Episode page deep-link & copy controls
  var epAudio = document.querySelector('[data-ep-audio]');
  if (epAudio) {
    var params = new URLSearchParams(window.location.search);
    var startSec = parseTimeParam(params.get('t') || '');
    if (startSec > 0) {
      var seekNow = function () {
        if (isFinite(epAudio.duration) && startSec < epAudio.duration) {
          epAudio.currentTime = startSec;
        } else if (!isFinite(epAudio.duration)) {
          epAudio.currentTime = startSec;
        }
      };
      if (epAudio.readyState >= 1) {
        seekNow();
      } else {
        epAudio.addEventListener('loadedmetadata', seekNow, { once: true });
      }
    }

    var statusEl = document.querySelector('.ep-copy-status');
    var copyLinkBtn = document.querySelector('[data-copy-link]');
    var copyTimeBtn = document.querySelector('[data-copy-time]');
    var baseUrl = window.location.origin + window.location.pathname;

    if (copyLinkBtn) {
      copyLinkBtn.addEventListener('click', function () {
        copyText(baseUrl, statusEl, 'Link copied');
      });
    }
    if (copyTimeBtn) {
      var syncTimeBtn = function () {
        copyTimeBtn.disabled = !(epAudio.currentTime >= 1);
      };
      epAudio.addEventListener('timeupdate', syncTimeBtn);
      epAudio.addEventListener('seeked', syncTimeBtn);
      copyTimeBtn.addEventListener('click', function () {
        var t = formatTimeParam(epAudio.currentTime || 0);
        copyText(baseUrl + '?t=' + t, statusEl, 'Copied at ' + t);
      });
    }
  }

  // 2. Homepage & archive sticky bottom mini-player
  var mini = document.getElementById('mini-player');
  var miniTitle = document.getElementById('mini-player-title');
  var miniAudio = document.getElementById('mini-player-audio');
  var miniClose = document.getElementById('mini-player-close');
  if (!mini || !miniTitle || !miniAudio || !miniClose) return;

  var heroAudio = document.querySelector('.featured-ep-audio');
  if (heroAudio) {
    heroAudio.addEventListener('play', function () {
      if (!miniAudio.paused) miniAudio.pause();
    });
  }

  document.addEventListener('click', function (e) {
    var btn = e.target && e.target.closest ? e.target.closest('[data-play-src]') : null;
    if (!btn) return;
    var src = btn.getAttribute('data-play-src');
    if (!src) return;
    var title = btn.getAttribute('data-play-title') || 'Episode';
    var num = btn.getAttribute('data-play-num') || '';
    var url = btn.getAttribute('data-play-url') || '#episodes';

    if (heroAudio && !heroAudio.paused) heroAudio.pause();
    miniTitle.textContent = (num ? '\u2116\u00A0' + num + ' \u00B7 ' : '') + title;
    miniTitle.href = url;
    if (miniAudio.getAttribute('src') !== src) {
      miniAudio.setAttribute('src', src);
    }
    mini.hidden = false;
    document.body.classList.add('has-mini-player');
    miniAudio.play().catch(function () {});
  });

  miniClose.addEventListener('click', function () {
    miniAudio.pause();
    miniAudio.removeAttribute('src');
    miniAudio.load();
    mini.hidden = true;
    document.body.classList.remove('has-mini-player');
  });
})();
