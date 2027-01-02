// 1. Typewriter effect on the hero tagline — cycles through curated quotes.
(function typewriter() {
  var el = document.getElementById('tagline-typewriter');
  if (!el) return;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var QUOTES = [
    'Your secret audio dose of acid.',
    'The moment spirit makes its wild plunge into matter.',
    'Raw sounds, real voices, and the rhythm of thought.',
    'Field-recorded transmissions from Berlin \u21C4 Santa Cruz.',
    'Mysticism, poetry, art, music, total bullshit.',
    'How do you know when a place is alive?',
    'There are adventures around the world and other dimensions.',
    'An hour and a half on warm stone.',
    'Bats in the rafters. Pyramid power. Love you.',
    'You cannot know everything. But you can know what is inside.',
    'We record the future through fresh poetry.',
    'Listen at your own risk.'
  ];

  if (reduce) {
    el.textContent = QUOTES[0];
    return;
  }

  var qIdx = 0;
  var i = el.textContent ? el.textContent.length : 0;
  var erasing = i > 0;
  var pendingTimer = null;

  function tick() {
    pendingTimer = null;
    if (document.hidden) return;
    var text = QUOTES[qIdx];
    if (!erasing) {
      if (i <= text.length) {
        el.textContent = text.slice(0, i);
        i++;
        pendingTimer = setTimeout(tick, 38 + Math.random() * 60);
      } else {
        erasing = true;
        pendingTimer = setTimeout(tick, 4200);
      }
    } else {
      if (i > 0) {
        el.textContent = text.slice(0, i - 1);
        i--;
        pendingTimer = setTimeout(tick, 18);
      } else {
        erasing = false;
        qIdx = (qIdx + 1) % QUOTES.length;
        pendingTimer = setTimeout(tick, 300);
      }
    }
  }

  document.addEventListener('visibilitychange', function () {
    if (!document.hidden && !pendingTimer) {
      pendingTimer = setTimeout(tick, 300);
    }
  });

  if (erasing) {
    pendingTimer = setTimeout(tick, 4200);
  } else {
    tick();
  }
})();

// 2. Konami code easter egg: unlocks secret "astral" theme + message.
(function konami() {
  var seq = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight', 'b', 'a'];
  var buf = [];
  var msg = document.getElementById('konami-msg');
  window.addEventListener('keydown', function (e) {
    if (!e.key) return;
    var k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    buf.push(k);
    if (buf.length > seq.length) buf.shift();
    if (buf.join(',') === seq.join(',')) {
      buf = [];
      try {
        window.dispatchEvent(new CustomEvent('bbb:konami'));
      } catch (err) {}
      if (msg) {
        msg.textContent = '\u21B3 astral frequency unlocked \u00B7 carry the signal';
        msg.classList.add('show');
        setTimeout(function () { msg.classList.remove('show'); msg.textContent = ''; }, 4200);
      }
    }
  });
})();

// Helper: run a periodic callback only when tab is visible and AUTO mode is on.
function scheduleAutoEffect(initialMs, minMs, randMs, fn) {
  var timer = null;
  function schedule(delay) {
    if (timer) clearTimeout(timer);
    if (document.hidden) { timer = null; return; }
    timer = setTimeout(function () {
      timer = null;
      if (!document.hidden && document.documentElement.getAttribute('data-auto') === 'on') fn();
      schedule(minMs + Math.random() * randMs);
    }, delay);
  }
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) {
      if (timer) { clearTimeout(timer); timer = null; }
    } else if (!timer) {
      schedule(minMs * 0.5 + Math.random() * randMs * 0.5);
    }
  });
  schedule(initialMs);
}

// 3. Rare transmission glitch — gated behind AUTO mode and reduced-motion.
(function glitch() {
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  scheduleAutoEffect(9000, 18000, 32000, function () {
    document.body.classList.add('glitch-on');
    setTimeout(function () { document.body.classList.remove('glitch-on'); }, 110);
  });
})();

// 4. Acid flashbacks — rare full-page colour invert (gated behind AUTO mode).
(function acid() {
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  scheduleAutoEffect(14000, 28000, 38000, function () {
    document.body.classList.add('acid-on');
    setTimeout(function () { document.body.classList.remove('acid-on'); }, 720);
  });
})();

// 5. "Receiving" ticker — lazily creates DOM node only when first toast fires.
(function receiving() {
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var listEl = document.querySelector('[data-ep-count]');
  var epCount = (listEl && listEl.getAttribute('data-ep-count')) || '';
  var phrases = [
    'RECEIVING \u00B7 BERLIN \u2194 SANTA CRUZ',
    epCount ? ('DECODING \u00B7 ' + epCount + ' transmissions') : 'DECODING \u00B7 ARCHIVE STREAM',
    'CARRIER \u00B7 ON THE AIR',
    'SIGNAL \u00B7 LOCKED',
    'SCANNING \u00B7 FIELD FREQ',
    'LISTENING \u00B7 SPIRIT IN THE WIRE'
  ];
  var node = null;
  scheduleAutoEffect(5500, 7000, 9000, function () {
    if (!node) {
      node = document.createElement('div');
      node.className = 'receiving';
      node.setAttribute('aria-hidden', 'true');
      document.body.appendChild(node);
    }
    node.textContent = '\u21B3 ' + phrases[Math.floor(Math.random() * phrases.length)];
    node.classList.add('show');
    setTimeout(function () { node.classList.remove('show'); }, 1800);
  });
})();

// 6. Live Berlin <-> Santa Cruz field clock in the hero metadata.
(function fieldClock() {
  var el = document.getElementById('field-clock');
  if (!el || typeof Intl === 'undefined' || !Intl.DateTimeFormat) return;
  var fmtBerlin;
  var fmtSC;
  try {
    fmtBerlin = new Intl.DateTimeFormat('en-GB', {
      timeZone: 'Europe/Berlin', hour: '2-digit', minute: '2-digit', hour12: false
    });
    fmtSC = new Intl.DateTimeFormat('en-GB', {
      timeZone: 'America/Los_Angeles', hour: '2-digit', minute: '2-digit', hour12: false
    });
  } catch (e) {
    return;
  }
  function update() {
    if (document.hidden) return;
    var now = new Date();
    el.textContent = 'BER ' + fmtBerlin.format(now) + ' \u21C4 SC ' + fmtSC.format(now);
  }
  update();
  setInterval(update, 60000);
  document.addEventListener('visibilitychange', update);
})();
