// Theme cycling + persistence + Auto/Lock control.
// Scroll-triggered theme flips are intentionally disabled so reading and
// audio scrubbing never get interrupted by sudden light/dark inversions.
(function themes() {
  var THEMES = ['cyber', 'zine', 'radio', 'desert', 'temple', 'brutalist'];
  var TRIP_MS = 720;
  var AUTO_MIN_MS = 30000;
  var AUTO_RAND_MS = 30000;
  var KEY_THEME = 'bbb.theme';
  var KEY_AUTO = 'bbb.auto';

  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var root = document.documentElement;
  var autoTimer = null;

  function storeGet(k) {
    try { return window.localStorage.getItem(k); } catch (e) { return null; }
  }
  function storeSet(k, v) {
    try { window.localStorage.setItem(k, v); } catch (e) {}
  }

  var savedTheme = storeGet(KEY_THEME);
  var idx = savedTheme ? THEMES.indexOf(savedTheme) : 0;
  if (idx < 0) idx = 0;

  var savedAuto = storeGet(KEY_AUTO);
  var autoEnabled = !reduce && (savedAuto === null ? true : savedAuto === 'on');

  function pickRandomNext() {
    if (THEMES.length <= 1) return 0;
    var next;
    do { next = Math.floor(Math.random() * THEMES.length); }
    while (next === idx);
    return next;
  }

  // Lazy-load the Google Fonts URL that covers a theme's typography.
  // Cyber (and Space Mono used by radio) already load eagerly in <head>.
  var fontLoadUrls = {};
  function ensureThemeFonts(theme) {
    var url;
    if (theme === 'zine') {
      url = 'https://fonts.googleapis.com/css2?family=Special+Elite&family=Crimson+Pro:wght@400&display=swap';
    } else if (theme === 'desert') {
      url = 'https://fonts.googleapis.com/css2?family=Yeseva+One&family=Source+Sans+3:wght@400&display=swap';
    } else if (theme === 'temple') {
      url = 'https://fonts.googleapis.com/css2?family=Cinzel:wght@500;700&family=Cormorant+Garamond:wght@400&display=swap';
    } else {
      return;
    }
    if (fontLoadUrls[url]) return;
    fontLoadUrls[url] = true;
    var l = document.createElement('link');
    l.rel = 'stylesheet';
    l.href = url;
    l.crossOrigin = 'anonymous';
    document.head.appendChild(l);
  }

  var cycleBtn = document.getElementById('theme-cycle');
  var autoBtn = document.getElementById('theme-auto');

  function syncControls() {
    var name = THEMES[idx];
    if (cycleBtn) {
      var label = 'Theme: ' + name + ' — cycle to next theme';
      cycleBtn.setAttribute('aria-label', label);
      cycleBtn.setAttribute('title', label);
    }
    root.setAttribute('data-auto', autoEnabled ? 'on' : 'off');
    if (autoBtn) {
      if (reduce) {
        autoBtn.hidden = true;
      } else {
        autoBtn.hidden = false;
        autoBtn.setAttribute('aria-pressed', autoEnabled ? 'true' : 'false');
        autoBtn.textContent = autoEnabled ? 'AUTO' : 'LOCK';
        autoBtn.setAttribute(
          'aria-label',
          autoEnabled
            ? 'Auto theme rotation and flashes: on — click to lock'
            : 'Auto theme rotation and flashes: locked — click to enable'
        );
      }
    }
  }

  function clearAuto() {
    if (autoTimer) {
      clearTimeout(autoTimer);
      autoTimer = null;
    }
  }

  function scheduleAuto() {
    clearAuto();
    if (reduce || !autoEnabled || document.hidden) return;
    var delay = AUTO_MIN_MS + Math.random() * AUTO_RAND_MS;
    autoTimer = setTimeout(function () {
      apply(pickRandomNext(), true);
    }, delay);
  }

  function apply(nextIdx, withTrip) {
    idx = ((nextIdx % THEMES.length) + THEMES.length) % THEMES.length;
    if (withTrip && !reduce) {
      root.classList.add('tripping');
      setTimeout(function () { root.classList.remove('tripping'); }, TRIP_MS);
    }
    root.setAttribute('data-theme', THEMES[idx]);
    ensureThemeFonts(THEMES[idx]);
    syncControls();
    scheduleAuto();
  }

  if (cycleBtn) {
    cycleBtn.addEventListener('click', function () {
      // Manual pick switches sequentially and locks auto-rotation so the choice sticks.
      autoEnabled = false;
      storeSet(KEY_AUTO, 'off');
      var next = (idx + 1) % THEMES.length;
      storeSet(KEY_THEME, THEMES[next]);
      apply(next, true);
    });
  }

  if (autoBtn) {
    autoBtn.addEventListener('click', function () {
      if (reduce) return;
      autoEnabled = !autoEnabled;
      storeSet(KEY_AUTO, autoEnabled ? 'on' : 'off');
      if (!autoEnabled) storeSet(KEY_THEME, THEMES[idx]);
      syncControls();
      if (autoEnabled) {
        scheduleAuto();
      } else {
        clearAuto();
      }
    });
  }

  document.addEventListener('visibilitychange', function () {
    if (document.hidden) {
      clearAuto();
    } else {
      scheduleAuto();
    }
  });

  apply(idx, false);
})();
