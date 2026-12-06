/* The 10 compiler stages as locations in "Compiler Shehar".
   Every inspector below renders REAL data returned by the Python compiler. */
(function () {
  const h = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
  const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

  const STAGES = [
    { id: 'lexer', icon: '\u{1F3EA}', loc: 'Token Ki Dukaan', real: 'Lexer',
      funny: 'Yahan code ke lafz alag alag packet mein baandhe jaate hain.',
      does: 'Lexer tumhara source text character by character parhta hai aur usay tokens mein todta hai: keywords (agar, jabtak...), naam, numbers, operators aur punctuation. Har token ko apni line aur column yaad rehti hai.',
      input: 'Source code', output: 'Token list',
      summary: d => `${d.count} tokens` },
    { id: 'parser', icon: '\u{1F46E}', loc: 'Syntax Police Station', real: 'Parser',
      funny: 'Grammar ki khilaf-warzi par yahan challan kata jata hai.',
      does: 'Parser dekhta hai ke tokens Citu ki grammar ke mutabiq hain ya nahi (recursive descent). Agar sab theek ho to wo AST banata hai, yani program ka tree: If, While, Assign, BinaryOp...',
      input: 'Token list', output: 'AST (tree)',
      summary: d => `${d.nodes} nodes ka tree` },
    { id: 'semantic', icon: '\u{1F9E0}', loc: 'Logic Ka Ustaad', real: 'Semantic Analyzer',
      funny: 'Syntax theek ho tab bhi maths aur logic ki jaanch yahan hoti hai.',
      does: 'Yahan scopes aur symbol table banti hai: variable declare hua ya nahi, ek scope mein dobara declare to nahi, types theek hain ya nahi, aur kisi cheez ko seedha 0 se taqseem to nahi kiya.',
      input: 'AST', output: 'Typed AST + Symbol table',
      summary: d => `${d.symbols.length} symbols` },
    { id: 'codegen1', icon: '\u{1F3ED}', loc: 'TAC Factory', real: 'Code Gen 1',
      funny: 'AST ko seedhe-saade, ek ek step wale code mein dhalti hai.',
      does: 'Code Gen 1 har AST hissay ko Three-Address Code (TAC) ki fixed instructions mein badalta hai (ek se ek). Is mein koi optimization nahi hoti; temporaries t0, t1... aur labels L0, L1... banti hain.',
      input: 'Typed AST', output: 'TAC',
      summary: d => `${d.count} instructions` },
    { id: 'codegen2', icon: '\u{1F527}', loc: 'Optimization Workshop', real: 'Code Gen 2',
      funny: 'Thoda sa polish: constants jodo, extra copies hatao.',
      does: 'Halka phulka optimizer: constant folding (2*3 ban jaata hai 6), constants aur copies aage pahunchana, x+0 jaise saaf hisaab, x*2 ko x+x, aur faltu jumps aur labels hatana.',
      input: 'TAC', output: 'Behtar TAC',
      summary: d => `${d.before_count} → ${d.count}`, diff: true },
    { id: 'opt1', icon: '\u{1F6E0}️', loc: 'Jugaad Center', real: 'Optimizer 1 (local)',
      funny: 'Ek hi block ke andar andar jugaad se kaam chalata hai.',
      does: 'Local optimizer: ek basic block ke andar constant folding/propagation aur common-subexpression elimination. Matlab agar i*i do baar nikla hai to doosri baar pehle wala jawab dobara istemal hota hai.',
      input: 'TAC', output: 'Local-optimized TAC',
      summary: d => `${d.before_count} → ${d.count}`, diff: true },
    { id: 'opt2', icon: '\u{1F9F9}', loc: 'Global Safai Department', real: 'Optimizer 2 (global)',
      funny: 'Poore program ka naqsha dekh kar kachra saaf karta hai.',
      does: 'Global optimizer: control-flow graph par data-flow analysis. Constant propagation (agar har raste par value same ho), jump threading, na-mumkin code ki safai, aur liveness se woh assignments hatana jinhe koi parhta hi nahi.',
      input: 'TAC', output: 'Global-optimized TAC',
      summary: d => `${d.before_count} → ${d.count}`, diff: true },
    { id: 'exegen', icon: '⚙️', loc: 'Machine Code Factory', real: 'Exe Gen',
      funny: 'TAC ko machine ki zubaan mein tarjuma karti hai.',
      does: 'Exe Gen har TAC instruction ko stack-machine ke instructions mein badalta hai (PUSH, LOAD, STORE, ADD, JZ, CALL...) aur ek object file (.obj) likhta hai. printing ke liye __print ko "extern" chhor deta hai.',
      input: 'Final TAC', output: 'Object file (.obj)',
      summary: d => `${d.instructions} instructions` },
    { id: 'linker', icon: '\u{1F50C}', loc: 'Connection Wala', real: 'Linker',
      funny: 'Program aur runtime ko jodta hai, har naam ka sahi pata lagata hai.',
      does: 'Linker program object aur runtime object ko jodta hai, har instruction ko ek address deta hai, variables ko memory slots deta hai aur har label/naam ko number se badal deta hai. Executable (.cexe) yahin banta hai.',
      input: '.obj + runtime', output: 'Executable (.cexe)',
      summary: d => `${d.rows.length} instructions, ${d.ndata} slots` },
    { id: 'vm', icon: '\u{1F3DF}️', loc: 'Execution Ground', real: 'VM',
      funny: 'Asli match yahin hota hai: executable chalta hai.',
      does: 'Virtual machine executable ko load karke instruction ba instruction chalati hai: code array, data memory, operand stack aur call stack ke saath. Output yahan se aata hai.',
      input: 'Executable', output: 'Program output',
      summary: d => `${d.steps} steps` }
  ];

  /* ------------------------------------------------------------ helpers */
  function tacRow(t, cls, no, hint) {
    const [op, a, b, r] = t;
    const args = [a, b].filter(x => x !== '-').map(esc).join(', ');
    const row = h('div', 'tac-row ' + (cls || ''));
    if (hint) row.title = hint;
    row.innerHTML = `<span class="no">${no ?? ''}</span><span class="op op-${op}">${op}</span>` +
      `<span class="args">${args}</span>${r !== '-' ? `<span class="arrow">→</span><span class="res">${esc(r)}</span>` : ''}` +
      (hint ? `<span class="hint">${esc(hint)}</span>` : '');
    return row;
  }

  function tacList(rows) {
    const box = h('div', 'tac');
    rows.forEach((t, i) => box.appendChild(tacRow(t, '', i + 1)));
    return box;
  }

  function section(title, node) {
    const s = h('div', 'ins-section');
    s.appendChild(h('div', 'ins-title', title));
    s.appendChild(node);
    return s;
  }

  function table(head, rows, cls) {
    const t = h('table', 'dtable ' + (cls || ''));
    t.innerHTML = `<thead><tr>${head.map(x => `<th>${x}</th>`).join('')}</tr></thead><tbody>` +
      rows.map(r => `<tr>${r.map(x => `<td>${x}</td>`).join('')}</tr>`).join('') + '</tbody>';
    return t;
  }

  function treeNode(n, depth) {
    const label = `<span class="k">${esc(n.kind)}</span>` + (n.value ? ` <span class="v">${esc(n.value)}</span>` : '') +
      (n.type ? ` <span class="ty">${esc(n.type)}</span>` : '') + ` <span class="ln-tag">L${n.line}</span>`;
    if (!n.children.length) return h('div', 'leaf', label);
    const d = h('details', 'node');
    if (depth < 2) d.open = true;
    d.appendChild(h('summary', '', label));
    n.children.forEach(c => d.appendChild(treeNode(c, depth + 1)));
    return d;
  }

  /* ---------------------------------------------------------- inspectors */
  const INSPECT = {
    lexer(d) {
      const root = h('div');
      const types = {};
      d.tokens.forEach(t => types[t.t] = (types[t.t] || 0) + 1);
      const legend = h('div', 'legend');
      Object.keys(types).forEach(k => legend.appendChild(h('span', 'chip tk-' + k, `${k} ×${types[k]}`)));
      root.appendChild(legend);
      const box = h('div', 'tokens');
      d.tokens.slice(0, 700).forEach(t => {
        const c = h('span', 'tok tk-' + t.t, t.t === 'EOF' ? 'EOF' : esc(t.x));
        c.title = `${t.t} at line ${t.l}, column ${t.c}`;
        box.appendChild(c);
      });
      root.appendChild(section('Tokens (hover karo: line aur column)', box));
      root.appendChild(section('Table', table(['#', 'Line:Col', 'Type', 'Lexeme'],
        d.tokens.slice(0, 120).map((t, i) => [i + 1, `${t.l}:${t.c}`, t.t, `<code>${esc(t.x)}</code>`]), 'compact')));
      return root;
    },
    parser(d) {
      const tree = h('div', 'tree');
      tree.appendChild(treeNode(d.ast, 0));
      return section('AST tree (click karke kholo / band karo)', tree);
    },
    semantic(d) {
      const root = h('div');
      if (d.symbols.length) {
        const scopes = h('div', 'scopes');
        d.symbols.forEach(s => {
          const c = h('div', 'scope-row');
          c.style.paddingLeft = (s.scope * 22) + 'px';
          c.innerHTML = `<span class="scope-tag">scope ${s.scope}</span> <b>${esc(s.name)}</b> <span class="ty">${esc(s.type)}</span> <span class="ln-tag">line ${s.line}</span>`;
          scopes.appendChild(c);
        });
        root.appendChild(section('Symbol table (scope ke hisaab se)', scopes));
        root.appendChild(section('Table', table(['Scope', 'Name', 'Type', 'Line'],
          d.symbols.map(s => [s.scope, `<b>${esc(s.name)}</b>`, s.type, s.line]))));
      } else root.appendChild(h('p', 'muted', 'Is program mein koi variable declare nahi hua.'));
      if (d.ast) { const t = h('div', 'tree'); t.appendChild(treeNode(d.ast, 1)); root.appendChild(section('Typed AST (har node par type)', t)); }
      return root;
    },
    codegen1(d) { return section(`TAC (${d.count} instructions)`, tacList(d.tac)); },
    exegen(d) {
      const root = h('div');
      root.appendChild(section('Variable slots (.obj ka DATA)', h('div', 'legend',
        d.data.length ? d.data.map(x => `<span class="chip">${esc(x)}</span>`).join('') : '<span class="muted">koi nahi (sab optimize ho gaya)</span>')));
      const pre = h('pre', 'listing');
      pre.innerHTML = esc(d.obj).replace(/^(\S+:)$/gm, '<span class="lbl">$1</span>')
        .replace(/^(CITUOBJ.*|MODULE.*|EXPORT.*|EXTERN.*|DATA.*|TEXT)$/gm, '<span class="dir">$1</span>');
      root.appendChild(section('program.obj', pre));
      const rt = h('pre', 'listing small');
      rt.textContent = d.runtime;
      root.appendChild(section('runtime.obj (har program ke saath judta hai)', rt));
      return root;
    },
    linker(d) {
      const root = h('div');
      const syms = h('div', 'legend', Object.entries(d.symbols).map(([k, v]) => `<span class="chip">${esc(k)} @ ${v}</span>`).join('') +
        `<span class="chip">entry = ${d.entry}</span><span class="chip">data slots = ${d.ndata}</span>`);
      root.appendChild(section('Global symbols', syms));
      root.appendChild(section('Linked executable (.cexe)', table(['Addr', 'Op', 'Operand', 'Naam', 'Module'],
        d.rows.map(r => [String(r.addr).padStart(4, '0'), `<span class="op op-${r.op}">${r.op}</span>`, r.x ?? '', r.note ? esc(r.note) : '',
          `<span class="mod mod-${r.module}">${r.module}</span>`]), 'compact')));
      return root;
    },
    vm(d, res) {
      const root = h('div');
      const out = h('div', 'console mini');
      out.textContent = d.output.length ? d.output.join('\n') : '(koi output nahi)';
      root.appendChild(section('Program output', out));
      const info = h('div', 'legend');
      info.innerHTML = `<span class="chip">${d.steps} VM steps</span><span class="chip">entry = ${d.entry}</span><span class="chip">${d.ndata} data slots</span>`;
      root.appendChild(section('Run ki maloomat', info));
      if (res.verify) {
        const ok = res.verify.tac_matches_vm && res.verify.stepper_matches_vm;
        root.appendChild(section('Cross-check', h('div', ok ? 'verify ok' : 'verify bad',
          ok ? '✔ TAC interpreter aur VM ka output bilkul same hai.' : '✖ Output mein farq aaya (ye bug hai!)')));
      }
      return root;
    }
  };

  function diffView(d) {
    const wrap = h('div', 'diff');
    const cut = d.before_count - d.count, pct = d.before_count ? Math.round(1000 * cut / d.before_count) / 10 : 0;
    const bar = h('div', 'diff-bar', `<span class="big">${d.before_count} → ${d.count}</span><span class="pill ${cut > 0 ? 'good' : ''}">${cut > 0 ? '-' + cut + ' instructions (' + pct + '%)' : 'koi farq nahi'}</span>`);
    wrap.appendChild(bar);
    const cols = h('div', 'diff-cols');
    const left = h('div', 'diff-col'), right = h('div', 'diff-col');
    left.appendChild(h('div', 'col-title', `Pehle (${d.before_count})`));
    right.appendChild(h('div', 'col-title', `Baad (${d.count})`));
    let a = 0, b = 0;
    d.before_rows.forEach(r => left.appendChild(tacRow(r.t, r.s, ++a, r.s === 'keep' ? null : r.hint)));
    d.after_rows.forEach(r => right.appendChild(tacRow(r.t, r.s, ++b, r.s === 'keep' ? null : r.hint)));
    cols.appendChild(left); cols.appendChild(right);
    wrap.appendChild(cols);
    wrap.appendChild(h('div', 'muted small', 'Laal kata hua = hata diya gaya, narangi = badla, hara = naya. Kisi row par mouse le jao to andaaza milta hai ke kaunsi optimization thi (ye andaaza hai, asli change diff mein hai).'));
    return wrap;
  }

  /* ---------------------------------------------------------- map + drawer */
  const Stages = {
    STAGES,
    diffView, tacRow, tacList,
    result: null,
    current: -1,
    onDebugNext: null,

    renderMap(gridEl, timelineEl, onOpen) {
      this.gridEl = gridEl; this.timelineEl = timelineEl;
      gridEl.innerHTML = ''; timelineEl.innerHTML = '';
      STAGES.forEach((s, i) => {
        const card = h('button', 'stage idle');
        card.dataset.id = s.id;
        card.innerHTML = `<span class="num">${i + 1}</span><span class="status-light"></span>` +
          `<span class="icon">${s.icon}</span><span class="loc">${s.loc}</span><span class="real">${s.real}</span>` +
          `<span class="sum">&nbsp;</span>`;
        card.addEventListener('click', () => onOpen(i));
        gridEl.appendChild(card);
        const node = h('div', 'tnode idle', `<span>${i + 1}</span>`);
        node.dataset.id = s.id;
        timelineEl.appendChild(node);
        if (i < STAGES.length - 1) timelineEl.appendChild(h('div', 'tline'));
      });
    },

    setStatus(id, status, summary) {
      const card = this.gridEl.querySelector(`.stage[data-id="${id}"]`);
      const node = this.timelineEl.querySelector(`.tnode[data-id="${id}"]`);
      [card, node].forEach(e => { e.classList.remove('idle', 'running', 'pass', 'fail', 'skip'); e.classList.add(status); });
      if (summary != null) card.querySelector('.sum').textContent = summary;
    },

    reset() { STAGES.forEach(s => this.setStatus(s.id, 'idle', ' ')); },

    summaryFor(i, st) {
      if (st.status === 'pass') return STAGES[i].summary(st.data);
      if (st.status === 'fail') return 'Yahan atak gaya';
      return 'Skipped';
    },

    openDrawer(i, res, opts) {
      opts = opts || {};
      this.result = res; this.current = i;
      const S = STAGES[i], st = res ? res.stages[i] : null;
      const dr = document.getElementById('drawer'), scrim = document.getElementById('scrim');
      const statusTxt = !st ? 'Abhi chala nahi' : st.status === 'pass' ? 'PASS' : st.status === 'fail' ? 'FAIL' : 'SKIPPED';
      const statusCls = !st ? 'idle' : st.status;
      dr.innerHTML = '';
      const head = h('div', 'drawer-head');
      head.innerHTML = `<div class="d-icon">${S.icon}</div><div class="d-titles"><div class="d-num">LOCATION ${i + 1} / 10</div>` +
        `<h2>${S.loc}</h2><div class="d-real">${S.real}</div></div>` +
        `<span class="badge ${statusCls}">${statusTxt}${st && st.ms ? ' · ' + st.ms + ' ms' : ''}</span>` +
        `<button class="x" aria-label="Band karo">✕</button>`;
      head.querySelector('.x').addEventListener('click', () => this.closeDrawer());
      dr.appendChild(head);

      const body = h('div', 'drawer-body');
      const prof = h('div', 'prof');
      prof.innerHTML = `<div class="prof-sprite">${Mascot.html('professor', [1, 0, 23, 15])}</div><div class="prof-bubble">${esc(S.funny)}</div>`;
      body.appendChild(prof);
      body.appendChild(section('Kya karta hai', h('p', 'does', esc(S.does))));

      const flow = h('div', 'flow');
      flow.innerHTML = `<div class="flow-box">${esc(S.input)}</div><div class="flow-arrow">▶</div><div class="flow-box out ${statusCls}">${esc(S.output)}` +
        (st && st.status === 'pass' ? `<small>${esc(S.summary(st.data))}</small>` : '') + `</div>`;
      body.appendChild(section('Input → Output', flow));

      if (st && st.status === 'pass') {
        const inspector = S.diff ? diffView(st.data) : INSPECT[S.id](st.data, res);
        body.appendChild(inspector);
        if (S.diff) body.appendChild(section(`${S.real}: poora TAC (baad)`, tacList(st.data.tac)));
        if (S.diff || S.id === 'vm') {
          const jb = h('button', 'btn small jumpbtn', S.diff ? '\u2694 Fight Club mein dekho' : '\u{1F41B} Debugger mein chalao');
          jb.addEventListener('click', () => {
            this.closeDrawer();
            const target = document.getElementById(S.diff ? 'fight' : 'vmd');
            target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            if (S.diff && window.FightClub) FightClub.select(['codegen2', 'opt1', 'opt2'].indexOf(S.id));
          });
          body.insertBefore(jb, body.children[3] || null);
        }
      } else if (st && st.status === 'fail') {
        const err = (res.errors || []).filter(e => e.stage === S.id);
        const box = h('div', 'fail-box');
        box.innerHTML = '<b>Is location par compile ruk gaya.</b> Asli ghalti:' +
          err.map(e => `<pre>${esc(e.text)}${e.line ? `\n(line ${e.line}, column ${e.col})` : ''}</pre>`).join('');
        body.appendChild(box);
        if (st.data && st.data.symbols) body.appendChild(INSPECT.semantic({ symbols: st.data.symbols }));
      } else {
        body.appendChild(h('div', 'muted', st ? 'Pehle wali location par ghalti ki wajah se yahan tak pahunchna nahi hua.' : 'Pehle RUN CODE dabao.'));
      }
      dr.appendChild(body);

      const foot = h('div', 'drawer-foot');
      const prev = h('button', 'btn small ghost', '◀ Pichla'), next = h('button', 'btn small', opts.debug ? 'Agla stage ▶' : 'Agla ▶');
      prev.disabled = i === 0; next.disabled = i === STAGES.length - 1;
      prev.addEventListener('click', () => this.openDrawer(i - 1, res, opts));
      next.addEventListener('click', () => this.openDrawer(i + 1, res, opts));
      foot.appendChild(prev);
      foot.appendChild(h('div', 'muted small', opts.debug ? 'DEBUG mode: ek ek location ghoom rahe hain' : ''));
      foot.appendChild(next);
      dr.appendChild(foot);

      dr.classList.add('open'); scrim.classList.add('open'); dr.setAttribute('aria-hidden', 'false');
      body.scrollTop = 0;
      if (this.onOpen) this.onOpen(i, st);
    },

    closeDrawer() {
      document.getElementById('drawer').classList.remove('open');
      document.getElementById('scrim').classList.remove('open');
      document.getElementById('drawer').setAttribute('aria-hidden', 'true');
      if (this.onClose) this.onClose();
    }
  };
  window.Stages = Stages;
})();
