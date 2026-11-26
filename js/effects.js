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
  var i = 0;
  var erasing = false;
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

  tick();
})();

// 2. Konami code easter egg: up up down down left right left right B A.
(function konami() {
  var seq = [38,38,40,40,37,39,37,39,66,65];
  var buf = [];
  var msg = document.getElementById('konami-msg');
  if (!msg) return;
  window.addEventListener('keydown', function (e) {
    buf.push(e.keyCode);
    if (buf.length > seq.length) buf.shift();
    if (buf.join(',') === seq.join(',')) {
      msg.textContent = '↳ transmission unlocked · carry the signal';
      msg.classList.add('show');
      setTimeout(function () { msg.classList.remove('show'); msg.textContent = ''; }, 4200);
      buf = [];
    }
  });
})();

// 3. Rare transmission glitch — toggle a class on <body> for ~110ms at random intervals.
(function glitch() {
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce) return;
  function fire() {
    if (!document.hidden) {
      document.body.classList.add('glitch-on');
      setTimeout(function () { document.body.classList.remove('glitch-on'); }, 110);
    }
    setTimeout(fire, 18000 + Math.random() * 32000);
  }
  setTimeout(fire, 9000);
})();

// 4. Acid flashbacks — rare full-page colour invert (gated behind AUTO mode).
(function acid() {
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce) return;
  function fire() {
    if (!document.hidden && document.documentElement.getAttribute('data-auto') === 'on') {
      document.body.classList.add('acid-on');
      setTimeout(function () { document.body.classList.remove('acid-on'); }, 720);
    }
    setTimeout(fire, 28000 + Math.random() * 38000);
  }
  setTimeout(fire, 14000);
})();

// 5. "Receiving" ticker — random signal phrases that flash in the corner.
(function receiving() {
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce) return;
  var listEl = document.querySelector('[data-ep-count]');
  var epCount = (listEl && listEl.getAttribute('data-ep-count')) || '227';
  var phrases = [
    'RECEIVING · BERLIN \u2194 SANTA CRUZ',
    'DECODING · ' + epCount + ' transmissions',
    'CARRIER · ON THE AIR',
    'SIGNAL · LOCKED',
    'SCANNING · FIELD FREQ',
    'LISTENING · SPIRIT IN THE WIRE'
  ];
  var node = document.createElement('div');
  node.className = 'receiving';
  node.setAttribute('aria-hidden', 'true');
  document.body.appendChild(node);
  function fire() {
    if (!document.hidden) {
      var p = phrases[Math.floor(Math.random() * phrases.length)];
      node.textContent = '↳ ' + p;
      node.classList.add('show');
      setTimeout(function () { node.classList.remove('show'); }, 1800);
    }
    setTimeout(fire, 7000 + Math.random() * 9000);
  }
  setTimeout(fire, 5500);
})();
