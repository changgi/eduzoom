/*!
 * KO/EN bilingual switch — dictionary overlay, zero network requests.
 * Add:  <script src="/i18n.js" data-theme="dark" defer></script>
 * Read: ?lang=en  ·  Toggle: fixed pill (KO | EN), bottom-left.
 * Dictionary keys are the Korean strings as rendered; values are the English edition.
 * Optional inline markup (<b>, <em>) is allowed in values; everything else is plain text.
 */
(function () {
  'use strict';

  var DICT = {
"# 구조": "# Architecture",
"# 설정: %USERPROFILE%\\.eduzoom\\settings.json (UTF-8 · 원자적 저장)": "# settings: %USERPROFILE%\\.eduzoom\\settings.json (UTF-8 · atomic writes)",
"# 실행하면 우측에 플로팅 패널 + 트레이 상주": "# launches a floating panel on the right and sits in the tray",
"# 직접 설치": "# manual install",
"# 캡처: Windows가 알려 주는 실제 사진 폴더 (OneDrive·한글 사용자명 대응)": "# capture: the real Pictures folder Windows reports (OneDrive, non-ASCII user names)",
".\\run.ps1 # PowerShell — .\\run.ps1 -Reinstall 로 재설치": ".\\run.ps1           # PowerShell — reinstall with .\\run.ps1 -Reinstall",
"350ms 타이머로 판정": "decided by a 350 ms timer",
"3가지 프리셋": "Three presets",
"Claude 웹세션 산출물을 정리한 공개 아카이브 · 원본 저장소 changgi/eduzoom · GitHub Pages(docs/)로 게시": "A public archive of Claude web-session output · source repo <code>changgi/eduzoom</code> · published via GitHub Pages (<code>docs/</code>)",
"Claude 웹세션 아카이브 · 강의 도구 · 2026-12-06": "Claude web-session archive · Lecture tools · 2026-12-06",
"EduZoom은 강의·발표 중 쓰는 Windows 오버레이입니다. 확대(Zoom)·그리기·형광펜·프리즈·렌즈·캡처를 단축키 하나로 꺼내 씁니다. 전체화면 앱에서는 Qt 단축키가 죽기 때문에 Windows 저수준 키보드 훅을": "EduZoom is a Windows overlay for lectures and presentations. Zoom, drawing, highlighter, freeze, lens and capture all come up from a single hotkey. Because Qt shortcuts die in full-screen apps, we attach a Windows low-level keyboard hook",
"GitHub 저장소": "GitHub repo",
"I 두 번 = 전체 화면, K 두 번 = 활성 창. Pictures 폴더에 바로 저장.": "I twice = full screen, K twice = active window. Saved straight into Pictures.",
"Lecture·Coding·Presentation — 상황별 기본값을 한 키로 전환.": "Lecture, Coding and Presentation — switch the defaults for each with one key.",
"OverlayWindow 화면 전체 투명 레이어 (마우스만 받음) FloatingPanel 단축키를 등록하는 항상 보이는 패널 GlobalHook WH_KEYBOARD_LL 보조 훅 └ QTimer.singleShot(0, fn) # Qt 메인 스레드로 전달": "OverlayWindow   full-screen transparent layer (mouse only)\nFloatingPanel   always-visible panel that registers hotkeys\nGlobalHook      WH_KEYBOARD_LL fallback hook\n  └ QTimer.singleShot(0, fn)  # hand off to the Qt main thread",
"QTimer.singleShot(0, fn)로 메인 스레드 전달": "QTimer.singleShot(0, fn) hands it to the main thread",
"README 전문": "Full README",
"WH_KEYBOARD_LL 보조 훅 추가": "added a WH_KEYBOARD_LL fallback hook",
"Z·X로 커서 위치를 최대 10배까지. 스텝 0.3, 화면 이동 없이 그 자리에서.": "Z and X zoom in on the cursor up to 10×. Steps of 0.3, in place, without moving the screen.",
"eduzoom/ ├── eduzoom.py # 1,356줄 · PyQt6 단일 파일 ├── requirements.txt # PyQt6 ├── run.bat / .ps1 # .venv 자동 생성 후 실행 (한글 경로 대응) ├── tests/ # test_source.py · test_runtime.py └── README.md # 단축키 표 · 설계 노트": "eduzoom/\n├── eduzoom.py        # 1,356 lines · single PyQt6 file\n├── requirements.txt  # PyQt6\n├── run.bat / .ps1    # creates .venv then runs (Korean paths handled)\n├── tests/            # test_source.py · test_runtime.py\n└── README.md         # hotkey table · design notes",
"move(-9999,-9999)로 화면 밖 이동": "move(-9999,-9999) off screen instead",
"run.bat # 처음 실행이면 .venv + PyQt6 자동 설치": "run.bat            # on first run, .venv + PyQt6 install automatically",
"© 2026 송창기 · 공개 아카이브 저장소": "© 2026 Changgi Song · public archive repository",
"강의 중 화면 어디든,": "Anywhere on screen mid-lecture,",
"강의·발표용 화면 확대·주석 오버레이": "Screen zoom and annotation overlay for lectures and presentations",
"공개 전 점검": "Pre-release check",
"구조": "Structure",
"구조와 규모": "Structure & scale",
"그리기 토글 (더블탭 = 전체 지우기)": "Toggle drawing (double-tap = clear all)",
"그리기·형광펜": "Draw · highlighter",
"기능": "Features",
"녹화 후편집을 기다리지 않는 도구": "A tool that does not wait for post-production",
"단계적 해제": "Step back out",
"단축키": "hotkeys",
"단축키 (일부)": "Hotkeys (excerpt)",
"단축키 27종 보기": "See all 27 hotkeys",
"더블탭": "double-tap",
"더블탭과 단일 키 충돌": "Double-tap collides with a single key",
"동작": "Action",
"라이브 강의에 필요한 것만": "Only what a live lecture needs",
"렌즈 토글": "Toggle lens",
"렌즈·프리즈": "Lens · freeze",
"변경 이력": "Change log",
"보조 수단으로만": "only as a fallback,",
"본문으로 건너뛰기": "Skip to content",
"붙여, 어떤 프로그램을 띄워도 키가 살아 있게 했습니다.": "so the keys stay alive whatever app is on screen.",
"설계 노트": "Design notes",
"설치 3줄": "Install in three lines",
"송창기": "Changgi Song",
"송창기 · Archive": "Changgi Song · Archive",
"쇼케이스 v1.0.0 · 최종 갱신 2026-12-08": "Showcase v1.0.0 · last updated 2026-12-08",
"수치": "Value",
"스포트라이트 렌즈로 시선을 모으고, 프리즈로 화면을 멈춘 뒤 그 위에 주석.": "Gather attention with the spotlight lens, freeze the screen, then annotate on top.",
"실측 규모": "Measured scale",
"실행": "Run",
"실행 안내": "How to run",
"실행 파일에 API 키나 개인정보는 없습니다. 설정은 사용자 PC의 %USERPROFILE%\\.eduzoom\\settings.json에만 저장됩니다. MIT 라이선스(원저자 표기 chgsong), public 저장소입니다.": "The executable holds no API keys or personal data. Settings are stored only on your own PC, in <code>%USERPROFILE%\\.eduzoom\\settings.json</code>. MIT licence (original author <code>chgsong</code>). This is a <b>public</b> repository.",
"이 페이지는 docs/의 정적 쇼케이스입니다. 저장소를 클론한 뒤 위 03 / GET STARTED의 명령과 README.md 절차를 그대로 따르면 됩니다.": "This page is the static showcase for <code>docs/</code>. Clone the repository, then follow the commands in <b>03 / GET STARTED</b> above and the <code>README.md</code> steps as written.",
"인스타그램 캐러셀 8장": "Instagram carousel · 8 cards",
"저장소 · 문서": "Repository · Docs",
"저장소입니다.": "repository.",
"전역 훅 설계": "Global-hook design",
"전체 화면 / 활성 창 캡처": "Capture full screen / active window",
"전체화면 앱에서 Qt 단축키 먹통": "Qt hotkeys go dead in full-screen apps",
"전체화면에서만 훅이 실질 동작, 모든 키는 CallNextHookEx로 원래 앱에 그대로 전달.": "The hook does the real work only in full screen, and every key passes through to the original app via CallNextHookEx.",
"제품군": "Products",
"주석 페이지 이동": "Move between annotation pages",
"주요 섹션": "Main sections",
"줄 (단일 파일)": "lines (single file)",
"즉시 캡처": "Instant capture",
"최대 확대": "max zoom",
"출처 · 고지": "Source · notice",
"커서 위치 확대 / 축소": "Zoom in / out at the cursor",
"커서 확대": "Cursor zoom",
"키": "Key",
"패널을 hide()하면 단축키가 죽음": "hide() on the panel kills the hotkeys",
"펜·화살표·사각형·타원·직선·텍스트·번호 8종, 색 5종, 굵기 1~40px.": "Eight tools — pen, arrow, rectangle, ellipse, line, text and number — five colours, 1–40px width.",
"포트폴리오": "Portfolio",
"프리즈 (더블탭 = 스크린샷)": "Freeze (double-tap = screenshot)",
"함정": "Pitfall",
"항목": "Item",
"해결": "Fix",
"형광펜 / 마커 토글": "Toggle highlighter / marker",
"확대하고 그린다": "zoom in and draw",
"훅 콜백이 다른 스레드": "Hook callback lands on another thread"
};
  var RULES = [];
  var TITLE_EN = "EduZoom v3.1.1 — Screen zoom and annotation overlay for lectures and presentations";
  var SITE_CSS = "";

  var KO = /[\uac00-\ud7af]/;
  var script = document.currentScript || document.querySelector('script[src*="i18n.js"]');
  var theme = (script && script.dataset && script.dataset.theme) || 'dark';
  var useBlocks = !(script && script.dataset && script.dataset.blocks === 'off');
  // Server-rendered React (Next.js) hydrates on load; touching the DOM before that
  // makes React throw removeChild errors. Sites set data-when="load" to translate after it.
  var whenLoad = !!(script && script.dataset && script.dataset.when === 'load') || window.__I18N_WHEN__ === 'load';

  var params;
  try { params = new URLSearchParams(location.search); } catch (e) { params = null; }

  /* ── 접속 환경 자동 언어 (2026-12-08) ──────────────────────────────────────
     우선순위: ① ?lang=ko|en  ② KO|EN 을 직접 눌러 저장한 localStorage  ③ 자동 판별.
     시간대가 Asia/Seoul 이거나 브라우저 언어가 ko* 이면 한국어, 그 외(해외 시간대 +
     비한국어 브라우저)면 영어. 외부 네트워크 요청 없음 — Intl·localStorage 만 쓴다. */
  var LKEY = 'ls-lang:' + (location.pathname.split('/')[1] || 'root');
  var qLang = '', savedLang = '';
  try { qLang = String((params && params.get('lang')) || '').toLowerCase(); } catch (e) { qLang = ''; }
  try { savedLang = String(localStorage.getItem(LKEY) || '').toLowerCase(); } catch (e) { savedLang = ''; }

  function autoLang() {
    try {
      var tz = '';
      try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) { tz = ''; }
      var nl = ((navigator.languages && navigator.languages[0]) || navigator.language || '').toLowerCase();
      if (tz === 'Asia/Seoul' || nl.indexOf('ko') === 0) return 'ko';
    } catch (e) { /* noop */ }
    return 'en';
  }

  var LANG = (qLang === 'ko' || qLang === 'en') ? qLang
           : (savedLang === 'ko' || savedLang === 'en') ? savedLang
           : autoLang();
  var isEN = LANG === 'en';

  /* 자동으로 정한 언어도 주소에 반영한다 — 일부 앱 스크립트가 ?lang= 을 직접 읽어
     데이터 라벨·영문 스냅샷을 고르기 때문(예: regional-balance-finder·semi-dashboard).
     방문 기록을 늘리지 않도록 replaceState 로만 바꾼다. */
  if (!qLang) {
    try {
      var u0 = new URL(location.href);
      u0.searchParams.set('lang', LANG);
      history.replaceState(null, '', u0.pathname + (u0.search || '') + u0.hash);
    } catch (e) { /* noop */ }
  }

  /* KO|EN 을 직접 누르면 그 선택을 저장한다 — 해외에서도 한국어로 고정되고 다음 방문에도 유지된다 */
  document.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('.ls a[lang], #lang-switch a[lang]') : null;
    if (!a) return;
    var v = String(a.getAttribute('hreflang') || a.getAttribute('lang') || '').toLowerCase();
    if (v !== 'ko' && v !== 'en') return;
    try { localStorage.setItem(LKEY, v); } catch (e) { /* noop */ }
  }, true);

  function norm(s) {
    return String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
  }
  function lookup(s) {
    var k = norm(s);
    if (!k || !KO.test(k)) return null;
    return Object.prototype.hasOwnProperty.call(DICT, k) ? DICT[k] : null;
  }

  /* Dynamic strings (counts, dates) — a short ordered rule list per site. */
  function ruleify(s) {
    if (!KO.test(s)) return null;
    var out = s;
    for (var i = 0; i < RULES.length; i++) {
      try { out = out.replace(new RegExp(RULES[i][0], RULES[i][1] || 'g'), RULES[i][2]); } catch (e) {}
    }
    return KO.test(out) || out === s ? null : out;
  }

  var ATTRS = ['placeholder', 'aria-label', 'title', 'alt', 'aria-description'];

  function applyAttrs(root) {
    var els = root.querySelectorAll('[placeholder],[aria-label],[title],[alt],[aria-description]');
    for (var i = 0; i < els.length; i++) {
      var el = els[i], a, v, t;
      for (var j = 0; j < ATTRS.length; j++) {
        a = ATTRS[j]; v = el.getAttribute(a);
        if (!v || !KO.test(v)) continue;
        t = lookup(v) || ruleify(v);
        if (t != null) el.setAttribute(a, t);
      }
    }
  }

  function applyTextNodes(root) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    var jobs = [], n, t, r;
    while ((n = walker.nextNode())) {
      if (!n.nodeValue || !KO.test(n.nodeValue)) continue;
      t = lookup(n.nodeValue);
      if (t != null) { jobs.push([n, t, 1]); continue; }
      r = ruleify(n.nodeValue);
      if (r != null) jobs.push([n, r, 0]);
    }
    for (var i = 0; i < jobs.length; i++) {
      if (!jobs[i][2]) { jobs[i][0].nodeValue = jobs[i][1]; continue; }
      var raw = jobs[i][0].nodeValue;
      var lead = (raw.match(/^\s*/) || [''])[0];
      var trail = (raw.match(/\s*$/) || [''])[0];
      jobs[i][0].nodeValue = lead + jobs[i][1] + trail;
    }
  }

  /* Block pass: a paragraph whose Korean text is split by inline markup (<b>, <br>, <em>)
     is matched as a whole against the dictionary. Interactive or media descendants are
     never replaced, so links, buttons, images and players keep working. */
  var BLOCK_SEL = 'h1,h2,h3,h4,h5,h6,p,li,td,th,summary,figcaption,dt,dd,blockquote,caption,label,span,div,strong,em,b,small';
  var GUARD = 'a,button,input,select,textarea,img,svg,video,iframe,audio,[role="button"],[onclick]';

  function applyBlocks(root) {
    var els = root.querySelectorAll(BLOCK_SEL), i, el, t;
    for (i = 0; i < els.length; i++) {
      el = els[i];
      if (el.children.length === 0) continue;
      if (!KO.test(el.textContent)) continue;
      // Only paragraphs that are *split* by inline markup (own text + element children)
      // are block-replaced. A container whose Korean all lives in one styled child
      // (e.g. <div class="ph"><i></i><b>실측 규모</b></div>) keeps its structure and is
      // translated at the text-node level instead.
      var ownKo = false;
      for (var cn = el.firstChild; cn; cn = cn.nextSibling) {
        if (cn.nodeType === 3 && KO.test(cn.nodeValue)) { ownKo = true; break; }
      }
      if (!ownKo) continue;
      t = lookup(el.innerText) || lookup(el.textContent) || ruleify(el.innerText);
      if (t == null) continue;
      // A block that contains links or buttons is replaced only when the EN edition
      // carries its own <a> markup (interactive parts would otherwise be lost).
      if (el.querySelector(GUARD) && t.indexOf('<a ') === -1) continue;
      el.innerHTML = t;
    }
  }

  function applyAll() {
    if (useBlocks) applyBlocks(document.body);
    applyTextNodes(document.body);
    applyAttrs(document.body);
    if (TITLE_EN && document.title !== TITLE_EN) document.title = TITLE_EN;
    document.documentElement.lang = 'en';
  }

  // ── Toggle pill ────────────────────────────────────────────────────────────
  var CSS = '' +
    '#lang-switch{position:fixed;left:12px;bottom:12px;z-index:2147483000;display:flex;align-items:center;' +
    'gap:2px;padding:3px;border-radius:999px;border:1px solid var(--ls-line);background:var(--ls-bg);' +
    '-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);box-shadow:0 6px 22px rgba(0,0,0,.28);' +
    'font:700 12px/1 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;' +
    'letter-spacing:.04em}' +
    '#lang-switch .ls-sep{width:1px;height:16px;background:var(--ls-line)}' +
    '#lang-switch a{display:inline-flex;align-items:center;justify-content:center;min-width:44px;height:44px;' +
    'border-radius:999px;color:var(--ls-dim);text-decoration:none;transition:background-color .18s,color .18s}' +
    '#lang-switch a:hover{color:var(--ls-ink);background:var(--ls-hover)}' +
    '#lang-switch a:focus-visible{outline:2px solid var(--ls-focus);outline-offset:2px}' +
    '#lang-switch a[aria-current="true"]{background:var(--ls-on);color:var(--ls-onink)}' +
    '#lang-switch[data-theme="dark"]{--ls-bg:rgba(16,20,30,.82);--ls-line:rgba(255,255,255,.18);--ls-ink:#f8fafc;' +
    '--ls-dim:#c8d1e0;--ls-hover:rgba(255,255,255,.10);--ls-on:#e2e8f0;--ls-onink:#0b1220;--ls-focus:#7dd3fc}' +
    '#lang-switch[data-theme="light"]{--ls-bg:rgba(255,255,255,.88);--ls-line:rgba(15,23,42,.16);--ls-ink:#0f172a;' +
    '--ls-dim:#3f4a5c;--ls-hover:rgba(15,23,42,.06);--ls-on:#0f172a;--ls-onink:#ffffff;--ls-focus:#0ea5e9}' +
    '@media print{#lang-switch{display:none}}';

  function hrefFor(lang) {
    var u;
    try { u = new URL(location.href); } catch (e) { return lang === 'en' ? '?lang=en' : '?'; }
    /* KO 도 ?lang=ko 로 남긴다 — 해외 접속자가 링크를 복사·북마크해도 한국어로 고정된다 */
    u.searchParams.set('lang', lang === 'en' ? 'en' : 'ko');
    return u.pathname + (u.search || '') + u.hash;
  }

  function buildToggle() {
    if (document.getElementById('lang-switch')) return;
    var st = document.createElement('style');
    st.textContent = CSS + SITE_CSS;
    document.head.appendChild(st);
    var box = document.createElement('div');
    box.id = 'lang-switch';
    box.setAttribute('data-theme', theme);
    box.setAttribute('role', 'group');
    box.setAttribute('aria-label', isEN ? 'Language' : '언어 / Language');
    box.innerHTML =
      '<a href="' + hrefFor('ko').replace(/"/g, '%22') + '" lang="ko" hreflang="ko"' + (isEN ? '' : ' aria-current="true"') + '>KO</a>' +
      '<span class="ls-sep" aria-hidden="true"></span>' +
      '<a href="' + hrefFor('en').replace(/"/g, '%22') + '" lang="en" hreflang="en"' + (isEN ? ' aria-current="true"' : '') + '>EN</a>';
    document.body.appendChild(box);
  }

  function start() {
    buildToggle();
    if (!isEN) return;
    applyAll();
    // dynamic content (React views, hub-nav, tab panels) — re-apply as it appears
    var pending = false;
    var obs = new MutationObserver(function () {
      if (pending) return;
      pending = true;
      setTimeout(function () { pending = false; applyAll(); }, 40);
    });
    obs.observe(document.body, { childList: true, subtree: true, characterData: true });
    // Heavy dashboards stream panels in for several seconds after hydration; keep
    // sweeping for a while so no panel is left in the source language.
    var sweeps = 0;
    var timer = setInterval(function () {
      applyAll();
      if (++sweeps >= 30) clearInterval(timer);
    }, 400);
  }

  function boot() {
    var delay = Number((script && script.dataset && script.dataset.delay) || window.__I18N_DELAY__ || 0);
    if (delay > 0) setTimeout(start, delay);
    else start();
  }
  function afterLoad() {
    var d = Number((script && script.dataset && script.dataset.delay) || 150);
    setTimeout(start, d > 0 ? d : 150);
  }
  if (document.readyState === 'complete') { whenLoad ? afterLoad() : boot(); }
  else if (whenLoad) window.addEventListener('load', afterLoad);
  else if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
