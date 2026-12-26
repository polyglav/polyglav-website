(function () {
  var INSTALLS = {
    polyglav: {
      curl: {
        cmd: 'curl -fsSL https://raw.githubusercontent.com/polyglav/polyglav/refs/heads/main/install.sh | sh',
        next: 'polyglav',
        note: 'Installs with uv or pipx when available, otherwise pip. Adds pip or Windows readline support when missing.'
      },
      docker: {
        cmd: [
          'git clone https://github.com/polyglav/polyglav',
          'cd polyglav',
          'docker build -t polyglav .'
        ].join('\n'),
        next: 'docker run --rm -p 127.0.0.1:8787:8787 -e POLYGLAV_TOKEN polyglav',
        note: 'Builds the image. Set POLYGLAV_TOKEN first; the run command serves the HTTP API on 127.0.0.1:8787.'
      },
      pip: {
        cmd: [
          'python3 -m venv .venv',
          '.venv/bin/pip install polyglav'
        ].join('\n'),
        next: '.venv/bin/polyglav',
        note: 'Installs into a project virtual environment. Python 3.11 or newer.'
      },
      pipx: {
        cmd: 'pipx install polyglav',
        next: 'polyglav',
        note: 'Python 3.11 or newer. Installs into an isolated environment.'
      },
      source: {
        cmd: [
          'git clone https://github.com/polyglav/polyglav',
          'cd polyglav',
          'python3 -m venv .venv',
          '.venv/bin/pip install -e .'
        ].join('\n'),
        next: '.venv/bin/polyglav',
        note: 'Editable install for development. Python 3.11 or newer.'
      },
      uv: {
        cmd: 'uv tool install polyglav',
        next: 'polyglav',
        note: 'Python 3.11 or newer. Isolated tool install, no venv required.'
      }
    },
    hub: {
      docker: {
        cmd: [
          'git clone https://github.com/polyglav/polyglav-hub',
          'cd polyglav-hub',
          'docker build -t polyglav-hub .',
          'docker run -d --name polyglav-hub \\',
          '  -p 127.0.0.1:8080:8080 \\',
          '  -e POLYGLAV_HUB_SECRET_KEY=change-me \\',
          '  -v "$PWD/data:/data" \\',
          '  polyglav-hub'
        ].join('\n'),
        note: 'Runs migrations on startup, stores data under /data, and serves on loopback port 8080. Keep it behind a reverse proxy for network access.'
      },
      pipx: {
        cmd: [
          'pipx install "polyglav-hub[server]"',
          'polyglav-hub db upgrade',
          'polyglav-hub packages sync',
          'polyglav-hub serve --host 127.0.0.1 --port 8080'
        ].join('\n'),
        note: 'Python 3.11 or newer. Use [server,agent] to include the optional embedded Polyglav runtime.'
      },
      pip: {
        cmd: [
          'python3 -m venv .venv',
          '. .venv/bin/activate',
          'pip install "polyglav-hub[server,agent]"',
          'polyglav-hub db upgrade',
          'polyglav-hub packages sync',
          'polyglav-hub serve --host 127.0.0.1 --port 8080'
        ].join('\n'),
        note: 'Installs in a project virtual environment. Profile settings and secret storage work without the agent extra.'
      },
      source: {
        cmd: [
          'git clone https://github.com/polyglav/polyglav-hub',
          'cd polyglav-hub',
          'python3 -m venv .venv',
          '. .venv/bin/activate',
          'pip install -e ".[server,agent]"',
          'polyglav-hub db upgrade',
          'polyglav-hub packages sync',
          'polyglav-hub serve --host 127.0.0.1 --port 8080'
        ].join('\n'),
        note: 'Editable development install. Run pip install -e ".[dev]" for pytest, ruff, mypy, and coverage.'
      }
    }
  };

  function fallbackCopy(text) {
    var area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.top = '-1000px';
    document.body.appendChild(area);
    area.select();
    try { document.execCommand('copy'); } catch (err) {}
    document.body.removeChild(area);
  }

  function bindCopy(button, getText) {
    if (!button) return;
    var label = button.textContent;
    var timer = null;
    button.addEventListener('click', function () {
      var text = getText();
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).catch(function () { fallbackCopy(text); });
      } else {
        fallbackCopy(text);
      }
      button.textContent = 'Copied';
      if (timer) clearTimeout(timer);
      timer = setTimeout(function () { button.textContent = label; }, 1600);
    });
  }

  function initInstall(root) {
    var installs = INSTALLS[root.dataset.install];
    var tabs = Array.prototype.slice.call(root.querySelectorAll('.install-tab'));
    var panel = root.querySelector('[data-install-panel]');
    var cmd = root.querySelector('[data-install-cmd]');
    var note = root.querySelector('[data-install-note]');
    var copyBtn = root.querySelector('[data-install-copy]');
    if (!installs || !tabs.length || !cmd) return;

    function applyInstall(key, scroll) {
      var item = installs[key];
      if (!item) return;
      cmd.textContent = item.next ? item.cmd + '\n' + item.next : item.cmd;
      if (note) note.textContent = item.note || '';
      if (copyBtn) copyBtn.textContent = 'Copy';
      tabs.forEach(function (tab) {
        var on = tab.dataset.key === key;
        tab.setAttribute('aria-selected', on ? 'true' : 'false');
        tab.tabIndex = on ? 0 : -1;
        if (on) {
          if (panel && tab.id) panel.setAttribute('aria-labelledby', tab.id);
          if (scroll) tab.scrollIntoView({ block: 'nearest', inline: 'nearest' });
        }
      });
    }

    tabs.forEach(function (tab, pos) {
      tab.addEventListener('click', function () { applyInstall(tab.dataset.key, true); });
      tab.addEventListener('keydown', function (event) {
        var target = null;
        if (event.key === 'ArrowRight') target = (pos + 1) % tabs.length;
        else if (event.key === 'ArrowLeft') target = (pos - 1 + tabs.length) % tabs.length;
        else if (event.key === 'Home') target = 0;
        else if (event.key === 'End') target = tabs.length - 1;
        if (target === null) return;
        event.preventDefault();
        tabs[target].focus();
        applyInstall(tabs[target].dataset.key, true);
      });
    });

    bindCopy(copyBtn, function () { return cmd.textContent; });
    applyInstall(root.dataset.default || tabs[0].dataset.key);
  }

  document.querySelectorAll('[data-install]').forEach(initInstall);

  document.querySelectorAll('[data-copy]').forEach(function (button) {
    var target = document.querySelector(button.getAttribute('data-copy'));
    if (target) bindCopy(button, function () { return target.textContent.trim(); });
  });

  /* Polyglav use-case session player */
  var MODEL = 'ollama/gpt-oss:20b';
  var GLYPHS = {
    thought: '\u2713', call: '\u21b3', worked: '\u2713', write: '\u2192', plan: '#', todo: '-',
    run: '$', ask: '?', approved: '\u2713', done: '\u2713', fetch: '\u2193', summary: '~'
  };
  var SCENES = {
    team: {
      title: '~/demo:main', mode: 'read',
      desc: 'One request becomes a hierarchical team of four roles, created through the catalog.',
      prompt: 'Create a team to work on Polyglav.',
      lines: [
        { k: 'summary', t: '1 read, 1 thought' },
        { k: 'ask', t: 'Allow "catalog"? This run needs write mode. [Y/n]' },
        { k: 'approved', t: 'approved' },
        { k: 'summary', t: '5 tools, 1 thought' },
        { k: 'prose', t: 'Created a hierarchical team of 4 roles.' },
        { k: 'done', t: 'Done (32s, 126.8k tokens)' }
      ]
    },
    ship: {
      title: '~/project:main', mode: 'write',
      desc: 'A planner, a programmer and a reviewer take one feature from request to green tests.',
      prompt: 'Add retry with backoff to the fetch client and keep tests green',
      lines: [
        { k: 'summary', t: '1 thought' },
        { k: 'call', t: 'Call planner' },
        { k: 'summary', t: '2 reads, 1 thought', sub: true },
        { k: 'worked', t: 'Worked: planner (3s, 3.1k tokens)' },
        { k: 'call', t: 'Call programmer' },
        { k: 'summary', t: '3 edits, 5 reads, 2 thoughts', sub: true },
        { k: 'worked', t: 'Worked: programmer (9s, 9.2k tokens)' },
        { k: 'ask', t: 'Shell pytest -q - approve? [Y/n]' },
        { k: 'approved', t: 'approved' },
        { k: 'summary', t: '1 command, 1 thought' },
        { k: 'call', t: 'Call reviewer' },
        { k: 'summary', t: '1 read, 1 thought', sub: true },
        { k: 'worked', t: 'Worked: reviewer (3s, 2.8k tokens)' },
        { k: 'prose', t: 'Retry helper added, three call sites updated, tests green.' },
        { k: 'done', t: 'Done (22s, 14.8k tokens)' }
      ]
    },
    plan: {
      title: '~/migrations:main', mode: 'write',
      desc: 'A durable plan survives compaction: instructions, decisions, role split and current work.',
      prompt: 'Migrate the CLI to argparse, keep it working across several sessions',
      lines: [
        { k: 'summary', t: '2 tools, 6 reads, 2 thoughts' },
        { k: 'call', t: 'Call programmer' },
        { k: 'summary', t: '4 edits, 3 reads, 2 thoughts', sub: true },
        { k: 'worked', t: 'Worked: programmer (41s, 28.1k tokens)' },
        { k: 'prose', t: 'Stage 1 merged. Plan and todo saved; both survive compaction.' },
        { k: 'done', t: 'Done (52s, 74.3k tokens)' }
      ]
    },
    jobs: {
      title: '~/notes:main', mode: 'write',
      desc: 'The bundled jobs plugin adds a scheduler. One Tuesday prompt becomes an approved cron job.',
      prompt: 'Keep docs and changelog fresh every Tuesday at 09:00',
      lines: [
        { k: 'ask', t: 'Shell polyglav jobs add docs-refresh --cron "0 9 * * 2" ... - approve? [Y/n]' },
        { k: 'approved', t: 'approved' },
        { k: 'summary', t: '1 command, 1 thought' },
        { k: 'prose', t: 'Job docs-refresh approved. Runs every Tuesday at 09:00; start the scheduler with polyglav jobs daemon.' },
        { k: 'done', t: 'Done (8s, 2.9k tokens)' }
      ]
    },
    fleet: {
      title: '~/work:main', mode: 'write',
      desc: 'The bundled fleet plugin gives each folder its own agent and a supervisor to watch them while you are away.',
      prompt: 'One agent per folder under ~/work, show me them all',
      lines: [
        { k: 'ask', t: 'Shell polyglav fleet status - approve? [Y/n]' },
        { k: 'approved', t: 'approved' },
        { k: 'summary', t: '1 command, 1 thought' },
        { k: 'prose', t: 'api, web, cli, and infra are running. /status summarizes the fleet.' },
        { k: 'done', t: 'Done (6s, 3.1k tokens)' }
      ]
    }
  };

  function initPlayer(root) {
    var tabs = Array.prototype.slice.call(root.querySelectorAll('.scene-btn'));
    var scenes = tabs.map(function (tab) { return SCENES[tab.dataset.scene]; }).filter(Boolean);
    tabs = tabs.filter(function (tab) { return SCENES[tab.dataset.scene]; });
    if (!tabs.length) return;

    var body = root.querySelector('.term-body');
    var desc = root.querySelector('.scene-desc');
    var tag = root.querySelector('.term-tag');
    var termEl = root.querySelector('.term');
    var titleEl = root.querySelector('.term-title');
    var progress = root.querySelector('.term-progress span');
    var stage = root.querySelector('.stage');
    var summary = root.querySelector('.term-summary');
    var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    var runId = 0;
    var paused = false;
    var visible = false;
    var started = false;

    function wait(ms) { return new Promise(function (resolve) { setTimeout(resolve, ms); }); }

    function pad(n) { return (n < 10 ? '0' : '') + n; }

    function row(kind, text, glyph) {
      var line = document.createElement('div');
      line.className = 'tl tl-' + kind;
      var mark = document.createElement('span');
      mark.className = 'tl-mark';
      mark.textContent = glyph === undefined ? (GLYPHS[kind] || '') : glyph;
      var span = document.createElement('span');
      span.className = 'tl-text';
      span.textContent = text;
      line.appendChild(mark);
      line.appendChild(span);
      return line;
    }

    function rowHtml(kind, html) {
      var line = document.createElement('div');
      line.className = 'tl tl-' + kind;
      var mark = document.createElement('span');
      mark.className = 'tl-mark';
      var span = document.createElement('span');
      span.className = 'tl-text';
      span.innerHTML = html;
      line.appendChild(mark);
      line.appendChild(span);
      return line;
    }

    function banner(scene) {
      var frag = document.createDocumentFragment();
      var label = scene.mode.charAt(0).toUpperCase() + scene.mode.slice(1);
      frag.appendChild(rowHtml('title', '<strong>Polyglav</strong> <span class="path">' + scene.title + '</span>'));
      frag.appendChild(row('help', '/help to list commands'));
      frag.appendChild(row('mode', '@ ' + label + ' mode (' + MODEL + ')'));
      return frag;
    }

    function chrome(i) {
      var scene = scenes[i];
      termEl.className = 'term is-' + scene.mode;
      titleEl.textContent = scene.title;
      tag.textContent = pad(i + 1) + ' / ' + pad(scenes.length);
      desc.textContent = scene.desc;
      if (summary) summary.textContent = scene.desc;
    }

    function staticScene(i) {
      runId++;
      body.innerHTML = '';
      chrome(i);
      var scene = scenes[i];
      body.appendChild(banner(scene));
      body.appendChild(row('prompt', scene.prompt, '>'));
      scene.lines.forEach(function (l) {
        var line = row(l.k, l.t, l.g);
        if (l.sub) line.classList.add('sub');
        line.style.opacity = '1';
        line.style.transform = 'none';
        body.appendChild(line);
      });
      progress.style.width = '100%';
      body.scrollTop = body.scrollHeight;
    }

    function reveal(line) {
      line.style.opacity = '1';
      line.style.transform = 'none';
    }

    function advanceLater(i, id) {
      setTimeout(function tick() {
        if (id !== runId) return;
        if (paused || !visible) {
          setTimeout(tick, 900);
          return;
        }
        go((i + 1) % scenes.length);
      }, 3000);
    }

    async function play(i) {
      var id = ++runId;
      var scene = scenes[i];
      body.innerHTML = '';
      chrome(i);
      progress.style.width = '0%';

      body.appendChild(banner(scene));
      progress.style.width = '4%';

      var prompt = row('prompt', '', '>');
      var typed = prompt.querySelector('.tl-text');
      var caret = document.createElement('span');
      caret.className = 'caret';
      typed.appendChild(caret);
      body.appendChild(prompt);
      body.scrollTop = body.scrollHeight;

      var text = scene.prompt;
      for (var c = 1; c <= text.length; c += 1) {
        if (id !== runId) return;
        caret.remove();
        typed.textContent = text.slice(0, c);
        if (c < text.length) typed.appendChild(caret);
        if (c % 2 === 0) await wait(13);
      }
      if (id !== runId) return;
      await wait(300);
      progress.style.width = '10%';

      for (var n = 0; n < scene.lines.length; n += 1) {
        if (id !== runId) return;
        var l = scene.lines[n];
        var line = row(l.k, l.t, l.g);
        if (l.sub) line.classList.add('sub');
        body.appendChild(line);
        void line.offsetWidth;
        reveal(line);
        progress.style.width = (14 + ((n + 1) / scene.lines.length) * 82) + '%';
        body.scrollTop = body.scrollHeight;
        await wait(l.k === 'prose' ? 620 : 380);
      }

      if (id !== runId) return;
      progress.style.width = '100%';
      if (started && !reduced) advanceLater(i, id);
    }

    function go(i) {
      tabs.forEach(function (tab, n) {
        tab.setAttribute('aria-pressed', n === i ? 'true' : 'false');
      });
      if (reduced) staticScene(i);
      else play(i);
    }

    tabs.forEach(function (tab, pos) {
      tab.addEventListener('click', function () {
        started = true;
        go(pos);
      });
    });

    stage.addEventListener('mouseenter', function () { paused = true; });
    stage.addEventListener('mouseleave', function () { paused = false; });
    stage.addEventListener('focusin', function () { paused = true; });
    stage.addEventListener('focusout', function () { paused = false; });
    stage.addEventListener('pointerdown', function () { paused = true; });
    stage.addEventListener('pointerup', function () { paused = false; });
    stage.addEventListener('pointercancel', function () { paused = false; });

    if (reduced) {
      staticScene(0);
    } else if ('IntersectionObserver' in window) {
      var observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          visible = entry.isIntersecting;
          if (visible && !started) {
            started = true;
            play(0);
          }
        });
      }, { threshold: 0.25 });
      observer.observe(stage);
    } else {
      visible = true;
      started = true;
      play(0);
    }

    document.addEventListener('visibilitychange', function () {
      paused = document.hidden;
    });
  }

  document.querySelectorAll('[data-player]').forEach(initPlayer);

  /* Polyglav Hub tour */
  var tourBody = document.getElementById('tour-body');
  if (tourBody) {
    var TOUR = {
      pages: {
        title: 'Pages',
        desc: 'A nested page tree with blocks, comments, links, history, and a shared editor.',
        lines: [
          ['title', 'Pages / Welcome to Pages'],
          ['prompt', '> Open a page and add a task block'],
          ['prose', 'Welcome to Pages'],
          ['dim', '  Heading, paragraph, callout, task, quote, code, page link, file, image'],
          ['summary', '  Block menu: Move up, Move down, Duplicate, Delete'],
          ['prose', '  Comment: Can we add a short getting started section?'],
          ['done', '  Saved']
        ]
      },
      databases: {
        title: 'Databases',
        desc: 'Typed records, relations, page references, filters, sorts, and multiple views.',
        lines: [
          ['title', 'Databases / Recipes'],
          ['prompt', '> Filter Published, sort by title'],
          ['prose', 'Bread      Published   Rating 5'],
          ['prose', 'Salad      Published   Rating 3'],
          ['dim', '  Views: All recipes, By status, Calendar, Gallery, Compact'],
          ['summary', '  Fields: status, rating, updated, ingredients, page'],
          ['done', '  View saved']
        ]
      },
      polyglav: {
        title: 'Polyglav',
        desc: 'Full-page chat with sessions, thinking, tool activity, and permission prompts.',
        lines: [
          ['title', 'Polyglav / Polyglav demo'],
          ['prompt', '> Hi, Poly!'],
          ['prose', "Hi! I'm Polyglav, running inside this Hub workspace. What would you like me to do?"],
          ['prompt', '> Summarize the Recipes database'],
          ['summary', '  Thinking / Tool activity: databases.query_records'],
          ['prose', 'Recipes has 3 records. Two are Published and one is Draft.'],
          ['done', '  Done (128 tokens)']
        ]
      },
      assistant: {
        title: 'Assistant',
        desc: 'The shared Chat assistant follows the current page, record, or app context.',
        lines: [
          ['title', 'Assistant / Welcome to Pages'],
          ['prompt', '> Summarize this page'],
          ['summary', '  Scope: This app / All apps / Web'],
          ['prose', 'This page covers Pages blocks, comments, links, history, and the shared editor.'],
          ['dim', '  Use the open-in-chat action to continue in the Polyglav app.'],
          ['done', '  Ready']
        ]
      }
    };
    var tourButtons = Array.prototype.slice.call(document.querySelectorAll('.tour-btn'));
    var tourTitle = document.getElementById('tour-title');
    var tourTag = document.getElementById('tour-tag');
    var tourDesc = document.getElementById('tour-desc');
    var tourSummary = document.getElementById('tour-summary');

    function showScene(key) {
      var scene = TOUR[key];
      if (!scene) return;
      var index = Object.keys(TOUR).indexOf(key);
      tourButtons.forEach(function (button) {
        button.setAttribute('aria-pressed', button.dataset.scene === key ? 'true' : 'false');
      });
      tourTitle.textContent = scene.title;
      tourTag.textContent = pad(index + 1) + ' / ' + pad(Object.keys(TOUR).length);
      tourDesc.textContent = scene.desc;
      if (tourSummary) tourSummary.textContent = scene.desc;
      tourBody.innerHTML = '';
      scene.lines.forEach(function (line) {
        var rowEl = document.createElement('div');
        rowEl.className = 'tl tl-' + line[0];
        var mark = document.createElement('span');
        mark.className = 'tl-mark';
        var text = document.createElement('span');
        text.className = 'tl-text';
        text.textContent = line[1];
        rowEl.appendChild(mark);
        rowEl.appendChild(text);
        tourBody.appendChild(rowEl);
      });
    }

    tourButtons.forEach(function (button) {
      button.addEventListener('click', function () { showScene(button.dataset.scene); });
    });
    showScene('pages');
  }

  /* mobile navigation */
  var mobileNav = document.querySelector('.nav-mobile');
  if (mobileNav) {
    mobileNav.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', function () { mobileNav.open = false; });
    });
  }
  document.addEventListener('click', function (event) {
    document.querySelectorAll('details.nav-mobile[open]').forEach(function (item) {
      if (!item.contains(event.target)) item.open = false;
    });
  });
  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') {
      document.querySelectorAll('details.nav-mobile[open]').forEach(function (item) { item.open = false; });
    }
  });
})();
