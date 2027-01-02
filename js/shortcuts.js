// Keyboard shortcuts + accessible field-manual dialog (?).
(function fieldShortcuts() {
  var dialog = null;

  var ITEMS = [
    ['Space', 'Play / pause active episode'],
    ['J / L', 'Seek backward / forward 15s'],
    ['R', 'Drift to a random transmission'],
    ['T', 'Cycle visual theme'],
    ['/', 'Focus archive search'],
    ['?', 'Toggle this field manual']
  ];

  function ensureDialog() {
    if (dialog) return dialog;
    dialog = document.createElement('dialog');
    dialog.id = 'shortcuts-dialog';
    dialog.className = 'shortcuts-dialog';
    dialog.setAttribute('aria-labelledby', 'shortcuts-title');

    var head = document.createElement('div');
    head.className = 'shortcuts-head';
    var h2 = document.createElement('h2');
    h2.id = 'shortcuts-title';
    h2.className = 'shortcuts-title';
    h2.textContent = 'Field manual \u00B7 Keys';
    var closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'mini-player-close';
    closeBtn.setAttribute('aria-label', 'Close keyboard shortcuts');
    closeBtn.textContent = '\u2715';
    closeBtn.addEventListener('click', function () { dialog.close(); });
    head.appendChild(h2);
    head.appendChild(closeBtn);
    dialog.appendChild(head);

    var ul = document.createElement('ul');
    ul.className = 'shortcuts-list';
    for (var i = 0; i < ITEMS.length; i++) {
      var li = document.createElement('li');
      var desc = document.createElement('span');
      desc.textContent = ITEMS[i][1];
      var kbd = document.createElement('kbd');
      kbd.textContent = ITEMS[i][0];
      li.appendChild(desc);
      li.appendChild(kbd);
      ul.appendChild(li);
    }
    dialog.appendChild(ul);

    var foot = document.createElement('p');
    foot.className = 'shortcuts-foot';
    foot.id = 'shortcuts-theme-readout';
    dialog.appendChild(foot);

    dialog.addEventListener('click', function (e) {
      if (e.target === dialog) dialog.close();
    });
    document.body.appendChild(dialog);
    return dialog;
  }

  function toggleDialog() {
    var d = ensureDialog();
    var readout = document.getElementById('shortcuts-theme-readout');
    if (readout) {
      var theme = document.documentElement.getAttribute('data-theme') || 'cyber';
      readout.textContent = 'Active theme: ' + theme + ' \u00B7 Hint: \u2191\u2191\u2193\u2193\u2190\u2192\u2190\u2192BA';
    }
    if (d.open) d.close();
    else if (typeof d.showModal === 'function') d.showModal();
    else d.setAttribute('open', '');
  }

  function isTyping(el) {
    if (!el) return false;
    var tag = el.tagName;
    return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || el.isContentEditable;
  }

  function currentAudio() {
    var ep = document.querySelector('[data-ep-audio]');
    if (ep) return ep;
    var mini = document.getElementById('mini-player');
    var miniA = document.getElementById('mini-player-audio');
    if (mini && !mini.hidden && miniA && miniA.getAttribute('src')) return miniA;
    var hero = document.querySelector('.featured-ep-audio');
    if (hero && !hero.paused) return hero;
    return null;
  }

  document.addEventListener('click', function (e) {
    if (e.target && e.target.closest && e.target.closest('[data-shortcuts-open]')) {
      toggleDialog();
    }
  });

  document.addEventListener('keydown', function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (isTyping(e.target)) return;
    var key = e.key;
    if (key === '?') {
      e.preventDefault();
      toggleDialog();
      return;
    }
    if (key === '/') {
      var hubInput = document.getElementById('episodes-filter');
      if (hubInput) { e.preventDefault(); hubInput.focus(); return; }
      var toggle = document.getElementById('archive-toggle');
      var panel = document.getElementById('archive-panel');
      var drawerInput = document.getElementById('archive-search');
      if (toggle && panel && drawerInput) {
        e.preventDefault();
        if (panel.hidden) toggle.click();
        drawerInput.focus();
      }
      return;
    }
    var low = key.toLowerCase();
    if (low === 't') {
      var themeBtn = document.getElementById('theme-cycle');
      if (themeBtn) themeBtn.click();
    } else if (low === 'r') {
      var driftBtn = document.querySelector('[data-drift-btn]');
      if (driftBtn && !driftBtn.disabled) driftBtn.click();
    } else if (low === 'j' || low === 'l') {
      var a = currentAudio();
      if (!a) return;
      var next = Math.max(0, (a.currentTime || 0) + (low === 'l' ? 15 : -15));
      if (isFinite(a.duration)) next = Math.min(a.duration, next);
      a.currentTime = next;
    } else if (key === ' ') {
      var act = currentAudio();
      if (!act) return;
      if (e.target && (e.target.tagName === 'BUTTON' || e.target.tagName === 'A' || e.target.tagName === 'AUDIO')) return;
      e.preventDefault();
      if (act.paused) act.play().catch(function () {});
      else act.pause();
    }
  });
})();
