/* CITU Arcade - main controller. All compiler results come from the Python API (/api/run). */
(function () {
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode: ignore */ } }
  };

  const state = { result: null, busy: false, examples: [], runToken: 0, bubbleTimer: null };

  /* ---------------------------------------------------------- mascot + speech */
  const mascot = Mascot.attach($('mascot'), $('moodTag'));
  $('logoMascot').innerHTML = Mascot.html('friendly', [1, 0, 22, 15]);

  function say(text, mood) {
    if (mood) mascot.set(mood);
    const el = $('bubbleText');
    clearInterval(state.bubbleTimer);
    let i = 0;
    el.textContent = '';
    state.bubbleTimer = setInterval(() => {
      el.textContent = text.slice(0, ++i);
      if (i >= text.length) clearInterval(state.bubbleTimer);
    }, 18);
  }

  /* --------------------------------------------------------------- background */
  (function bg() {
    const box = $('bg');
    const words = ['agar', 'magar', 'jabtak', 'shuro', 'khatam', 'likho', 'medalo', 'int32', ';', '{ }', '0x1F', 'TAC'];
    for (let i = 0; i < 16; i++) {
      const s = document.createElement('span');
      s.textContent = words[i % words.length];
      s.style.left = (Math.random() * 96) + '%';
      s.style.animationDuration = (28 + Math.random() * 30) + 's';
      s.style.animationDelay = (-Math.random() * 40) + 's';
      s.style.fontSize = (12 + Math.random() * 14) + 'px';
      box.appendChild(s);
    }
  })();

  /* ------------------------------------------------------------------ editor */
  const editor = new CituEditor({
    textarea: $('code'), hl: $('hl'), gutter: $('gutter'), scroll: $('codeScroll'),
    onChange: () => { store.set('citu.code', editor.value); calmMascot(); },
    onCursor: (l, c) => { $('cursorPos').textContent = `Ln ${l}, Col ${c}`; }
  });
  let calmTimer = null;
  function calmMascot() {
    clearTimeout(calmTimer);
    calmTimer = setTimeout(() => { if (!state.busy && mascot.mood !== 'friendly') { mascot.set('friendly'); } }, 1500);
  }

  /* ------------------------------------------------------------------ stages */
  Stages.renderMap($('stageGrid'), $('timeline'), (i) => openStage(i));
  FightClub.init($('fight'));
  VMD.init($('vmd'));
  Courtroom.init($('court'), (line, col) => { editor.goto(line, col); $('editorBox').scrollIntoView({ behavior: 'smooth', block: 'center' }); });

  function openStage(i, opts) {
    Stages.openDrawer(i, state.result, opts);
    if (!(opts && opts.debug)) mascot.set('professor');
  }
  $('scrim').addEventListener('click', () => Stages.closeDrawer());
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') Stages.closeDrawer(); });
  Stages.onClose = () => { if (!state.busy) mascot.set(state.result && !state.result.ok ? 'angry' : state.result ? 'champion' : 'friendly'); };
  Stages.onOpen = (i, st) => {
    if (state.debugging) {
      const S = Stages.STAGES[i];
      const failed = st && st.status === 'fail';
      say(failed ? `Yahan ghalti mili: ${S.loc}. Courtroom mein asli error dekho.` : `${S.loc}: ${S.funny}`, failed ? 'angry' : 'professor');
    }
  };

  /* ------------------------------------------------------------------ examples */
  async function loadExamples() {
    try {
      state.examples = await (await fetch('/api/examples')).json();
    } catch (e) { state.examples = []; }
    const sel = $('examples');
    sel.innerHTML = '<option value="">Example chuno...</option>' +
      state.examples.map((x, i) => `<option value="${i}">${esc(x.title)} — ${esc(x.tag)}</option>`).join('');
    sel.addEventListener('change', () => {
      const ex = state.examples[+sel.value];
      if (ex) { editor.value = ex.source; store.set('citu.code', ex.source); say(`${ex.title} load ho gaya. RUN dabao!`, 'friendly'); }
      sel.value = '';
    });
    const saved = store.get('citu.code', null);
    editor.value = saved != null ? saved : (state.examples[0] ? state.examples[0].source : 'likho(1 + 2);');
  }

  /* -------------------------------------------------------------------- recent */
  function renderRecent() {
    const list = store.get('citu.recent', []), box = $('recent');
    if (!list.length) { box.innerHTML = '<div class="muted">Abhi koi program nahi. Pehla successful RUN yahan save hoga.</div>'; return; }
    box.innerHTML = '';
    list.forEach((r) => {
      const b = document.createElement('button');
      b.className = 'recent-item';
      b.innerHTML = `<span class="r-title">${esc(r.title)}</span><span class="r-meta">${r.lines} lines · ${esc(r.when)}</span>`;
      b.addEventListener('click', () => { editor.value = r.code; store.set('citu.code', r.code); say('Purana program wapas aa gaya!', 'friendly'); window.scrollTo({ top: 0, behavior: 'smooth' }); });
      box.appendChild(b);
    });
  }
  function remember(code) {
    const first = code.split('\n').map(l => l.trim()).find(l => l && !l.startsWith('//')) || 'program';
    const comment = (code.split('\n').find(l => l.trim().startsWith('//')) || '').replace(/^\s*\/\/\s*/, '');
    const known = state.examples.find(x => x.source === code);
    const entry = { code, title: (known ? known.title : (comment || first)).slice(0, 38), lines: code.split('\n').length,
                    when: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) };
    const list = store.get('citu.recent', []).filter(r => r.code !== code);
    list.unshift(entry);
    store.set('citu.recent', list.slice(0, 6));
    renderRecent();
  }

  /* ----------------------------------------------------------------- run flow */
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));

  function setBusy(b) {
    state.busy = b;
    $('runBtn').disabled = b; $('debugBtn').disabled = b;
    $('runBtn').classList.toggle('busy', b);
  }

  async function animateLights(res, token) {
    for (let i = 0; i < Stages.STAGES.length; i++) {
      if (token !== state.runToken) return;
      const S = Stages.STAGES[i], st = res.stages[i];
      Stages.setStatus(S.id, 'running');
      await sleep(70);
      Stages.setStatus(S.id, st.status, Stages.summaryFor(i, st));
    }
  }

  function renderConsole(res) {
    const c = $('console'), chips = $('runChips');
    chips.innerHTML = '';
    const chip = (t, cls) => { const s = document.createElement('span'); s.className = 'chip ' + (cls || ''); s.textContent = t; chips.appendChild(s); };
    if (res.run) {
      let html = res.output.length ? esc(res.output.join('\n')) : '<span class="muted">(koi output nahi)</span>';
      if (res.run.truncated) html += `\n<span class="muted">... (sirf pehli ${res.output.length} lines, kul ${res.run.lines})</span>`;
      if (res.run.status === 'error') html += `\n<span class="rt-err">✖ ${esc(res.run.message)}</span>`;
      c.innerHTML = html;
      chip(`${res.run.steps} steps`);
      if (res.verify && res.verify.tac_matches_vm) chip('TAC = VM ✔', 'good');
    } else {
      const bad = res.errors[0];
      c.innerHTML = `<span class="rt-err">✖ Compile nahi hua.</span>\n<span class="muted">${bad ? esc(bad.phase) + ' ki ghalti, Courtroom mein dekho.' : ''}</span>`;
    }
    if (res.optimizer) {
      const lv = res.optimizer.levels, first = lv[0].count, last = lv[lv.length - 1].count;
      chip(`TAC ${first} → ${last}${first ? ` (-${Math.round(1000 * (first - last) / first) / 10}%)` : ''}`, last < first ? 'good' : '');
    }
  }

  async function run(debug) {
    if (state.busy) return;
    const token = ++state.runToken;
    setBusy(true); state.debugging = false;
    Stages.closeDrawer();
    Stages.reset();
    Courtroom.idle();
    FightClub.empty('Kachra Monster spawn ho raha hai...');
    VMD.clear('Executable ban rahi hai...');
    editor.markErrors([]);
    say(Roasts.pick(Roasts.BUBBLES.thinking), 'thinking');
    $('console').innerHTML = '<span class="muted">&gt; compile ho raha hai...</span>';
    $('runChips').innerHTML = '';
    let res;
    try {
      const r = await fetch('/api/run', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ source: editor.value, lang: $('lang').value, goal: (window.Game && Game.activeGoal()) || undefined }) });
      res = await r.json();
      if (!r.ok || !res.stages) throw new Error(res.error || 'server error');
    } catch (e) {
      $('console').innerHTML = `<span class="rt-err">✖ Server se baat nahi ho saki.</span>\n<span class="muted">Terminal mein <code>python web/server.py</code> chal raha hai? (${esc(e.message)})</span>`;
      say('Server so gaya lagta hai. Terminal check karo!', 'angry');
      setBusy(false); return;
    }
    state.result = res;
    await animateLights(res, token);
    if (token !== state.runToken) return;

    renderConsole(res);
    FightClub.setResult(res);
    loadTrace(res, token);
    CituBus.emit('run', { res, source: editor.value, goal_result: res.goal_result });
    $('pipeSummary').textContent = res.ok ? 'Sab 10 locations pass. Kisi par bhi click karke andar jhaank lo.' : 'Ghalti mili. Laal location par click karo aur Courtroom dekho.';
    const errLines = res.errors.map(e => e.line).filter(n => n > 0);
    editor.markErrors(errLines);

    if (res.ok) {
      Courtroom.dismissed(res.stages.reduce((a, s) => a + (s.ms || 0), 0).toFixed(1));
      const lv = res.optimizer.levels;
      const shrank = lv[lv.length - 1].count < lv[0].count;
      say(Roasts.pick(shrank && Math.random() < 0.5 ? Roasts.BUBBLES.optimized : Roasts.BUBBLES.success), 'champion');
      remember(editor.value);
    } else {
      Courtroom.show(res.errors);
      const e = res.errors[0], info = Roasts.ERRORS[e.key] || Roasts.ERRORS.unknown;
      say(Roasts.pick(info.roast), 'angry');
      $('court').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
    setBusy(false);

    if (debug) {
      state.debugging = true;
      say(Roasts.pick(Roasts.BUBBLES.debug), 'professor');
      const failIdx = res.stages.findIndex(s => s.status === 'fail');
      setTimeout(() => openStage(0, { debug: true }), 350);
      void failIdx;
    }
  }

  async function loadTrace(res, token) {
    const linked = res.stages.find(s => s.id === 'linker').status === 'pass';
    if (!linked) { VMD.clear('Compile nahi hua, isliye debugger ke liye executable nahi bani.'); return; }
    try {
      const r = await fetch('/api/trace', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ source: editor.value, lang: $('lang').value }) });
      const t = await r.json();
      if (token === state.runToken) VMD.load(t);
    } catch (e) { VMD.clear('Trace nahi mil saka (server chal raha hai?).'); }
  }

  $('runBtn').addEventListener('click', () => run(false));
  $('debugBtn').addEventListener('click', () => run(true));
  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); run(false); }
  });
  $('lang').value = store.get('citu.lang', 'ur');
  $('lang').addEventListener('change', () => { store.set('citu.lang', $('lang').value); if (state.result) run(false); });

  /* --------------------------------------------------------------------- start */
  $('welcome').textContent = Roasts.pick(Roasts.WELCOME);
  say(Roasts.pick(Roasts.BUBBLES.idle), 'friendly');
  renderRecent();
  loadExamples();
  window.CituApp = { run, state, editor, mascot, say };
})();
