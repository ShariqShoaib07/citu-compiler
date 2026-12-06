/* VM Debugger. The whole execution trace comes from the Python side (/api/trace), so stepping
   forward AND backward is exact. Nothing here executes Citu itself. */
(function () {
  const h = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
  const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const q = (id) => document.getElementById(id);

  const DELAYS = [1100, 750, 500, 330, 220, 140, 80, 40, 16];           // slider 1..9, 10 = turbo
  const OPS = {
    PUSH: (x) => `${x} ko stack ke upar rakho`,
    LOAD: (x, n) => `variable ${n} ki value stack ke upar rakho`,
    STORE: (x, n) => `stack ke upar ki value ${n} mein likho (aur stack se hatao)`,
    ADD: () => 'upar ki do values nikalo, jodo, jawab wapas push karo',
    SUB: () => 'upar ki do values nikalo, ghatao, jawab wapas push karo',
    MUL: () => 'upar ki do values nikalo, guna karo, jawab wapas push karo',
    DIV: () => 'upar ki do values nikalo, taqseem karo (0 se nahi!), jawab push karo',
    MOD: () => 'upar ki do values nikalo, baqi (remainder) nikalo, jawab push karo',
    LT: () => 'a < b ? 1 : 0 push karo', LE: () => 'a <= b ? 1 : 0 push karo', GT: () => 'a > b ? 1 : 0 push karo',
    GE: () => 'a >= b ? 1 : 0 push karo', EQ: () => 'a == b ? 1 : 0 push karo', NE: () => 'a != b ? 1 : 0 push karo',
    AND: () => 'a && b push karo (1 ya 0)', OR: () => 'a || b push karo (1 ya 0)',
    NEG: () => 'upar ki value ka minus', NOT: () => 'upar ki value ulti (0 ↔ 1)',
    JMP: (x) => `seedha address ${x} par jao`,
    JZ: (x) => `upar ki value nikalo; agar 0 hai to address ${x} par jao, warna agla instruction`,
    CALL: (x) => `wapsi ka address yaad rakho aur ${x} par jao`,
    RET: () => 'yaad kiye hue address par wapas jao',
    OUT: () => 'upar ki value nikalo aur console par likho (likho)',
    HALT: () => 'machine band'
  };

  const VMD = {
    trace: null, k: 0, playing: false, timer: null, bps: new Set(),

    init(root) {
      this.root = root;
      root.innerHTML =
        `<div class="card-head"><div class="title"><span class="dot lime"></span> VM Debugger</div>` +
        `<div class="vm-status" id="vmStatus">READY</div></div>` +
        `<div class="vmd-empty" id="vmdEmpty"></div>` +
        `<div class="vmd-main" id="vmdMain" hidden>` +
        `  <div class="vmd-col"><div class="ins-title">Code (click karo = breakpoint)</div><div class="vmd-code" id="vmCode"></div></div>` +
        `  <div class="vmd-col mid"><div class="regs" id="vmRegs"></div><div class="now" id="vmNow"></div>` +
        `    <div class="two"><div><div class="ins-title">Operand stack</div><div class="vstack" id="vmStack"></div></div>` +
        `    <div><div class="ins-title">Call stack</div><div class="vstack calls" id="vmCalls"></div></div></div></div>` +
        `  <div class="vmd-col"><div class="ins-title">Data memory</div><div class="mem" id="vmMem"></div>` +
        `    <div class="ins-title" style="margin-top:14px">Output</div><div class="console mini" id="vmOut"></div></div>` +
        `</div>` +
        `<div class="vmd-controls" id="vmCtl" hidden>` +
        `  <div class="ctl-btns"><button class="btn small ghost" id="vReset" title="Shuru par wapas">⏮ Reset</button>` +
        `  <button class="btn small ghost" id="vBack" title="Ek step peeche (←)">◀ Back</button>` +
        `  <button class="btn small" id="vStep" title="Ek step (→)">Step ▶</button>` +
        `  <button class="btn small debug" id="vPlay" title="Space">▶▶ Run</button>` +
        `  <button class="btn small ghost" id="vEnd" title="Akhir tak">⏭ End</button></div>` +
        `  <label class="speed">Speed <input type="range" id="vSpeed" min="1" max="10" value="5"><span id="vSpeedLbl">×</span></label>` +
        `  <input type="range" id="vScrub" min="0" max="0" value="0" aria-label="Step slider">` +
        `  <div class="muted small" id="vNote"></div></div>`;
      q('vReset').onclick = () => { this.pause(); this.goto(0); };
      q('vBack').onclick = () => { this.pause(); this.goto(this.k - 1); };
      q('vStep').onclick = () => { this.pause(); this.goto(this.k + 1); this.report(); };
      q('vEnd').onclick = () => { this.pause(); this.goto(this.n()); this.report(); };
      q('vPlay').onclick = () => (this.playing ? this.pause() : this.play());
      q('vScrub').oninput = (e) => { this.pause(); this.goto(+e.target.value); };
      q('vSpeed').oninput = () => { this.updSpeed(); };
      this.updSpeed();
      root.addEventListener('keydown', (e) => {
        if (!this.trace || e.target.tagName === 'INPUT') return;
        if (e.key === 'ArrowRight') { e.preventDefault(); q('vStep').click(); }
        else if (e.key === 'ArrowLeft') { e.preventDefault(); q('vBack').click(); }
        else if (e.key === ' ') { e.preventDefault(); q('vPlay').click(); }
      });
      this.clear('Pehle RUN CODE dabao. Phir yahan program ko ek ek instruction karke chalao: stack aur memory ko badalte dekho.');
    },

    clear(msg) {
      this.pause(); this.trace = null;
      q('vmdEmpty').hidden = false; q('vmdEmpty').innerHTML = `<div class="court-empty"><div class="court-sprite">${Mascot.html('professor', [1, 0, 23, 15])}</div><div class="muted">${esc(msg)}</div></div>`;
      q('vmdMain').hidden = true; q('vmCtl').hidden = true; this.status('READY', '');
    },

    n() { return this.trace ? this.trace.steps.length : 0; },

    load(trace) {
      this.pause(); this.k = 0; this.bps = new Set();
      if (!trace || !trace.ok) { this.clear('Is program ka executable nahi bana, to debugger ke liye kuch nahi hai.'); return; }
      this.trace = trace;
      q('vmdEmpty').hidden = true; q('vmdMain').hidden = false; q('vmCtl').hidden = false;
      q('vScrub').max = this.n();
      // static code listing
      const code = q('vmCode'); code.innerHTML = '';
      trace.rows.forEach(r => {
        const row = h('div', 'crow ' + r.module);
        row.dataset.pc = r.addr;
        row.innerHTML = `<span class="bp"></span><span class="ad">${String(r.addr).padStart(4, '0')}</span><span class="op op-${r.op}">${r.op}</span>` +
          `<span class="ox">${r.x == null ? '' : r.x}</span><span class="nt">${r.note ? esc(r.note) : ''}</span>`;
        row.addEventListener('click', () => { this.bps.has(r.addr) ? this.bps.delete(r.addr) : this.bps.add(r.addr); row.classList.toggle('has-bp'); });
        code.appendChild(row);
      });
      this.names = trace.data_names.map(x => x.replace(/^[^.]*\./, ''));
      q('vNote').textContent = trace.truncated ? `Trace sirf pehle ${this.n()} steps ka hai (program lamba chal raha tha).` : `Kul ${this.n()} steps.`;
      this.goto(0, true);
    },

    state(k) {
      if (k === 0) return { stack: [], data: new Array(this.names.length).fill(0), calls: [], out: 0, last: null };
      const s = this.trace.steps[k - 1];
      return { stack: s.stack, data: s.data, calls: s.calls, out: s.out, last: s };
    },

    status(text, cls) { const s = q('vmStatus'); s.textContent = text; s.className = 'vm-status ' + (cls || ''); },

    goto(k, silent) {
      if (!this.trace) return;
      const n = this.n(); k = Math.max(0, Math.min(n, k));
      const prev = this.state(this.k), cur = this.state(k), forward = k >= this.k;
      this.k = k;
      const next = k < n ? this.trace.steps[k] : null;
      q('vScrub').value = k;
      // registers
      q('vmRegs').innerHTML =
        `<div class="reg"><span>PC</span><b>${next ? String(next.pc).padStart(4, '0') : '—'}</b></div>` +
        `<div class="reg"><span>STEP</span><b>${k} / ${n}</b></div>` +
        `<div class="reg"><span>STACK</span><b>${cur.stack.length}</b></div>` +
        `<div class="reg"><span>OUT</span><b>${cur.out}</b></div>`;
      // what happens next / what just happened
      const ex = (s) => { const nm = (s.op === 'LOAD' || s.op === 'STORE') ? this.names[s.x] : s.x; return `${s.op}${s.x == null ? '' : ' ' + esc(nm)}`; };
      const how = (s) => OPS[s.op] ? OPS[s.op](s.x, (s.op === 'LOAD' || s.op === 'STORE') ? this.names[s.x] : s.x) : '';
      const nowBox = q('vmNow');
      if (next) nowBox.innerHTML = `<div class="ins-title">Agla instruction</div><div class="big-ins">${ex(next)}</div><div class="how">${esc(how(next))}</div>`;
      else nowBox.innerHTML = `<div class="ins-title">Khatam</div><div class="big-ins">${this.trace.error ? '✖ ERROR' : this.trace.truncated ? 'LIMIT' : 'HALT'}</div><div class="how">${esc(this.trace.error || (this.trace.truncated ? 'Trace ki hadd poori ho gayi.' : 'Program theek se khatam hua.'))}</div>`;
      // code listing highlights
      const code = q('vmCode');
      code.querySelectorAll('.next,.last').forEach(r => r.classList.remove('next', 'last'));
      if (cur.last) { const r = code.querySelector(`[data-pc="${cur.last.pc}"]`); if (r) r.classList.add('last'); }
      if (next) {
        const r = code.querySelector(`[data-pc="${next.pc}"]`);
        if (r) { r.classList.add('next'); const top = r.offsetTop - code.clientHeight / 2 + 12; code.scrollTop = Math.max(0, top); }
      }
      // operand stack (top first) with push / pop animation
      const st = q('vmStack'); st.innerHTML = '';
      const grew = cur.stack.length > prev.stack.length && forward, shrank = cur.stack.length < prev.stack.length && forward;
      if (!cur.stack.length) st.appendChild(h('div', 'vempty', 'khali'));
      for (let i = cur.stack.length - 1; i >= 0; i--) st.appendChild(h('div', 'vcell' + (grew && i === cur.stack.length - 1 ? ' push' : ''), cur.stack[i]));
      if (shrank) { const ghost = h('div', 'vcell pop', prev.stack[prev.stack.length - 1]); st.prepend(ghost); }
      const cs = q('vmCalls'); cs.innerHTML = '';
      if (!cur.calls.length) cs.appendChild(h('div', 'vempty', 'khali'));
      cur.calls.slice().reverse().forEach(a => cs.appendChild(h('div', 'vcell ret', '↩ ' + String(a).padStart(4, '0'))));
      // data memory
      const mem = q('vmMem'); mem.innerHTML = '';
      if (!this.names.length) mem.appendChild(h('div', 'vempty', 'koi variable nahi (optimizers ne sab saaf kar diya!)'));
      this.names.forEach((nm, i) => {
        const l = cur.last, wrote = l && l.op === 'STORE' && l.x === i && forward, read = l && l.op === 'LOAD' && l.x === i && forward;
        mem.appendChild(h('div', 'mcell' + (wrote ? ' write' : read ? ' read' : ''), `<span class="mn">${esc(nm)}</span><b>${cur.data[i]}</b><small>slot ${i}</small>`));
      });
      // output
      const out = q('vmOut');
      out.textContent = cur.out ? this.trace.output.slice(0, cur.out).join('\n') : '(abhi koi output nahi)';
      out.scrollTop = out.scrollHeight;
      // status
      if (this.playing) this.status('RUNNING', 'run');
      else if (k === n) this.status(this.trace.error ? 'ERROR' : this.trace.truncated ? 'LIMIT' : 'HALTED', this.trace.error ? 'bad' : 'ok');
      else this.status(k === 0 ? 'READY' : 'PAUSED', '');
      q('vPlay').innerHTML = this.playing ? '⏸ Pause' : '▶▶ Run';
      if (!silent) CituBus.emit('vm:step', { k, n });
    },

    report() { if (this.k === this.n()) CituBus.emit('vm:end', { steps: this.n(), error: this.trace.error, key: this.trace.error_key, truncated: this.trace.truncated }); },

    updSpeed() {
      const v = +q('vSpeed').value;
      q('vSpeedLbl').textContent = v === 10 ? 'TURBO' : Math.round(1000 / DELAYS[v - 1] * 10) / 10 + '/s';
      if (this.playing) { this.pause(); this.play(); }
    },

    play() {
      if (!this.trace) return;
      if (this.k >= this.n()) this.goto(0);
      this.playing = true; this.goto(this.k, true);
      const v = +q('vSpeed').value, turbo = v === 10;
      this.timer = setInterval(() => {
        const burst = turbo ? 25 : 1;
        for (let i = 0; i < burst; i++) {
          if (this.k >= this.n()) break;
          this.goto(this.k + 1, true);
          const next = this.trace.steps[this.k];
          if (next && this.bps.has(next.pc)) { this.pause(); return; }
        }
        if (this.k >= this.n()) { this.pause(); this.report(); }
      }, turbo ? 30 : DELAYS[v - 1]);
    },

    pause() {
      if (this.timer) clearInterval(this.timer);
      this.timer = null;
      if (this.playing) { this.playing = false; if (this.trace) this.goto(this.k, true); }
      this.playing = false;
    }
  };
  window.VMD = VMD;
})();
