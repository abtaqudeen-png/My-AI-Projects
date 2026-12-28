(function () {
  'use strict';

  var SITE = window.SITE || {};
  var systemReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function $(id) { return document.getElementById(id); }

  function storageGet(key) {
    try { return localStorage.getItem(key); } catch (e) { return null; }
  }
  function storageSet(key, value) {
    try { localStorage.setItem(key, value); } catch (e) { /* private mode */ }
  }

  /* ---------- State ---------- */
  var motionOff = storageGet('motion') === 'off';
  var reducedMotion = systemReducedMotion || motionOff;
  var theme = storageGet('theme') === 'dark' ? 'dark' : 'light';
  var lang = storageGet('lang') === 'en' ? 'en' : 'ar';
  var fontScale = parseFloat(storageGet('fontScale'));
  if (!(fontScale >= 87.5 && fontScale <= 150)) fontScale = 100;
  var highContrast = storageGet('contrast') === 'high';
  var skillsExpanded = false;
  var SKILLS_VISIBLE = 3;
  var projectsExpanded = false;
  var toolState = { pwLength: '16', pwValue: '' };
  var PROJECTS_VISIBLE = 2;
  if (!SITE[lang]) lang = SITE.ar ? 'ar' : 'en';

  /* ---------- Elements ---------- */
  var els = {
    progress: $('scrollProgress'),
    topbar: $('topbar'),
    brandName: $('brandName'),
    nav: $('nav'),
    skipLink: $('skipLink'),
    a11yBtn: $('a11yBtn'),
    a11yDot: $('a11yDot'),
    a11yPanel: $('a11yPanel'),
    a11yTitle: $('a11yTitle'),
    a11yFontLabel: $('a11yFontLabel'),
    a11yContrastLabel: $('a11yContrastLabel'),
    fontDown: $('fontDown'),
    fontUp: $('fontUp'),
    fontScaleValue: $('fontScaleValue'),
    contrastBtn: $('contrastBtn'),
    a11yReset: $('a11yReset'),
    motionBtn: $('motionBtn'),
    themeBtn: $('themeBtn'),
    langBtn: $('langBtn'),
    heroHello: $('heroHello'),
    heroAvailability: $('heroAvailability'),
    aboutAvailability: $('aboutAvailability'),
    statsGrid: $('statsGrid'),
    dailyToolsTitle: $('dailyToolsTitle'),
    dailyToolsList: $('dailyToolsList'),
    heroName: $('heroName'),
    heroRole: $('heroRole'),
    heroLead: $('heroLead'),
    ctaWork: $('ctaWork'),
    ctaCv: $('ctaCv'),
    profileImg: $('profileImg'),
    initials: $('initials'),
    jsonCard: $('jsonCard'),
    marqueeTrack: $('marqueeTrack'),
    aboutEyebrow: $('aboutEyebrow'),
    aboutTitle: $('aboutTitle'),
    aboutBody: $('aboutBody'),
    skillsEyebrow: $('skillsEyebrow'),
    skillsTitle: $('skillsTitle'),
    skillsGrid: $('skillsGrid'),
    skillsMore: $('skillsMore'),
    servicesEyebrow: $('servicesEyebrow'),
    servicesTitle: $('servicesTitle'),
    servicesGrid: $('servicesGrid'),
    packagesEyebrow: $('packagesEyebrow'),
    packagesTitle: $('packagesTitle'),
    packagesLead: $('packagesLead'),
    packagesGrid: $('packagesGrid'),
    toolsEyebrow: $('toolsEyebrow'),
    toolsTitle: $('toolsTitle'),
    toolsLead: $('toolsLead'),
    toolsGrid: $('toolsGrid'),
    whatsappFloat: $('whatsappFloat'),
    projectsEyebrow: $('projectsEyebrow'),
    projectsTitle: $('projectsTitle'),
    projectsGrid: $('projectsGrid'),
    projectsMore: $('projectsMore'),
    expEyebrow: $('expEyebrow'),
    expTitle: $('expTitle'),
    timeline: $('timeline'),
    contactEyebrow: $('contactEyebrow'),
    contactTitle: $('contactTitle'),
    contactText: $('contactText'),
    contactLinks: $('contactLinks'),
    footer: $('footer'),
    toTop: $('toTop')
  };

  /* ---------- Helpers ---------- */
  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  function clear(node) {
    while (node && node.firstChild) node.removeChild(node.firstChild);
  }

  /* Wrap the last word of a heading in a gold marker span.
     Text itself is untouched: textContent stays identical. */
  function setHighlighted(node, text) {
    if (!node) return;
    clear(node);
    var value = String(text == null ? '' : text);
    var trimmed = value.trim();
    var words = trimmed.split(/\s+/).filter(Boolean);
    if (words.length <= 1) {
      node.appendChild(el('span', 'hl', value));
      return;
    }
    var last = words[words.length - 1];
    var head = words.slice(0, -1).join(' ');
    node.appendChild(document.createTextNode(head + ' '));
    node.appendChild(el('span', 'hl', last));
  }

  function setCta(anchor, text) {
    if (!anchor) return;
    clear(anchor);
    anchor.appendChild(document.createTextNode(String(text == null ? '' : text)));
    var arrow = el('span', 'arrow', '↗');
    arrow.setAttribute('aria-hidden', 'true');
    anchor.appendChild(arrow);
  }

  function chips(items) {
    var wrap = el('div', 'chips');
    (items || []).forEach(function (item) {
      wrap.appendChild(el('span', 'chip', item));
    });
    return wrap;
  }


  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function cardNum(index) {
    var n = el('span', 'card-num', pad2(index + 1));
    n.setAttribute('aria-hidden', 'true');
    return n;
  }
  function whatsappHref() {
    var found = '';
    (SITE.links || []).forEach(function (link) {
      if (link && link.key === 'whatsapp' && link.href) found = link.href;
    });
    return found;
  }

  /* ---------- Icons (decorative SVG only) ---------- */
  var ICONS = {
    email: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><rect x="2.5" y="5" width="19" height="14" rx="2.5"/><path d="m3.5 7 8.5 6 8.5-6"/></svg>',
    github: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false"><path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12Z"/></svg>',
    whatsapp: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M21 11.5a8.5 8.5 0 0 1-12.4 7.5L3 21l2-5.4A8.5 8.5 0 1 1 21 11.5Z"/><path d="M9 9.5c.5 2.5 3 5 5.5 5.5l1.5-1.5 2.5 1c-.3 1.4-1.3 2-2.7 1.9C11 16 8 13 7.6 8.2 7.5 6.8 8.1 5.8 9.5 5.5l1 2.5L9 9.5Z" fill="currentColor" stroke="none"/></svg>',
    linkedin: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false"><path d="M4.98 3.5C4.98 4.88 3.87 6 2.5 6S0 4.88 0 3.5 1.12 1 2.5 1s2.48 1.12 2.48 2.5ZM.22 8.09h4.56V23H.22V8.09ZM8.34 8.09h4.37v2.04h.06c.61-1.15 2.1-2.37 4.32-2.37 4.62 0 5.47 3.04 5.47 7v8.24h-4.55v-7.3c0-1.74-.03-3.99-2.43-3.99-2.44 0-2.81 1.9-2.81 3.86V23H8.34V8.09Z"/></svg>'
  };

  /* ---------- Theme ---------- */
  function applyTheme() {
    document.documentElement.dataset.theme = theme;
    els.themeBtn.textContent = theme === 'dark' ? '☀' : '☾';
    els.themeBtn.setAttribute('aria-pressed', theme === 'dark' ? 'true' : 'false');
  }

  els.themeBtn.addEventListener('click', function () {
    theme = theme === 'dark' ? 'light' : 'dark';
    storageSet('theme', theme);
    applyTheme();
  });

  /* ---------- Motion preference ---------- */
  function applyMotion() {
    document.documentElement.classList.toggle('motion-off', reducedMotion);
    if (els.motionBtn) {
      els.motionBtn.textContent = reducedMotion ? '▶' : '❚❚';
      els.motionBtn.setAttribute('aria-pressed', reducedMotion ? 'true' : 'false');
      els.motionBtn.setAttribute('aria-label', lang === 'ar'
        ? (reducedMotion ? 'تشغيل الحركة' : 'إيقاف الحركة')
        : (reducedMotion ? 'Play motion' : 'Pause motion'));
    }
    if (reducedMotion) {
      document.querySelectorAll('.reveal:not(.in)').forEach(function (node) {
        node.classList.add('in');
      });
    }
  }

  if (els.motionBtn) {
    els.motionBtn.addEventListener('click', function () {
      motionOff = !reducedMotion;
      reducedMotion = systemReducedMotion || motionOff;
      storageSet('motion', motionOff ? 'off' : 'on');
      applyMotion();
      observeReveals();
    });
  }

  /* ---------- Accessibility tools ---------- */
  var A11Y_TEXT = {
    ar: { skip: 'تخطَّ إلى المحتوى', title: 'أدوات الوصول', font: 'حجم الخط', contrast: 'تباين عالٍ', on: 'مفعّل', off: 'غير مفعّل', reset: 'إعادة ضبط', smaller: 'تصغير الخط', larger: 'تكبير الخط', more: 'عرض المزيد', less: 'عرض أقل' },
    en: { skip: 'Skip to content', title: 'Accessibility tools', font: 'Font size', contrast: 'High contrast', on: 'On', off: 'Off', reset: 'Reset', smaller: 'Decrease font size', larger: 'Increase font size', more: 'Show more', less: 'Show less' }
  };
  function a11yText() { return A11Y_TEXT[lang] || A11Y_TEXT.ar; }

  function applyA11y() {
    var tx = a11yText();
    document.documentElement.style.fontSize = fontScale + '%';
    document.documentElement.classList.toggle('hc', highContrast);
    var changed = fontScale !== 100 || highContrast;
    if (els.skipLink) els.skipLink.textContent = tx.skip;
    if (els.a11yBtn) els.a11yBtn.setAttribute('aria-label', tx.title);
    if (els.a11yDot) els.a11yDot.hidden = !changed;
    if (els.a11yTitle) els.a11yTitle.textContent = tx.title;
    if (els.a11yFontLabel) els.a11yFontLabel.textContent = tx.font;
    if (els.a11yContrastLabel) els.a11yContrastLabel.textContent = tx.contrast;
    if (els.fontScaleValue) els.fontScaleValue.textContent = fontScale + '%';
    if (els.fontDown) { els.fontDown.setAttribute('aria-label', tx.smaller); els.fontDown.disabled = fontScale <= 87.5; }
    if (els.fontUp) { els.fontUp.setAttribute('aria-label', tx.larger); els.fontUp.disabled = fontScale >= 150; }
    if (els.contrastBtn) {
      els.contrastBtn.textContent = highContrast ? tx.on : tx.off;
      els.contrastBtn.setAttribute('aria-pressed', highContrast ? 'true' : 'false');
    }
    if (els.a11yReset) { els.a11yReset.textContent = tx.reset; els.a11yReset.disabled = !changed; }
  }

  function setFontScale(next) {
    fontScale = Math.min(150, Math.max(87.5, next));
    storageSet('fontScale', String(fontScale));
    applyA11y();
  }
  if (els.fontDown) els.fontDown.addEventListener('click', function () { setFontScale(fontScale - 12.5); });
  if (els.fontUp) els.fontUp.addEventListener('click', function () { setFontScale(fontScale + 12.5); });
  if (els.contrastBtn) els.contrastBtn.addEventListener('click', function () {
    highContrast = !highContrast;
    storageSet('contrast', highContrast ? 'high' : 'normal');
    applyA11y();
  });
  if (els.a11yReset) els.a11yReset.addEventListener('click', function () {
    fontScale = 100;
    highContrast = false;
    storageSet('fontScale', '100');
    storageSet('contrast', 'normal');
    applyA11y();
  });

  function setA11yPanel(open) {
    if (!els.a11yPanel || !els.a11yBtn) return;
    els.a11yPanel.hidden = !open;
    els.a11yBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
  }
  if (els.a11yBtn) els.a11yBtn.addEventListener('click', function () {
    setA11yPanel(els.a11yPanel.hidden);
  });
  document.addEventListener('click', function (event) {
    if (!els.a11yPanel || els.a11yPanel.hidden) return;
    if (!event.target.closest('.a11y-wrap')) setA11yPanel(false);
  });
  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && els.a11yPanel && !els.a11yPanel.hidden) {
      setA11yPanel(false);
      if (els.a11yBtn) els.a11yBtn.focus();
    }
  });
  if (els.skipLink) els.skipLink.addEventListener('click', function () {
    var main = $('top');
    if (main) window.setTimeout(function () { main.focus({ preventScroll: true }); }, 0);
  });

  /* ---------- JSON card ---------- */
  function jsonSpan(className, text) {
    return el('span', className, text);
  }

  function renderJsonValue(parent, value, indent) {
    if (Array.isArray(value)) {
      if (!value.length) {
        parent.appendChild(jsonSpan('json-punct', '[]'));
        return;
      }
      parent.appendChild(jsonSpan('json-punct', '[\n'));
      value.forEach(function (item, i) {
        parent.appendChild(document.createTextNode(indent + '  '));
        renderJsonValue(parent, item, indent + '  ');
        if (i < value.length - 1) parent.appendChild(jsonSpan('json-punct', ','));
        parent.appendChild(document.createTextNode('\n'));
      });
      parent.appendChild(document.createTextNode(indent));
      parent.appendChild(jsonSpan('json-punct', ']'));
      return;
    }
    parent.appendChild(jsonSpan('json-string', JSON.stringify(String(value == null ? '' : value))));
  }

  function renderJson(json) {
    if (!els.jsonCard) return;
    clear(els.jsonCard);
    var data = json || {};
    var keys = ['location', 'focus', 'languages', 'open_to'];
    els.jsonCard.appendChild(jsonSpan('json-punct', '{\n'));
    keys.forEach(function (key, i) {
      els.jsonCard.appendChild(document.createTextNode('  '));
      els.jsonCard.appendChild(jsonSpan('json-key', JSON.stringify(key)));
      els.jsonCard.appendChild(jsonSpan('json-punct', ': '));
      renderJsonValue(els.jsonCard, data[key], '  ');
      if (i < keys.length - 1) els.jsonCard.appendChild(jsonSpan('json-punct', ','));
      els.jsonCard.appendChild(document.createTextNode('\n'));
    });
    els.jsonCard.appendChild(jsonSpan('json-punct', '}'));
  }

  /* ---------- Marquee: approved service areas ---------- */
  function renderMarquee(t) {
    if (!els.marqueeTrack) return;
    clear(els.marqueeTrack);
    var items = ((t.services && t.services.items) || []).map(function (item) { return item.name; }).filter(Boolean);
    var wrap = els.marqueeTrack.closest('.marquee-wrap');
    if (!items.length) {
      if (wrap) wrap.style.display = 'none';
      return;
    }
    if (wrap) wrap.style.display = '';
    /* Two identical groups for a seamless -50% loop; each group repeats
       the five services so it always spans wider than the viewport.
       Motion stop / reduced-motion CSS already freezes the track. */
    for (var copy = 0; copy < 2; copy++) {
      var group = el('div', 'marquee-group');
      if (copy === 1) group.setAttribute('aria-hidden', 'true');
      for (var repeat = 0; repeat < 3; repeat++) {
        items.forEach(function (item) {
          var cell = el('span', 'marquee-item');
          if (repeat > 0) cell.setAttribute('aria-hidden', 'true');
          cell.appendChild(document.createTextNode(item));
          var sep = el('span', 'marquee-sep', '✦');
          sep.setAttribute('aria-hidden', 'true');
          cell.appendChild(sep);
          group.appendChild(cell);
        });
      }
      els.marqueeTrack.appendChild(group);
    }
  }

  /* ---------- Reveal on scroll ----------
     Content is visible by default (no-JS / reduced-motion safe).
     Only when JS + IntersectionObserver are available do we opt
     into the hidden-then-reveal state. Threshold stays 0.01 with
     an 80px bottom rootMargin so content appears early. */
  var revealObserver = null;
  var spyObserver = null;

  function observeReveals() {
    var nodes = document.querySelectorAll('.reveal:not(.in)');
    if (reducedMotion || !('IntersectionObserver' in window)) {
      nodes.forEach(function (node) { node.classList.add('in'); });
      return;
    }
    document.documentElement.classList.add('js-reveal');
    if (!revealObserver) {
      revealObserver = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            var node = entry.target;
            node.classList.add('in');
            revealObserver.unobserve(node);
            window.setTimeout(function () {
              node.style.transitionDelay = '';
            }, 1100);
          }
        });
      }, { threshold: 0.01, rootMargin: '0px 0px 80px 0px' });
    }
    nodes.forEach(function (node) {
      var siblings = node.parentElement
        ? Array.prototype.filter.call(node.parentElement.children, function (child) {
            return child.classList && child.classList.contains('reveal');
          })
        : [];
      var index = siblings.indexOf(node);
      node.style.transitionDelay = Math.min(Math.max(index, 0) * 70, 280) + 'ms';
      revealObserver.observe(node);
    });
  }

  /* ---------- Scrollspy ---------- */
  function observeSpy() {
    if (spyObserver) spyObserver.disconnect();
    if (!('IntersectionObserver' in window)) return;
    var links = {};
    els.nav.querySelectorAll('a').forEach(function (a) {
      var href=a.getAttribute('href')||''; if(href.charAt(0)==='#') links[href.slice(1)] = a;
    });
    spyObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        Object.keys(links).forEach(function (key) {
          links[key].classList.toggle('active', key === entry.target.id);
        });
      });
    }, { rootMargin: '-38% 0px -55% 0px', threshold: 0 });
    Object.keys(links).forEach(function (id) {
      var section = $(id);
      if (section) spyObserver.observe(section);
    });
  }


  /* ---------- Free tools (local only, no network) ---------- */
  function generatePassword() {
    var len = Math.min(64, Math.max(8, parseInt(toolState.pwLength, 10) || 16));
    var sets = ['ABCDEFGHJKLMNPQRSTUVWXYZ', 'abcdefghijkmnpqrstuvwxyz', '23456789', '!@#$%^&*()-_=+'];
    var all = sets.join('');
    var bytes = new Uint32Array(len);
    if (window.crypto && window.crypto.getRandomValues) window.crypto.getRandomValues(bytes);
    else for (var i = 0; i < len; i++) bytes[i] = Math.floor(Math.random() * 4294967296);
    var chars = sets.map(function (set, i) { return set[bytes[i] % set.length]; });
    for (var j = sets.length; j < len; j++) chars.push(all[bytes[j] % all.length]);
    for (var k = chars.length - 1; k > 0; k--) {
      var swap = bytes[k] % (k + 1);
      var tmp = chars[k]; chars[k] = chars[swap]; chars[swap] = tmp;
    }
    toolState.pwValue = chars.join('');
  }
  function toolField(labelText, control) {
    var wrap = el('label', 'tool-field');
    wrap.appendChild(el('span', '', labelText));
    wrap.appendChild(control);
    return wrap;
  }
  function renderTools(t) {
    var tx = t.tools || {};
    /* 01 Password */
    var pw = tx.password || {};
    var pwCard = el('article', 'offer-card tool-card reveal');
    pwCard.appendChild(cardNum(0));
    pwCard.appendChild(el('h3', '', pw.name));
    pwCard.appendChild(el('p', '', pw.desc));
    var pwLen = document.createElement('input');
    pwLen.type = 'number'; pwLen.min = '8'; pwLen.max = '64'; pwLen.step = '1';
    pwLen.value = toolState.pwLength; pwLen.id = 'pwLength';
    pwLen.addEventListener('input', function () { toolState.pwLength = pwLen.value; });
    var pwOut = document.createElement('output');
    pwOut.className = 'tool-password'; pwOut.id = 'pwOutput'; pwOut.dir = 'ltr';
    pwOut.textContent = toolState.pwValue;
    var pwBtn = el('button', 'tool-btn', pw.generate); pwBtn.type = 'button'; pwBtn.id = 'pwGenerate';
    pwBtn.addEventListener('click', function () { generatePassword(); pwOut.textContent = toolState.pwValue; });
    var copyBtn = el('button', 'tool-btn tool-btn-ghost', pw.copy); copyBtn.type = 'button'; copyBtn.id = 'pwCopy';
    copyBtn.addEventListener('click', function () {
      if (!toolState.pwValue) { generatePassword(); pwOut.textContent = toolState.pwValue; }
      function done() {
        /* بعد نجاح النسخ تُمسح كلمة المرور فورًا فلا تبقى ظاهرة في الصفحة */
        toolState.pwValue = '';
        pwOut.textContent = '';
        copyBtn.textContent = pw.copied || pw.copy;
        window.setTimeout(function () { copyBtn.textContent = pw.copy; }, 1600);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(toolState.pwValue).then(done, function () { /* النسخ لم ينجح فتبقى الكلمة ظاهرة */ });
      } else {
        var tmp = document.createElement('textarea');
        tmp.value = toolState.pwValue; document.body.appendChild(tmp);
        tmp.select();
        var copied = false;
        try { copied = document.execCommand('copy'); } catch (e) { /* clipboard unavailable */ }
        document.body.removeChild(tmp);
        if (copied) done();
      }
    });
    var pwActions = el('div', 'tool-actions');
    pwActions.appendChild(pwBtn); pwActions.appendChild(copyBtn);
    pwCard.appendChild(toolField(pw.length, pwLen));
    pwCard.appendChild(pwOut);
    pwCard.appendChild(pwActions);
    els.toolsGrid.appendChild(pwCard);

  }

  /* ---------- Render ---------- */
  function render() {
    var t = SITE[lang] || {};
    document.documentElement.lang = lang;
    document.documentElement.dir = t.dir || (lang === 'ar' ? 'rtl' : 'ltr');
    els.langBtn.textContent = t.switchTo || '';
    applyA11y();

    /* Nav */
    clear(els.nav);
    var nav = t.nav || {};
    var page = document.documentElement.dataset.page || 'home';
    var pages = [
      ['home', lang === 'ar' ? 'الرئيسية' : 'Home', 'index.html'],
      ['about', nav.about, 'about.html'],
      ['services', nav.services, 'services.html'],
      ['projects', nav.projects, 'projects.html'],
      ['tools', nav.tools, 'tools.html'],
      ['contact', nav.contact, 'contact.html']
    ];
    pages.forEach(function (item) {
      var a = el('a', item[0] === page ? 'active' : '', item[1] || item[0]);
      a.href = item[2];
      if (item[0] === page) a.setAttribute('aria-current', 'page');
      els.nav.appendChild(a);
    });

    /* Eyebrows reuse the current nav labels (no new text) */
    if (els.aboutEyebrow) els.aboutEyebrow.textContent = nav.about || '';
    if (els.skillsEyebrow) els.skillsEyebrow.textContent = nav.skills || '';
    if (els.servicesEyebrow) els.servicesEyebrow.textContent = nav.services || '';
    if (els.packagesEyebrow) els.packagesEyebrow.textContent = nav.packages || '';
    if (els.toolsEyebrow) els.toolsEyebrow.textContent = nav.tools || '';
    if (els.projectsEyebrow) els.projectsEyebrow.textContent = nav.projects || '';
    if (els.expEyebrow) els.expEyebrow.textContent = nav.experience || '';
    if (els.contactEyebrow) els.contactEyebrow.textContent = nav.contact || '';

    /* Hero */
    if (els.brandName) els.brandName.textContent = t.name || '';
    if (els.heroHello) els.heroHello.textContent = t.hello || '';
    setHighlighted(els.heroName, t.name || '');
    if (els.heroRole) els.heroRole.textContent = t.role || '';
    if (els.heroLead) els.heroLead.textContent = t.lead || '';
    setCta(els.ctaWork, t.ctaWork || '');
    setCta(els.ctaCv, t.ctaCv || '');
    if (els.profileImg) els.profileImg.alt = t.name || '';
    if (els.initials) els.initials.textContent = SITE.initials || '';
    renderJson(t.json);
    renderMarquee(t);

    /* About */
    setHighlighted(els.aboutTitle, (t.about && t.about.title) || '');
    clear(els.aboutBody);
    ((t.about && t.about.paragraphs) || []).forEach(function (paragraph) {
      if (els.aboutBody) els.aboutBody.appendChild(el('p', 'reveal', paragraph));
    });
    if (els.heroAvailability) els.heroAvailability.textContent = t.availability || '';
    if (els.aboutAvailability) els.aboutAvailability.textContent = t.availability || '';
    if (els.statsGrid) {
      clear(els.statsGrid);
      (t.stats || []).forEach(function (stat) {
        var card = el('div', 'stat-card reveal');
        card.appendChild(el('span', 'stat-value', stat.value));
        card.appendChild(el('span', 'stat-label', stat.label));
        els.statsGrid.appendChild(card);
      });
    }
    if (els.dailyToolsList) {
      if (els.dailyToolsTitle) els.dailyToolsTitle.textContent = (t.dailyTools && t.dailyTools.title) || '';
      clear(els.dailyToolsList);
      ((t.dailyTools && t.dailyTools.items) || []).forEach(function (tool) {
        els.dailyToolsList.appendChild(el('span', 'chip', tool));
      });
    }

    /* Skills */
    setHighlighted(els.skillsTitle, (t.skills && t.skills.title) || '');
    clear(els.skillsGrid);
    var skillGroups = (t.skills && t.skills.groups) || [];
    skillGroups.forEach(function (group, groupIndex) {
      var card = el('article', 'skill-group reveal');
      if (groupIndex >= SKILLS_VISIBLE && !skillsExpanded) card.classList.add('expand-hidden');
      card.appendChild(cardNum(groupIndex));
      card.appendChild(el('h3', '', group.name));
      card.appendChild(chips(group.items));
      if (els.skillsGrid) els.skillsGrid.appendChild(card);
    });
    clear(els.skillsMore);
    var hiddenSkills = skillGroups.length - SKILLS_VISIBLE;
    if (hiddenSkills > 0) {
      var expandBtn = el('button', 'expand-btn');
      expandBtn.type = 'button';
      expandBtn.setAttribute('aria-expanded', skillsExpanded ? 'true' : 'false');
      expandBtn.setAttribute('aria-controls', 'skillsGrid');
      expandBtn.textContent = skillsExpanded
        ? a11yText().less
        : a11yText().more + ' (' + hiddenSkills + ')';
      expandBtn.addEventListener('click', function () {
        skillsExpanded = !skillsExpanded;
        render();
        observeReveals();
        var nextBtn = els.skillsMore.querySelector('.expand-btn');
        if (nextBtn) nextBtn.focus();
      });
      if (els.skillsMore) els.skillsMore.appendChild(expandBtn);
    }

    /* Projects */
    setHighlighted(els.projectsTitle, (t.projects && t.projects.title) || '');
    clear(els.projectsGrid);
    var projectItems = (t.projects && t.projects.items) || [];
    projectItems.forEach(function (item, itemIndex) {
      var card = el('article', 'project reveal' + (itemIndex === 0 ? ' is-open' : ''));
      if (itemIndex >= PROJECTS_VISIBLE && !projectsExpanded) card.classList.add('expand-hidden');

      var head = el('button', 'acc-head');
      head.type = 'button';
      head.setAttribute('aria-expanded', itemIndex === 0 ? 'true' : 'false');
      head.setAttribute('aria-controls', 'projectPanel' + itemIndex);
      head.setAttribute('aria-label', item.title || '');
      var headNum = el('span', 'acc-num', '0' + (itemIndex + 1));
      headNum.setAttribute('aria-hidden', 'true');
      var headTitle = el('span', 'acc-title', item.title);
      headTitle.setAttribute('aria-hidden', 'true');
      head.appendChild(headNum);
      head.appendChild(headTitle);
      card.appendChild(head);

      var panel = el('div', 'acc-panel');
      panel.id = 'projectPanel' + itemIndex;

      var shot = el('div', 'shot');
      if (item.image) {
        var img = document.createElement('img');
        img.src = item.image;
        img.alt = item.title || '';
        img.loading = 'lazy';
        img.decoding = 'async';
        shot.appendChild(img);
      }
      if (item.link) {
        /* Corner arrow is a real link to the same destination as the
           "View Project" button below, with the same open behaviour. */
        var cornerArrow = el('a', 'project-arrow');
        cornerArrow.href = item.link;
        cornerArrow.target = '_blank';
        cornerArrow.rel = 'noopener';
        cornerArrow.setAttribute('aria-label',
          ((t.projects && t.projects.more) || '') + ': ' + (item.title || ''));
        var cornerGlyph = el('span', '', '↗');
        cornerGlyph.setAttribute('aria-hidden', 'true');
        cornerArrow.appendChild(cornerGlyph);
        shot.appendChild(cornerArrow);
      } else {
        var cornerArrow = el('span', 'project-arrow', '↗');
        cornerArrow.setAttribute('aria-hidden', 'true');
        shot.appendChild(cornerArrow);
      }
      panel.appendChild(shot);

      var body = el('div', 'project-body');
      body.appendChild(el('h3', '', item.title));
      body.appendChild(el('p', '', item.desc));
      if (item.meta) {
        var metaLabels = (t.projects && t.projects.metaLabels) || {};
        var metaList = el('dl', 'project-meta');
        [['sector', metaLabels.sector], ['type', metaLabels.type], ['value', metaLabels.value]].forEach(function (pair) {
          if (!item.meta[pair[0]]) return;
          var row = el('div', 'project-meta-row');
          row.appendChild(el('dt', '', pair[1] || pair[0]));
          row.appendChild(el('dd', '', item.meta[pair[0]]));
          metaList.appendChild(row);
        });
        body.appendChild(metaList);
      }
      body.appendChild(chips(item.tags));

      var links = el('div', 'project-links');
      if (item.link) {
        var more = el('a', 'more');
        more.href = item.link;
        more.target = '_blank';
        more.rel = 'noopener';
        more.appendChild(document.createTextNode((t.projects && t.projects.more) || ''));
        var moreArrow = el('span', 'link-arrow', '↗');
        moreArrow.setAttribute('aria-hidden', 'true');
        more.appendChild(moreArrow);
        links.appendChild(more);
      }
      if (item.dashboard) {
        var dash = el('a', 'dashboard-link');
        dash.href = item.dashboard;
        dash.target = '_blank';
        dash.rel = 'noopener';
        dash.appendChild(document.createTextNode((t.projects && t.projects.dashboard) || ''));
        var dashArrow = el('span', 'link-arrow', '↗');
        dashArrow.setAttribute('aria-hidden', 'true');
        dash.appendChild(dashArrow);
        links.appendChild(dash);
      }
      if (links.childNodes.length) body.appendChild(links);
      panel.appendChild(body);
      card.appendChild(panel);

      if (card.classList.contains('expand-hidden')) {
        /* Keep the card readable by screen readers, but out of the
           keyboard tab order while it is visually hidden. */
        Array.prototype.forEach.call(
          card.querySelectorAll('a, button'),
          function (focusable) { focusable.setAttribute('tabindex', '-1'); });
      }
      if (els.projectsGrid) els.projectsGrid.appendChild(card);
    });
    clear(els.projectsMore);
    var hiddenProjects = projectItems.length - PROJECTS_VISIBLE;
    if (hiddenProjects > 0) {
      var projectsBtn = el('button', 'expand-btn');
      projectsBtn.type = 'button';
      projectsBtn.setAttribute('aria-expanded', projectsExpanded ? 'true' : 'false');
      projectsBtn.setAttribute('aria-controls', 'projectsGrid');
      projectsBtn.textContent = projectsExpanded
        ? a11yText().less
        : a11yText().more + ' (' + hiddenProjects + ')';
      projectsBtn.addEventListener('click', function () {
        projectsExpanded = !projectsExpanded;
        render();
        observeReveals();
        var nextBtn = els.projectsMore.querySelector('.expand-btn');
        if (nextBtn) nextBtn.focus();
      });
      if (els.projectsMore) els.projectsMore.appendChild(projectsBtn);
    }


    /* Services: numbered cards */
    if (els.servicesGrid) {
      setHighlighted(els.servicesTitle, (t.services && t.services.title) || '');
      clear(els.servicesGrid);
      ((t.services && t.services.items) || []).forEach(function (item, index) {
        var card = el('article', 'offer-card reveal');
        card.appendChild(cardNum(index));
        card.appendChild(el('h3', '', item.name));
        card.appendChild(el('p', '', item.desc));
        els.servicesGrid.appendChild(card);
      });
    }

    /* Packages: clear boundaries, no prices, request via WhatsApp */
    if (els.packagesGrid) {
      setHighlighted(els.packagesTitle, (t.packages && t.packages.title) || '');
      if (els.packagesLead) els.packagesLead.textContent = (t.packages && t.packages.lead) || '';
      clear(els.packagesGrid);
      ((t.packages && t.packages.items) || []).forEach(function (item, index) {
        var card = el('article', 'offer-card package-card reveal' + (index === 1 ? ' is-featured' : ''));
        card.appendChild(cardNum(index));
        card.appendChild(el('h3', '', item.name));
        card.appendChild(el('p', 'package-scope', item.scope));
        var list = el('ul', 'package-points');
        (item.points || []).forEach(function (point) { list.appendChild(el('li', '', point)); });
        card.appendChild(list);
        var wa = whatsappHref();
        if (wa) {
          var cta = el('a', 'package-cta', (t.packages && t.packages.cta) || '');
          var requestText = ((t.packages && t.packages.requestText) || '{name}').replace('{name}', item.name);
          cta.href = wa + '?text=' + encodeURIComponent(requestText);
          cta.target = '_blank';
          cta.rel = 'noopener';
          card.appendChild(cta);
        }
        els.packagesGrid.appendChild(card);
      });
    }

    /* Free tools: everything runs locally in the browser */
    if (els.toolsGrid) {
      setHighlighted(els.toolsTitle, (t.tools && t.tools.title) || '');
      if (els.toolsLead) els.toolsLead.textContent = (t.tools && t.tools.lead) || '';
      clear(els.toolsGrid);
      renderTools(t);
    }

    /* Experience */
    setHighlighted(els.expTitle, (t.experience && t.experience.title) || '');
    clear(els.timeline);
    ((t.experience && t.experience.items) || []).forEach(function (item, itemIndex) {
      var li = el('li', 'reveal');
      li.appendChild(cardNum(itemIndex));
      li.appendChild(el('h3', '', item.title));
      li.appendChild(el('span', 'meta', (item.org || '') + ' | ' + (item.period || '')));
      li.appendChild(el('p', '', item.text));
      if (els.timeline) els.timeline.appendChild(li);
    });

    /* Contact */
    setHighlighted(els.contactTitle, (t.contact && t.contact.title) || '');
    if (els.contactText) els.contactText.textContent = (t.contact && t.contact.text) || '';
    clear(els.contactLinks);
    var labels = (t.contact && t.contact.labels) || {};
    (SITE.links || []).forEach(function (link) {
      if (!link || !link.href) return;
      var a = el('a', 'reveal');
      a.href = link.href;
      if (!/^mailto:/i.test(link.href)) {
        a.target = '_blank';
        a.rel = 'noopener';
      }
      if (ICONS[link.key]) {
        var iconWrap = el('span', 'contact-icon');
        iconWrap.innerHTML = ICONS[link.key];
        a.appendChild(iconWrap);
      }
      a.appendChild(document.createTextNode(labels[link.key] || link.key || ''));
      var arrow = el('span', 'link-arrow', '↗');
      arrow.setAttribute('aria-hidden', 'true');
      a.appendChild(arrow);
      if (els.contactLinks) els.contactLinks.appendChild(a);
    });

    /* Footer */
    if (els.footer) els.footer.textContent = t.footer || '';

    /* Fixed WhatsApp corner button: same existing link as Contact */
    if (els.whatsappFloat) {
      var wa = whatsappHref();
      if (wa) {
        els.whatsappFloat.href = wa;
        els.whatsappFloat.innerHTML = ICONS.whatsapp;
        els.whatsappFloat.setAttribute('aria-label', labels.whatsapp || 'WhatsApp');
        els.whatsappFloat.hidden = false;
      } else {
        els.whatsappFloat.hidden = true;
      }
    }

    setupAccordion();
    applyMotion();
    observeReveals();
    observeSpy();
  }

  /* ---------- Projects accordion ----------
     Desktop: one expanded panel, the rest narrow strips.
     Hover (fine pointers), click/tap, focus and arrow keys expand.
     Panels stay in the DOM and reachable; on small screens CSS
     stacks every project fully open. */
  function setupAccordion() {
    if (!els.projectsGrid) return;
    var cards = Array.prototype.slice.call(
      els.projectsGrid.querySelectorAll('.project:not(.expand-hidden)'));
    function open(card) {
      cards.forEach(function (other) {
        var isTarget = other === card;
        other.classList.toggle('is-open', isTarget);
        var head = other.querySelector('.acc-head');
        if (head) head.setAttribute('aria-expanded', isTarget ? 'true' : 'false');
      });
    }
    cards.forEach(function (card, index) {
      var head = card.querySelector('.acc-head');
      if (!head) return;
      head.addEventListener('click', function () { open(card); });
      card.addEventListener('mouseenter', function () {
        if (window.matchMedia('(hover: hover) and (pointer: fine)').matches &&
            window.innerWidth > 900) {
          open(card);
        }
      });
      card.addEventListener('focusin', function () { open(card); });
      head.addEventListener('keydown', function (event) {
        var next = null;
        if (event.key === 'ArrowDown' || event.key === 'ArrowRight') {
          next = cards[(index + 1) % cards.length];
        } else if (event.key === 'ArrowUp' || event.key === 'ArrowLeft') {
          next = cards[(index - 1 + cards.length) % cards.length];
        }
        if (next) {
          event.preventDefault();
          var nextHead = next.querySelector('.acc-head');
          if (nextHead) nextHead.focus();
        }
      });
    });
  }

  els.langBtn.addEventListener('click', function () {
    lang = lang === 'ar' ? 'en' : 'ar';
    if (!SITE[lang]) lang = lang === 'ar' ? 'en' : 'ar';
    storageSet('lang', lang);
    render();
  });

  /* ---------- Scroll: progress, compact header, back-to-top ---------- */
  var ticking = false;

  function onScroll() {
    var y = window.scrollY || 0;
    var max = document.documentElement.scrollHeight - window.innerHeight;
    els.progress.style.width = (max > 0 ? Math.min(100, (y / max) * 100) : 0) + '%';
    els.topbar.classList.toggle('is-compact', y > 40);
    els.toTop.classList.toggle('show', y > 600);

    ticking = false;
  }

  window.addEventListener('scroll', function () {
    if (!ticking) {
      ticking = true;
      window.requestAnimationFrame(onScroll);
    }
  }, { passive: true });

  els.toTop.addEventListener('click', function () {
    window.scrollTo({ top: 0, behavior: reducedMotion ? 'auto' : 'smooth' });
  });

  /* ---------- Motion layer (reference-inspired, own implementation) ---------- */
  function setupMotion() {
    document.body.classList.add('page-enter');
    if (reducedMotion) return;
    var fine = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
    /* Short intro only on home, once per session */
    if (document.documentElement.dataset.page === 'home' && !sessionStorage.getItem('introSeen')) {
      try { sessionStorage.setItem('introSeen','1'); } catch(e) {}
      var intro = el('div','intro-overlay'); intro.setAttribute('aria-hidden','true');
      intro.innerHTML = '<span class="intro-mark">tq.</span><span class="intro-wave">👋</span>';
      document.body.appendChild(intro);
      setTimeout(function(){ intro.classList.add('done'); setTimeout(function(){ intro.remove(); },450); },900);
    }
    /* Page transition on internal page links */
    document.addEventListener('click', function(ev){
      var a = ev.target.closest && ev.target.closest('a[href$=".html"]');
      if (!a || a.target === '_blank' || ev.metaKey || ev.ctrlKey) return;
      var url = a.getAttribute('href');
      if (!url || url === location.pathname.split('/').pop()) return;
      ev.preventDefault();
      document.body.classList.add('page-leaving');
      setTimeout(function(){ location.href = url; }, 280);
    });
    if (!fine) return;
    /* Cursor ripple */
    document.addEventListener('pointerdown', function(ev){
      var r = el('span','cursor-ripple'); r.style.left = ev.clientX+'px'; r.style.top = ev.clientY+'px';
      document.body.appendChild(r); setTimeout(function(){ r.remove(); },650);
    }, {passive:true});
    /* Spotlight + gentle tilt on cards */
    document.querySelectorAll('.offer-card,.skill-group,.stat-card,.project,.profile-card').forEach(function(card){
      card.classList.add('spot-card');
      card.addEventListener('pointermove', function(ev){
        var b = card.getBoundingClientRect();
        card.style.setProperty('--mx', ((ev.clientX-b.left)/b.width*100)+'%');
        card.style.setProperty('--my', ((ev.clientY-b.top)/b.height*100)+'%');
      });
    });
    /* Magnetic primary buttons */
    document.querySelectorAll('.btn-primary,.package-cta').forEach(function(btn){
      btn.addEventListener('pointermove', function(ev){
        var b=btn.getBoundingClientRect();
        btn.style.transform='translate('+((ev.clientX-b.left-b.width/2)*.08)+'px,'+((ev.clientY-b.top-b.height/2)*.18)+'px)';
      });
      btn.addEventListener('pointerleave', function(){ btn.style.transform=''; });
    });
  }

  /* ---------- Init ---------- */
  applyTheme();
  applyMotion();
  render();
  setupMotion();
  onScroll();
})();
