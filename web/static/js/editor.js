/* A tiny code editor: textarea on top, highlighted copy underneath, line numbers beside.
   (Highlighting is only cosmetic; the real tokens come from the compiler's lexer.) */
(function () {
  const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const RX = /(\/\/.*$)|\b(agar|magar|jabtak|shuro|khatam)\b|\b(likho|medalo)\b|\b(int32)\b|\b(\d+)\b|([+\-*\/%<>=!&|]+)/g;

  function highlight(line) {
    let out = '', last = 0, m;
    RX.lastIndex = 0;
    while ((m = RX.exec(line))) {
      out += esc(line.slice(last, m.index));
      const cls = m[1] ? 'c' : m[2] ? 'k' : m[3] ? 'f' : m[4] ? 't' : m[5] ? 'n' : 'o';
      out += `<span class="s-${cls}">${esc(m[0])}</span>`;
      last = m.index + m[0].length;
    }
    return out + esc(line.slice(last));
  }

  class CituEditor {
    constructor({ textarea, hl, gutter, scroll, onChange, onCursor }) {
      this.ta = textarea; this.hl = hl; this.gutter = gutter; this.scroll = scroll;
      this.errLines = new Set(); this.activeLine = 0;
      this.onChange = onChange || (() => {}); this.onCursor = onCursor || (() => {});
      textarea.addEventListener('input', () => { this.errLines.clear(); this.render(); this.onChange(); });
      textarea.addEventListener('scroll', () => this.sync());
      ['keyup', 'click', 'focus'].forEach(ev => textarea.addEventListener(ev, () => this.cursor()));
      textarea.addEventListener('keydown', (e) => {
        if (e.key === 'Tab') {
          e.preventDefault();
          const { selectionStart: s, selectionEnd: t } = textarea;
          textarea.setRangeText('    ', s, t, 'end');
          textarea.dispatchEvent(new Event('input'));
        }
      });
      this.render();
    }
    get value() { return this.ta.value; }
    set value(v) { this.ta.value = v; this.errLines.clear(); this.render(); this.cursor(); }
    render() {
      const lines = this.ta.value.split('\n');
      this.hl.innerHTML = lines.map((l, i) =>
        `<div class="ln${this.errLines.has(i + 1) ? ' err' : ''}${this.activeLine === i + 1 ? ' pulse' : ''}">${highlight(l) || ' '}</div>`).join('');
      this.gutter.innerHTML = lines.map((_, i) =>
        `<div class="${this.errLines.has(i + 1) ? 'err' : ''}">${i + 1}</div>`).join('');
      this.sync();
    }
    sync() {
      this.hl.scrollTop = this.ta.scrollTop; this.hl.scrollLeft = this.ta.scrollLeft;
      this.gutter.scrollTop = this.ta.scrollTop;
    }
    cursor() {
      const pos = this.ta.selectionStart, before = this.ta.value.slice(0, pos).split('\n');
      this.onCursor(before.length, before[before.length - 1].length + 1);
    }
    markErrors(lines) { this.errLines = new Set(lines.filter(n => n > 0)); this.render(); }
    goto(line, col) {
      const lines = this.ta.value.split('\n');
      line = Math.min(Math.max(line, 1), lines.length);
      let pos = 0;
      for (let i = 0; i < line - 1; i++) pos += lines[i].length + 1;
      pos += Math.min(Math.max((col || 1) - 1, 0), lines[line - 1].length);
      this.ta.focus(); this.ta.setSelectionRange(pos, pos);
      this.ta.scrollTop = Math.max(0, (line - 4) * 22);
      this.activeLine = line; this.render();
      setTimeout(() => { this.activeLine = 0; this.render(); }, 1400);
      this.cursor();
    }
  }
  window.CituEditor = CituEditor;
})();
