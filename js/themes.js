// Theme cycling — auto-rotate timer (30–60s), scroll-triggered swaps
// (300px cumulative with 15s cooldown), manual ↻ cycle, persistence, and
// Auto/Lock control. Both auto triggers are paused when locked or reduced-motion.
(function themes() {
  var THEMES = [
    'cyber', 'zine', 'radio', 'desert', 'temple', 'brutalist',
    'berlin', 'cassette', 'noir', 'acidpaper'
  ];
  var TRIP_MS = 720;
  var AUTO_MIN_MS = 30000;
  var AUTO_RAND_MS = 30000;
  var SCROLL_THRESHOLD_PX = 300;
  var SCROLL_COOLDOWN_MS = 15000;
  var KEY_THEME = 'bbb.theme';
  var KEY_AUTO = 'bbb.auto';
  var KEY_ASTRAL = 'bbb.astral';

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
  if (storeGet(KEY_ASTRAL) === '1' || savedTheme === 'astral') {
    if (THEMES.indexOf('astral') < 0) THEMES.push('astral');
  }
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

  // Single-slot Google Fonts loader: keeps only the active theme's faces
  // attached so cycling themes releases unused font memory (cached on revisit).
  var THEME_FONT_URLS = {
    cyber: 'https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@700;900&family=Inter:wght@400&family=Space+Mono:wght@400;700&display=swap',
    radio: 'https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&display=swap',
    zine: 'https://fonts.googleapis.com/css2?family=Special+Elite&family=Crimson+Pro:wght@400&display=swap',
    desert: 'https://fonts.googleapis.com/css2?family=Yeseva+One&family=Source+Sans+3:wght@400&display=swap',
    temple: 'https://fonts.googleapis.com/css2?family=Cinzel:wght@500;700&family=Cormorant+Garamond:wght@400&display=swap',
    berlin: 'https://fonts.googleapis.com/css2?family=Oswald:wght@700&family=IBM+Plex+Sans:wght@400&family=IBM+Plex+Mono:wght@400;700&display=swap',
    cassette: 'https://fonts.googleapis.com/css2?family=Fraunces:wght@700;900&family=DM+Sans:wght@400&family=Space+Mono:wght@400;700&display=swap',
    noir: 'https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,700;1,700&family=Libre+Baskerville:wght@400&family=Space+Mono:wght@400;700&display=swap',
    acidpaper: 'https://fonts.googleapis.com/css2?family=Syne:wght@700;800&family=Inter:wght@400&family=Space+Mono:wght@400;700&display=swap',
    astral: 'https://fonts.googleapis.com/css2?family=Syne:wght@700;800&family=Inter:wght@400&family=Space+Mono:wght@400;700&display=swap'
  };
  function ensureThemeFonts(theme) {
    var url = THEME_FONT_URLS[theme] || '';
    var link = document.getElementById('theme-fonts');
    if (!url) {
      if (link && link.parentNode) link.parentNode.removeChild(link);
      return;
    }
    if (!link) {
      link = document.createElement('link');
      link.id = 'theme-fonts';
      link.rel = 'stylesheet';
      link.crossOrigin = 'anonymous';
      link.href = url;
      document.head.appendChild(link);
    } else if (link.getAttribute('href') !== url) {
      link.href = url;
    }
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

  if (!reduce) {
    var lastY = window.scrollY || 0;
    var accum = 0;
    var lastScrollSwap = 0;
    window.addEventListener('scroll', function () {
      var y = window.scrollY;
      if (!autoEnabled) {
        lastY = y;
        accum = 0;
        return;
      }
      accum += Math.abs(y - lastY);
      lastY = y;
      var now = Date.now();
      if (accum >= SCROLL_THRESHOLD_PX && (now - lastScrollSwap) >= SCROLL_COOLDOWN_MS) {
        accum = 0;
        lastScrollSwap = now;
        apply(pickRandomNext(), true);
      }
    }, { passive: true });
  }

  document.addEventListener('visibilitychange', function () {
    if (document.hidden) {
      clearAuto();
    } else {
      scheduleAuto();
    }
  });

  window.addEventListener('bbb:konami', function () {
    storeSet(KEY_ASTRAL, '1');
    if (THEMES.indexOf('astral') < 0) THEMES.push('astral');
    autoEnabled = false;
    storeSet(KEY_AUTO, 'off');
    storeSet(KEY_THEME, 'astral');
    apply(THEMES.indexOf('astral'), true);
  });

  apply(idx, false);
})();
