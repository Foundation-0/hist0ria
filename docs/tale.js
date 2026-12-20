/* tale.js
   Draws the plates and runs the page. Every figure comes from exact.js, which is checked
   against the studies' certificates by docs/check.js. The one exception is the temple
   geometry plate, which is drawn with ordinary machine numbers and says so. */
(function () {
  'use strict';
  const E = window.Exact;
  const $ = (id) => document.getElementById(id);
  const SVG = 'http://www.w3.org/2000/svg';
  const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function h(tag, attrs, children) {
    const node = document.createElement(tag);
    for (const k in attrs || {}) {
      if (k === 'text') node.textContent = attrs[k];
      else if (k === 'html') node.innerHTML = attrs[k];
      else node.setAttribute(k, attrs[k]);
    }
    (children || []).forEach((c) => node.appendChild(typeof c === 'string' ? document.createTextNode(c) : c));
    return node;
  }
  function s(tag, attrs, text) {
    const node = document.createElementNS(SVG, tag);
    for (const k in attrs || {}) node.setAttribute(k, attrs[k]);
    if (text !== undefined) node.textContent = text;
    return node;
  }
  const clear = (node) => { while (node.firstChild) node.removeChild(node.firstChild); };
  const group = E.group;
  const base60 = (digits) => digits[0] + ';' + digits.slice(1).join(',');
  const plural = (n, word) => n + ' ' + word + (n === 1 ? '' : 's');

  /* Wraps the characters of `shown` that differ from `other` in <mark>. Both are plain strings. */
  function diffMarkup(shown, other, cls) {
    const a = shown.padStart(other.length, ' '), b = other.padStart(shown.length, ' ');
    let out = '', open = false;
    for (let i = 0; i < a.length; i++) {
      const differs = a[i] !== b[i] && /\d/.test(a[i]);
      if (differs && !open) { out += '<mark class="' + cls + '">'; open = true; }
      if (!differs && open) { out += '</mark>'; open = false; }
      out += a[i] === ' ' ? '' : a[i];
    }
    return out + (open ? '</mark>' : '');
  }

  /* A row of radio buttons inside a fieldset. Calls onChange with the chosen value. */
  function segmented(fieldsetId, name, options, initial, onChange) {
    const set = $(fieldsetId);
    options.forEach(([value, label], i) => {
      const id = name + '-' + i;
      const input = h('input', { type: 'radio', name, id, value: String(value) });
      if (String(value) === String(initial)) input.checked = true;
      input.addEventListener('change', () => onChange(value));
      set.appendChild(input);
      set.appendChild(h('label', { for: id, html: label }));
    });
  }

  function plate(name, build) {
    try { build(); } catch (err) {
      console.error('Plate failed: ' + name, err);
    }
  }

  // ------------------------------------------------------------------ hero
  plate('ticker', () => {
    const items = [
      { a: '176,77[6]', b: '176,77[7]', cap: 'Jing Fang, 1st century BCE. The 53rd step in his chain of sixty pitches.', to: '#pitches' },
      { a: '310,95[2]', b: '310,95[4]', cap: 'Hipparchus’s second number, as Plutarch reports it.', to: '#count' },
      { a: '[36]/625', b: '[35]/625', cap: 'Liu Hui, 263. He adds 36 where a third of his own difference is 35.', to: '#circle' },
      { a: '1,31[5]', b: '1,31[6]', cap: 'Āryabhaṭa, 499. The sixth of his 24 sines.', to: '#sines' },
      { a: '1,[0]62,261,467', b: '1,[1]62,261,467', cap: 'Shen Kuo, 1088. The positions in one row of a Go board.', to: '#counting' },
      { a: '28;15,42,0,[48]', b: '28;15,42,0,[44]', cap: 'A paper of 2016 on Babylonian tablets. The fifth place of a day count.', to: '#clay' },
    ];
    const mark = (t) => t.replace(/\[/g, '<mark>').replace(/\]/g, '</mark>');
    const a = $('tk-a'), b = $('tk-b'), cap = $('tk-cap'), dots = $('tk-dots'), box = $('ticker');
    let current = 0, timer = null, touched = false;
    const buttons = items.map((item, i) => {
      const btn = h('button', { type: 'button', 'aria-label': item.cap });
      btn.addEventListener('click', () => { touched = true; stop(); show(i); });
      dots.appendChild(btn);
      return btn;
    });
    function show(i) {
      current = i;
      const item = items[i];
      a.innerHTML = mark(item.a);
      b.innerHTML = mark(item.b);
      a.classList.toggle('long', item.a.length > 12);
      b.classList.toggle('long', item.b.length > 12);
      clear(cap);
      cap.appendChild(document.createTextNode(item.cap + ' '));
      cap.appendChild(h('a', { href: item.to, text: 'Go to the chapter' }));
      buttons.forEach((btn, k) => btn.setAttribute('aria-pressed', String(k === i)));
    }
    function stop() { if (timer) { clearInterval(timer); timer = null; } }
    function start() {
      if (reducedMotion || touched || timer) return;
      timer = setInterval(() => show((current + 1) % items.length), 4800);
    }
    show(0);
    box.addEventListener('mouseenter', stop);
    box.addEventListener('mouseleave', start);
    box.addEventListener('focusin', stop);
    document.addEventListener('visibilitychange', () => (document.hidden ? stop() : start()));
    start();
  });

  // ------------------------------------------------------------------ I. Babylon
  plate('jupiter', () => {
    const j = E.jupiter();
    const svg = $('jup-svg');
    const X = (day) => 70 + (day / 60) * 400, Y = (v) => 250 - (v / 0.22) * 210;
    const v1 = 0.2, v2 = 19 / 120;
    const tc = j.exactTime.reduce((acc, d, i) => acc + d / Math.pow(60, i), 0);
    const vc = v1 - ((v1 - v2) * tc) / 60;
    svg.appendChild(s('polygon', { class: 'area-a', points: `${X(0)},${Y(0)} ${X(0)},${Y(v1)} ${X(tc)},${Y(vc)} ${X(tc)},${Y(0)}` }));
    svg.appendChild(s('polygon', { class: 'area-b', points: `${X(tc)},${Y(0)} ${X(tc)},${Y(vc)} ${X(60)},${Y(v2)} ${X(60)},${Y(0)}` }));
    svg.appendChild(s('polyline', { class: 'ink', points: `${X(0)},${Y(0)} ${X(0)},${Y(v1)} ${X(60)},${Y(v2)} ${X(60)},${Y(0)} ${X(0)},${Y(0)}` }));
    svg.appendChild(s('line', { class: 'cross', x1: X(tc), y1: Y(0) + 8, x2: X(tc), y2: Y(vc) - 14 }));
    svg.appendChild(s('text', { class: 'lab', x: X(0) - 8, y: Y(v1) + 4, 'text-anchor': 'end' }, '0;12'));
    svg.appendChild(s('text', { class: 'lab', x: X(60) + 8, y: Y(v2) + 4 }, '0;9,30'));
    svg.appendChild(s('text', { class: 'lab dim', x: X(0), y: Y(0) + 24, 'text-anchor': 'middle' }, 'day 0'));
    svg.appendChild(s('text', { class: 'lab dim', x: X(60), y: Y(0) + 24, 'text-anchor': 'middle' }, 'day 60'));
    svg.appendChild(s('text', { class: 'lab gold', x: X(tc), y: Y(0) + 24, 'text-anchor': 'middle' }, 'day 28;15…'));
    svg.appendChild(s('text', { class: 'lab dim', x: X(tc / 2), y: Y(0.085), 'text-anchor': 'middle' }, 'half'));
    svg.appendChild(s('text', { class: 'lab dim', x: X((60 + tc) / 2), y: Y(0.085), 'text-anchor': 'middle' }, 'half'));
    svg.appendChild(s('text', { class: 'lab dim', x: 16, y: 26 }, 'degrees a day'));

    $('jup-total').textContent = base60(E.sexagesimal(j.total, 1));
    $('jup-exact').textContent = base60(j.exactTime) + '…';
    const slider = $('jup-cut');
    function update() {
      const p = Number(slider.value);
      const cut = j.fromCut(p);
      let time = cut.time.slice();
      while (time.length > 5 && time[time.length - 1] === 0) time.pop();
      $('jup-cut-out').textContent = p;
      $('jup-vel').textContent = base60(cut.velocity);
      $('jup-time').innerHTML = diffSexagesimal(time, j.exactTime);
      const printed = cut.time.slice(0, 5).join() === '28,15,42,0,48' && cut.time[5] === 0;
      const v = $('jup-verdict');
      v.textContent = printed
        ? 'This is the value the 2016 paper prints. Five places is where the paper cuts the speed.'
        : 'Not the printed value. Only a cut at five places gives 28;15,42,0,48.';
      v.classList.toggle('hit', printed);
    }
    function diffSexagesimal(digits, exact) {
      return digits.map((d, i) => {
        const sep = i === 0 ? '' : i === 1 ? ';' : ',';
        return sep + (d === exact[i] ? d : '<mark class="bad">' + d + '</mark>');
      }).join('');
    }
    slider.addEventListener('input', update);
    update();

    const body = $('plimpton').tBodies[0];
    E.PLIMPTON_SLIPS.forEach((row) => {
      body.appendChild(h('tr', row.slip ? {} : { class: 'unexplained' }, [
        h('td', { text: row.cell }), h('td', { class: 'num', text: row.tablet }), h('td', { class: 'num', text: row.expected }),
        h('td', { text: row.slip || 'None found' }),
      ]));
    });
  });

  // ------------------------------------------------------------------ II. Hipparchus
  plate('count', () => {
    const seq = E.littleSchroeder(10);
    const list = $('cnt-seq'), slider = $('cnt-n'), cuts = $('cnt-cuts'), verdict = $('cnt-verdict');
    const items = [];
    for (let n = 1; n <= 10; n++) {
      const li = h('li', {}, [h('span', { text: String(n) }), h('b', { text: group(seq[n]) })]);
      list.appendChild(li);
      items.push(li);
    }
    const cache = {};
    function glyph(sides, diagonals) {
      const size = 48, r = 20, c = size / 2;
      const pt = (i) => {
        const a = -Math.PI / 2 + (2 * Math.PI * i) / sides + (sides % 2 ? 0 : Math.PI / sides);
        return [c + r * Math.cos(a), c + r * Math.sin(a)];
      };
      const svg = s('svg', { viewBox: `0 0 ${size} ${size}`, class: diagonals.length === sides - 3 ? 'cut full' : 'cut' });
      svg.appendChild(s('polygon', { points: Array.from({ length: sides }, (_, i) => pt(i).map((v) => v.toFixed(1)).join(',')).join(' ') }));
      diagonals.forEach(([i, k]) => {
        const p = pt(i), q = pt(k);
        svg.appendChild(s('line', { x1: p[0].toFixed(1), y1: p[1].toFixed(1), x2: q[0].toFixed(1), y2: q[1].toFixed(1) }));
      });
      return svg;
    }
    function update() {
      const n = Number(slider.value), sides = n + 1;
      $('cnt-n-out').textContent = n;
      items.forEach((li, i) => li.classList.toggle('on', i + 1 === n));
      if (!cache[sides]) {
        const t0 = performance.now();
        const all = E.dissections(sides);
        cache[sides] = { all: sides <= 7 ? all.sort((a, b) => a.length - b.length) : null, count: all.length,
          full: all.filter((d) => d.length === sides - 3).length, ms: Math.round(performance.now() - t0) };
      }
      const found = cache[sides];
      const ok = BigInt(found.count) === seq[n];
      clear(cuts);
      if (found.all) found.all.forEach((d) => cuts.appendChild(glyph(sides, d)));
      cuts.classList.toggle('empty', !found.all);
      let text = `A polygon with ${sides} sides can be cut in ${group(found.count)} ${found.count === 1 ? 'way' : 'ways'}. `;
      text += found.all ? 'All of them are drawn below. ' : `That is too many to draw. Your browser listed them all in ${found.ms} milliseconds and counted. `;
      text += `${group(found.full)} cut it all the way into triangles` + (found.all && sides > 3 ? ', shown in gold. ' : '. ');
      text += ok ? `The count equals the entry for ${plural(n, 'letter')}.` : 'The count does not equal the sequence. Something is wrong.';
      if (n === 10) text += ' This is Hipparchus’s number.';
      verdict.textContent = text;
      verdict.classList.toggle('hit', ok);
    }
    slider.addEventListener('input', update);
    update();
  });

  // ------------------------------------------------------------------ III. Jing Fang
  plate('pitches', () => {
    const jf = E.jingFang();
    const svg = $('jf-svg'), slider = $('jf-k');
    const C = 210, R = 178;
    const at = (step, radius) => {
      const a = -Math.PI / 2 + (2 * Math.PI * step) / 53;
      return [C + radius * Math.cos(a), C + radius * Math.sin(a)];
    };
    svg.appendChild(s('circle', { class: 'ring', cx: C, cy: C, r: R }));
    for (let i = 0; i < 53; i++) {
      const p = at(i, R - 5), q = at(i, R + 5);
      svg.appendChild(s('line', { class: 'tick', x1: p[0], y1: p[1], x2: q[0], y2: q[1] }));
    }
    [0, 13, 26, 40].forEach((i) => {
      const p = at(i, R + 22);
      svg.appendChild(s('text', { class: 'lab dim', x: p[0], y: p[1] + 4, 'text-anchor': 'middle' }, String(i)));
    });
    const path = s('polyline', { class: 'chain' });
    const dots = s('g');
    svg.appendChild(path);
    svg.appendChild(dots);
    const radiusOf = (k) => (k < 53 ? R : R - 26);
    function update() {
      const k = Number(slider.value);
      $('jf-k-out').textContent = k;
      clear(dots);
      const pts = [];
      for (let i = 0; i <= k; i++) {
        const off = jf.stepsRead[i] !== jf.stepsExact[i];
        const p = at(jf.stepsRead[i], radiusOf(i));
        pts.push(at(jf.stepsExact[i], radiusOf(i)).join(','));
        if (off) {
          const should = at(jf.stepsExact[i], radiusOf(i));
          dots.appendChild(s('line', { class: 'astray', x1: p[0], y1: p[1], x2: should[0], y2: should[1] }));
          dots.appendChild(s('circle', { class: 'dot ghost', cx: should[0], cy: should[1], r: 4 }));
        }
        dots.appendChild(s('circle', { class: 'dot' + (off ? ' off' : '') + (i === k ? ' now' : '') + (jf.agree[i] ? '' : ' clash'), cx: p[0], cy: p[1], r: i === k ? 7 : 3.6 }));
      }
      path.setAttribute('points', pts.join(' '));
      const row = jf.rows[k], exactFloor = jf.exact[k].floor();
      $('jf-name').textContent = row[0];
      $('jf-number').innerHTML = jf.implied[k] === null ? group(row[1]) : diffMarkup(group(row[1]), group(jf.implied[k]), 'bad');
      $('jf-string').textContent = jf.implied[k] === null ? 'not a whole number' : group(jf.implied[k]);
      $('jf-exact').textContent = group(exactFloor);
      $('jf-step').textContent = jf.stepsRead[k] + ' of 53' + (jf.stepsRead[k] !== jf.stepsExact[k] ? ', should be ' + jf.stepsExact[k] : '');
      const v = $('jf-verdict');
      let text, good = false;
      if (!jf.agree[k]) text = jf.stepsRead[k] !== jf.stepsExact[k]
        ? 'The two columns disagree, and the number is off its step. The string column has the value that fits.'
        : 'The two columns disagree here. One of them was miscopied.';
      else if (k === 53) text = 'Both columns say 176,776. The exact value begins 176,777. After 53 steps the chain is back within a hair of where it began.';
      else if (BigInt(row[1]) === exactFloor) { text = 'Number, string and exact value agree.'; good = true; }
      else text = 'The two columns agree with each other and differ from the exact value by ' + String(BigInt(row[1]) - exactFloor).replace('-', '−') + '.';
      if (k >= 53 && k !== 53) text += ' This pitch shares a step with pitch ' + (k - 53) + ', one lap earlier.';
      v.textContent = text;
      v.classList.toggle('hit', good);
      $('jf-play-b').textContent = 'Hear step ' + k;
    }
    slider.addEventListener('input', update);
    update();

    const tally = $('jf-tally');
    [[jf.agreeCount + ' of 60', 'entries where number and string agree'],
      [group(jf.caught) + ' of ' + group(jf.changes), 'single-digit changes caught by the string column'],
      [(60 - jf.offStep.length) + ' of 60', 'numbers that land on their step of 53'],
      [jf.twelve + ' of 60', 'pitches that 12 equal steps can tell apart'],
    ].forEach(([n, label]) => tally.appendChild(h('li', {}, [h('b', { text: n }), h('span', { text: label })])));

    // Sound: two sine tones whose frequencies stand in the ratio of the table's lengths.
    const Ctx = window.AudioContext || window.webkitAudioContext;
    const buttons = ['jf-play-a', 'jf-play-b', 'jf-play-both'].map($);
    if (!Ctx) { buttons.forEach((b) => { b.hidden = true; }); return; }
    let ctx = null;
    const freq = (k) => (220 * E.JF_BASE) / jf.numbers[k];
    function tone(k, start, length) {
      const osc = ctx.createOscillator(), gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.value = freq(k);
      gain.gain.setValueAtTime(0, start);
      gain.gain.linearRampToValueAtTime(0.22, start + 0.06);
      gain.gain.setValueAtTime(0.22, start + length - 0.25);
      gain.gain.linearRampToValueAtTime(0, start + length);
      osc.connect(gain).connect(ctx.destination);
      osc.start(start);
      osc.stop(start + length + 0.05);
    }
    function play(list, length) {
      try {
        ctx = ctx || new Ctx();
        if (ctx.state === 'suspended') ctx.resume().catch(() => {});
        const t = ctx.currentTime + 0.05;
        list.forEach((k) => tone(k, t, length));
      } catch (err) { /* sound is refused here; the plate still works without it */ }
    }
    buttons[0].addEventListener('click', () => play([0], 1.6));
    buttons[1].addEventListener('click', () => play([Number(slider.value)], 1.6));
    buttons[2].addEventListener('click', () => play([0, Number(slider.value)], 5));
  });

  // ------------------------------------------------------------------ IV. Liu Hui
  plate('liu', () => {
    let places = 1, mode = 'floor';
    const body = $('liu-table').tBodies[0], verdict = $('liu-verdict');
    const label = (kind, n) => (kind === 'side' ? `${n} sides: the squared side` : `${n} sides: a quarter of the last`);
    function update() {
      const rows = E.liuHuiMatches(places, mode);
      clear(body);
      rows.forEach((r) => {
        const his = group(r.his), mine = group(r.replayed);
        body.appendChild(h('tr', { class: r.match ? 'ok' : 'miss' }, [
          h('td', { text: label(r.kind, r.n) }), h('td', { class: 'num', text: his }),
          h('td', { class: 'num', html: diffMarkup(mine, his, 'bad') + (r.match ? ' <span class="tick-ok" aria-label="matches">✓</span>' : '') }),
        ]));
      });
      const hits = rows.filter((r) => r.match).length;
      verdict.textContent = hits === 7
        ? 'All 7 figures regenerated. Of the twelve conventions, this is the only one that does it.'
        : `${hits} of 7 figures regenerated. The digits in red are where this convention parts from his text.`;
      verdict.classList.toggle('hit', hits === 7);
    }
    segmented('liu-places', 'liu-places', [0, 1, 2, 3, 4, 5].map((p) => [p, String(p)]), places, (v) => { places = v; update(); });
    segmented('liu-mode', 'liu-mode', [['floor', 'cut off'], ['nearest', 'rounded']], mode, (v) => { mode = v; update(); });
    update();

    const t = E.liuHuiThirtySix();
    const in625 = (x) => x.mul(625).toString() + '/625';
    $('liu-diff').textContent = in625(t.diff);
    $('liu-third').textContent = in625(t.third);
    $('liu-sum').textContent = t.sum.toDecimal(4);
    $('liu-round').textContent = t.hundredths.toDecimal(2);
    $('liu-back').textContent = in625(t.back);
  });

  plate('wall', () => {
    const svg = $('wall-svg'), verdict = $('wall-verdict');
    const units = {
      liu: { radius: 10n ** 6n, name: 'Liu Hui', unit: 'one hu', text: 'radius of one million <i>hu</i> (Liu Hui)' },
      zu: { radius: 5n * 10n ** 7n, name: 'Zu Chongzhi', unit: 'one unit', text: 'diameter of one hundred million (Zu Chongzhi)' },
    };
    const log10 = (x) => {
      const digits = (v) => { const t = v.toString(); return t.length - 1 + Math.log10(Number(t.slice(0, 15)) / Math.pow(10, Math.min(t.length, 15) - 1)); };
      return digits(x.n) - digits(x.d);
    };
    const W = 760, H = 330, left = 64, right = 16, top = 18, bottom = 64;
    const doublings = 15, yMax = 16, yMin = -8;
    const Y = (v) => top + ((yMax - v) / (yMax - yMin)) * (H - top - bottom);
    function draw(key) {
      const u = units[key];
      const incs = E.trueIncrements(u.radius, doublings);
      const last = E.lastResolved(u.radius);
      clear(svg);
      for (let p = yMin; p <= yMax; p += 4) {
        svg.appendChild(s('line', { class: p === 0 ? 'unit-line' : 'grid', x1: left, y1: Y(p), x2: W - right, y2: Y(p) }));
        const t = s('text', { class: 'lab dim', x: left - 8, y: Y(p) + 4, 'text-anchor': 'end' });
        if (p === 0) t.textContent = '1';
        else { t.appendChild(document.createTextNode('10')); const sup = s('tspan', { dy: -5, 'font-size': 9 }, String(p).replace('-', '−')); t.appendChild(sup); }
        svg.appendChild(t);
      }
      svg.appendChild(s('text', { class: 'lab gold', x: W - right, y: Y(0) - 7, 'text-anchor': 'end' }, u.unit + ' of squared side'));
      const step = (W - left - right) / incs.length, bw = Math.min(30, step * 0.62);
      incs.forEach((inc, i) => {
        const v = Math.max(yMin, log10(inc.lo)), x = left + step * (i + 0.5);
        const above = inc.n <= last;
        const y0 = Y(yMin), y1 = Y(v);
        svg.appendChild(s('rect', { class: 'bar' + (above ? '' : ' lost') + (inc.n === last ? ' last' : ''), x: x - bw / 2, y: Math.min(y0, y1), width: bw, height: Math.abs(y0 - y1) }));
        svg.appendChild(s('text', { class: 'lab' + (inc.n === last ? ' gold' : ' dim'), x, y: H - bottom + (i % 2 ? 31 : 17), 'text-anchor': 'middle', 'font-size': 10 }, group(inc.n)));
      });
      svg.appendChild(s('text', { class: 'lab dim', x: left + (W - left - right) / 2, y: H - 8, 'text-anchor': 'middle' }, 'sides of the polygon'));
      verdict.innerHTML = `With a ${u.text}, the last polygon whose addition is at least one unit has <b>${group(last)}</b> sides. Every doubling after it adds less than the unit can record.`;
    }
    segmented('wall-radius', 'wall-radius', [['liu', 'Liu Hui: radius of 1,000,000 <i>hu</i>'], ['zu', 'Zu Chongzhi: diameter of 100,000,000']], 'liu', draw);
    draw('liu');
  });

  // ------------------------------------------------------------------ V. Aryabhata
  plate('sines', () => {
    const table = E.ARYABHATA, off = E.ARYABHATA_OFF;
    const cells = $('sin-cells'), verdict = $('sin-verdict'), slider = $('sin-d'), row = $('sin-divisor-row');
    let mode = 'table';
    const hay = E.hayashi();
    const li = table.map((_, i) => {
      const node = h('li', {}, [h('span', { class: 'idx', text: String(i + 1) }), h('b'), h('small')]);
      cells.appendChild(node);
      return node;
    });
    function paint(values, noteOf, classOf) {
      li.forEach((node, i) => {
        node.children[1].textContent = group(values[i]);
        node.children[2].textContent = noteOf(i) || '';
        node.className = classOf(i);
      });
    }
    function update() {
      row.hidden = mode !== 'rule';
      if (mode === 'table') {
        paint(table, (i) => (off[i] < 0 ? 'one too small' : off[i] > 0 ? 'one too large' : ''), (i) => (off[i] ? 'miss' : ''));
        verdict.textContent = 'His table. Five of the 24 entries differ by one from the true value rounded to the nearest whole number.';
        verdict.classList.remove('hit');
      } else if (mode === 'rule') {
        const tenths = Number(slider.value);
        const d = E.q(tenths, 10);
        const values = E.ruleTable(d);
        const hits = values.filter((v, i) => v === table[i]).length;
        const shown = tenths % 10 === 0 ? String(tenths / 10) : (tenths / 10).toFixed(1);
        $('sin-d-out').textContent = shown;
        paint(values, (i) => (values[i] === table[i] ? '' : (values[i] > table[i] ? '+' : '−') + Math.abs(values[i] - table[i])), (i) => (values[i] === table[i] ? 'ok' : 'miss'));
        let text = `With the divisor ${shown} the rule matches ${hits} of 24 entries.`;
        if (tenths === 2250) text += ' This is the divisor in the text.';
        if (tenths === 2335) text += ' This is the divisor Nīlakaṇṭha gives, a thousand years later.';
        verdict.textContent = text + ' Small numbers show how far each miss is from his table.';
        verdict.classList.remove('hit');
      } else {
        paint(hay.after, (i) => (i + 1 === hay.adjustedIndex ? 'difference lowered by one' : ''), (i) => (hay.after[i] === table[i] ? 'ok' : 'miss') + (i + 1 === hay.adjustedIndex ? ' flag' : ''));
        const hits = hay.after.filter((v, i) => v === table[i]).length;
        verdict.textContent = `Hayashi’s reconstruction matches ${hits} of 24. Before the sixth difference is lowered, entries 8 and 24 read ${group(hay.before[7])} and ${group(hay.before[23])}, one too high each.`;
        verdict.classList.toggle('hit', hits === 24);
      }
    }
    segmented('sin-mode', 'sin-mode', [['table', 'His table'], ['rule', 'His rule'], ['hayashi', 'Hayashi, 1997']], mode, (v) => { mode = v; update(); });
    slider.addEventListener('input', update);
    update();
  });

  // ------------------------------------------------------------------ VI. Knowing
  plate('wheel', () => {
    const wheel = $('wheel'), verdict = $('wheel-verdict');
    const words = { all: 'all', none: 'none', some: 'some' };
    const explain = {
      sound: 'Sound. The sign shows up where the property is, and never where it is absent.',
      contradictory: 'Contradictory. The sign shows up only where the property is absent. It proves the opposite.',
      unsettled: 'Settles nothing. The sign cannot tell the two kinds of case apart.',
    };
    wheel.appendChild(h('div', { class: 'corner', role: 'presentation' }));
    E.WHEEL.forEach((c) => wheel.appendChild(h('div', { class: 'head', role: 'columnheader', html: `in <b>${words[c]}</b> cases that lack it` })));
    const buttons = [];
    E.WHEEL.forEach((r, ri) => {
      wheel.appendChild(h('div', { class: 'head side', role: 'rowheader', html: `in <b>${words[r]}</b> cases that have it` }));
      E.WHEEL.forEach((c, ci) => {
        const cell = 3 * ri + ci + 1, v = E.wheelVerdict(cell);
        const btn = h('button', { type: 'button', class: 'cell ' + v, 'aria-pressed': 'false' }, [h('span', { text: String(cell) }), h('b', { text: v === 'unsettled' ? 'settles nothing' : v })]);
        btn.addEventListener('click', () => choose(cell));
        wheel.appendChild(btn);
        buttons[cell] = { btn, r, c, v };
      });
    });
    function choose(cell) {
      buttons.forEach((b, i) => b && b.btn.setAttribute('aria-pressed', String(i === cell)));
      const b = buttons[cell];
      let text = `Cell ${cell}: the sign appears in ${words[b.r]} of the cases that have the property and in ${words[b.c]} of the cases that lack it. ${explain[b.v]}`;
      if (cell === 5) text = 'Cell 5: the sign is seen in no example at all. Nothing has been shown either way.';
      verdict.textContent = text;
      verdict.classList.toggle('hit', b.v === 'sound');
    }
    choose(2);
  });

  plate('line', () => {
    const slider = $('line-r'), bar = $('line-bar'), verdict = $('line-verdict');
    const parts = [0, 1, 2, 3].map((i) => { const d = h('i', { class: i === 1 || i === 2 ? 'mid' : '' }); bar.appendChild(d); return d; });
    function update() {
      const a = BigInt(slider.value), b = 20n - a;
      const seg = [a * a, a * b, a * b, b * b];
      seg.forEach((v, i) => { parts[i].style.flexGrow = String(v); parts[i].textContent = String(v); });
      $('line-r-out').textContent = `${a} to ${b}`;
      verdict.textContent = `Cut at ${a} to ${b}, then cut each part the same way. Of 400 equal units, the four parts are ${seg.join(', ').replace(/, (\d+)$/, ' and $1')}. The two middle parts are equal.`;
      verdict.classList.toggle('hit', seg[1] === seg[2]);
    }
    slider.addEventListener('input', update);
    update();
  });

  // ------------------------------------------------------------------ VII. Counting
  plate('counting', () => {
    const k = E.khalil();
    $('khalil-sum').textContent = k.terms.map(group).join(' + ') + ' = ' + group(k.total);

    const g = E.shenKuo();
    const digits = String(g.board);
    const lead = digits.length % 4 || 4;
    const groups = [digits.slice(0, lead)];
    for (let i = lead; i < digits.length; i += 4) groups.push(digits.slice(i, i + 4));
    const box = $('go-number');
    groups.forEach((part, i) => box.appendChild(h('span', { class: i === 0 ? 'lead' : '', text: part })));
    $('go-verdict').textContent = `${g.digits} digits. After the leading ${groups[0]} stand ${groups.length - 1} groups of four: the word for ten thousand, written ${g.myriads} times.`;
    $('go-verdict').classList.add('hit');

    const names = { 4: '4 points, a board of 2 lines', 9: '9 points, 3 lines', 16: '16 points, 4 lines', 25: '25 points, 5 lines', 19: '19 points, one row', 36: '36 points', 38: '38 points, two rows' };
    const body = $('go-table').tBodies[0];
    g.figures.forEach((f) => {
      const text = group(f.text), exact = group(f.exact);
      const note = f.match ? 'exact' : f.difference === 10n ** 8n ? 'one character missing' : 'corrupt after ten digits';
      body.appendChild(h('tr', { class: f.match ? 'ok' : 'miss' }, [
        h('td', { text: names[f.points] }), h('td', { class: 'num', html: diffMarkup(text, exact, 'bad') }),
        h('td', { class: 'num', text: exact }), h('td', { text: note }),
      ]));
    });
    const chain = $('go-chain');
    chain.appendChild(document.createTextNode('His quick method, counted in rows of the board: '));
    g.procedure.forEach((x, i) => {
      if (i) chain.appendChild(h('span', { class: 'arrow', 'aria-hidden': 'true', text: ' › ' }));
      chain.appendChild(h('b', { text: String(x) }));
    });
    chain.appendChild(document.createTextNode(`. ${g.procedure.length - 1} multiplications. A search over every shorter route finds none: the fewest possible is ${g.fewest}.`));
  });

  // ------------------------------------------------------------------ VIII. One degree
  function settled(value, truth) {
    let i = 0;
    while (i < value.length && value[i] === truth[i]) i++;
    return i;
  }
  function splitMarkup(value, upTo) {
    return '<span class="set">' + value.slice(0, upTo) + '</span><span class="unset">' + value.slice(upTo) + '</span>';
  }

  plate('kashi', () => {
    const run = E.sineOfOneDegree(6, 60), truth = E.sineOfOneDegree(12, 60).steps[12];
    const body = $('kashi-table').tBodies[0];
    const show = 34;
    run.steps.forEach((value, i) => {
      const n = settled(value, truth);
      const shown = value.slice(0, show);
      body.appendChild(h('tr', {}, [
        h('td', { text: i === 0 ? 'Start' : String(i) }),
        h('td', { class: 'num', html: splitMarkup(shown, Math.min(n, show)) }),
        h('td', { class: 'num', text: String(Math.max(0, n - 2)) + (n >= show ? ' or more' : '') }),
      ]));
    });
    const exact = E.q(BigInt(truth.replace('.', '')), 10n ** 60n);
    const rows = body.rows, counts = Array.from(rows).map((r) => parseInt(r.cells[2].textContent, 10));
    $('kashi-verdict').textContent = 'In base sixty, as al-Kāshī worked: ' + base60(E.sexagesimal(exact, 10)) + `. Each pass settles about ${Math.round((counts[6] - counts[1]) / 5)} more decimal digits.`;
    $('kashi-verdict').classList.add('hit');
  });

  plate('madhava', () => {
    const digits = 40, pi = E.piFixed(digits).toString();
    const piText = pi[0] + '.' + pi.slice(1);
    const slider = $('mad-n'), body = $('mad-table').tBodies[0], verdict = $('mad-verdict');
    const names = ['The series alone', 'With the first correction', 'With the second', 'With the third'];
    function update() {
      const n = Number(slider.value), m = E.madhava(n);
      $('mad-n-out').textContent = n;
      clear(body);
      const right = [];
      [m.plain].concat(m.corrected).forEach((value, i) => {
        const text = value.toDecimal(30), k = settled(text, piText);
        right.push(Math.max(0, k - 2));
        body.appendChild(h('tr', {}, [h('td', { text: names[i] }), h('td', { class: 'num', html: splitMarkup(text, k) }), h('td', { class: 'num', text: String(Math.max(0, k - 2)) })]));
      });
      verdict.textContent = `${plural(n, 'term')}. The series alone has ${plural(right[0], 'decimal place')} of π right. The third correction has ${right[3]}.` +
        (n === 3 ? ' A quarter of that value is exactly ' + m.quarterCircle[2].toString() + '.' : '');
    }
    slider.addEventListener('input', update);
    update();
  });

  // ------------------------------------------------------------------ IX. Shrine
  plate('sangaku', () => {
    const svg = $('san-svg');
    const angles = {
      4: [18, 104, 196, 301], 5: [12, 81, 149, 231, 302], 6: [8, 62, 131, 187, 251, 310],
      7: [5, 52, 110, 158, 214, 262, 318], 8: [4, 44, 96, 138, 186, 229, 277, 322],
    };
    const C = 210, R = 180;
    let sides = 6, index = 0, tris = [];
    function triangulations(i, j) {
      if (j - i < 2) return [[]];
      const out = [];
      for (let k = i + 1; k < j; k++)
        for (const left of triangulations(i, k)) for (const right of triangulations(k, j)) out.push(left.concat([[i, k, j]], right));
      return out;
    }
    function draw() {
      const pts = angles[sides].map((deg) => { const a = (deg * Math.PI) / 180; return [Math.cos(a), -Math.sin(a)]; });
      const P = (p) => [C + R * p[0], C + R * p[1]];
      const dist = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]);
      clear(svg);
      svg.appendChild(s('circle', { class: 'ring', cx: C, cy: C, r: R }));
      let sum = 0, squares = 0;
      tris[index].forEach(([i, j, k]) => {
        const A = pts[i], B = pts[j], D = pts[k];
        const a = dist(B, D), b = dist(A, D), c = dist(A, B), per = a + b + c;
        const area = Math.abs((B[0] - A[0]) * (D[1] - A[1]) - (D[0] - A[0]) * (B[1] - A[1])) / 2;
        const r = (2 * area) / per;
        const centre = [(a * A[0] + b * B[0] + c * D[0]) / per, (a * A[1] + b * B[1] + c * D[1]) / per];
        sum += r; squares += r * r;
        const tri = [A, B, D].map((p) => P(p).map((v) => v.toFixed(1)).join(',')).join(' ');
        svg.appendChild(s('polygon', { class: 'tri', points: tri }));
        const cc = P(centre);
        svg.appendChild(s('circle', { class: 'incircle', cx: cc[0].toFixed(1), cy: cc[1].toFixed(1), r: (R * r).toFixed(1) }));
      });
      svg.appendChild(s('polygon', { class: 'ink', points: pts.map((p) => P(p).map((v) => v.toFixed(1)).join(',')).join(' ') }));
      pts.forEach((p) => { const q = P(p); svg.appendChild(s('circle', { class: 'vertex', cx: q[0].toFixed(1), cy: q[1].toFixed(1), r: 3 })); });
      $('san-index').textContent = `${index + 1} of ${tris.length}`;
      $('san-sum').textContent = sum.toFixed(6);
      $('san-sq').textContent = squares.toFixed(6);
    }
    function setSides(n) { sides = n; index = 0; tris = triangulations(0, n - 1); draw(); }
    segmented('san-sides', 'san-sides', [4, 5, 6, 7, 8].map((n) => [n, String(n)]), sides, setSides);
    $('san-next').addEventListener('click', () => { index = (index + 1) % tris.length; draw(); });
    setSides(sides);

    $('hexlet-chain').textContent = E.hexlet().chain.join(', ');
  });

  plate('seki', () => {
    const acc = E.acceleration();
    const body = $('seki-table').tBodies[0];
    const rows = [
      ['Seki’s largest polygon, 2<sup>17</sup> sides', acc.seki.raw, acc.seki.rawError],
      ['His rule on the polygons of 2<sup>15</sup>, 2<sup>16</sup> and 2<sup>17</sup> sides', acc.seki.rule, acc.seki.ruleError],
      ['al-Kāshī’s largest polygon, 3 × 2<sup>28</sup> sides', acc.kashi.raw, acc.kashi.rawError],
      ['Seki’s rule on al-Kāshī’s last three polygons', acc.kashi.rule, acc.kashi.ruleError],
    ];
    rows.forEach(([name, value, err], i) => {
      const shown = value.slice(0, 42), k = settled(shown, acc.pi);
      body.appendChild(h('tr', { class: i % 2 ? 'ok' : '' }, [
        h('td', { html: name }), h('td', { class: 'num', html: splitMarkup(shown, k) }),
        h('td', { class: 'num', html: '10<sup>−' + err + '</sup>' }),
      ]));
    });
    $('seki-verdict').textContent = `On Seki’s own polygons the rule takes the error from below 10 to the −${acc.seki.rawError} to below 10 to the −${acc.seki.ruleError}. On al-Kāshī’s it goes from −${acc.kashi.rawError} to −${acc.kashi.ruleError}.`;
    $('seki-verdict').classList.add('hit');
  });

  // ------------------------------------------------------------------ X. Logic
  plate('post', () => {
    const p = E.postTest();
    const names = { 1: 'NOR', 7: 'NAND' };
    const tally = $('post-tally');
    [[group(p.agree) + ' of ' + group(p.subsets), 'sets where the slow way and Post’s test agree'],
      [group(p.complete), 'sets that can build every connective'],
      [p.sole.map((f) => names[f] || f).join(' and '), 'the only connectives that are enough alone'],
      [String(p.families), 'distinct closed families'],
    ].forEach(([n, label]) => tally.appendChild(h('li', {}, [h('b', { text: n }), h('span', { text: label })])));

    const box = $('post-patterns');
    const affine = E.affineFour().sort((a, b) => E.weight16(a) - E.weight16(b) || a - b);
    affine.forEach((t) => {
      const svg = s('svg', { viewBox: '0 0 40 40', class: 'pattern' });
      for (let i = 0; i < 16; i++) {
        const on = (t >> i) & 1;
        svg.appendChild(s('circle', { cx: 8 + (i % 4) * 8, cy: 8 + Math.floor(i / 4) * 8, r: on ? 3 : 1.2, class: on ? 'on' : 'offdot' }));
      }
      box.appendChild(svg);
    });
    const weights = {};
    affine.forEach((t) => { const w = E.weight16(t); weights[w] = (weights[w] || 0) + 1; });
    $('post-verdict').textContent = `${affine.length} functions: ${weights[0]} with no dot filled, ${weights[8]} with eight, ${weights[16]} with all sixteen.`;
    $('post-verdict').classList.add('hit');
  });

  // ------------------------------------------------------------------ XI. Packing
  plate('packing', () => {
    const canvas = $('pack-canvas'), ctx = canvas.getContext('2d');
    const css = getComputedStyle(document.documentElement);
    const gold = css.getPropertyValue('--gold').trim() || '#e2b65a';
    const vellum = css.getPropertyValue('--vellum').trim() || '#ece4d2';
    const BOUND = 100000;
    const familyName = { 1: 'n²', 2: '2n²', 3: '3n²', 6: '6n²' };
    const familyWords = { 1: 'square number', 2: 'number of the form 2n²', 3: 'number of the form 3n²', 6: 'number of the form 6n²' };
    const cache = {};

    function layout(root) {
      // Outer circle at the origin; the other three placed by the distances between centres.
      const [k0, k1, k2, k3] = root;
      const R = 1 / -k0, r1 = 1 / k1, r2 = 1 / k2, r3 = 1 / k3;
      const c1 = [R - r1, 0];
      const d2 = R - r2, cos2 = (c1[0] * c1[0] + d2 * d2 - (r1 + r2) * (r1 + r2)) / (2 * c1[0] * d2);
      const a2 = Math.acos(Math.max(-1, Math.min(1, cos2)));
      const c2 = [d2 * Math.cos(a2), d2 * Math.sin(a2)];
      const d3 = R - r3, cos3 = (c1[0] * c1[0] + d3 * d3 - (r1 + r3) * (r1 + r3)) / (2 * c1[0] * d3);
      const a3 = Math.acos(Math.max(-1, Math.min(1, cos3)));
      const options = [[d3 * Math.cos(a3), d3 * Math.sin(a3)], [d3 * Math.cos(a3), -d3 * Math.sin(a3)]];
      const miss = (c) => Math.abs(Math.hypot(c[0] - c2[0], c[1] - c2[1]) - (r2 + r3));
      const c3 = miss(options[0]) < miss(options[1]) ? options[0] : options[1];
      return [{ k: k0, x: 0, y: 0 }, { k: k1, x: c1[0], y: c1[1] }, { k: k2, x: c2[0], y: c2[1] }, { k: k3, x: c3[0], y: c3[1] }];
    }

    function draw(root) {
      const size = canvas.width, pad = 14, scale = (size / 2 - pad) * -root[0];
      const quad = layout(root);
      ctx.clearRect(0, 0, size, size);
      ctx.lineWidth = 1.5;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      const circle = (c) => {
        const r = Math.abs(scale / c.k), x = size / 2 + c.x * scale, y = size / 2 - c.y * scale;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, 2 * Math.PI);
        if (c.k > 0) { ctx.fillStyle = 'rgba(226,182,90,' + Math.min(0.2, 0.05 + 0.5 / c.k) + ')'; ctx.fill(); }
        ctx.strokeStyle = gold;
        ctx.globalAlpha = c.k < 0 ? 0.9 : Math.max(0.35, Math.min(1, r / 14));
        ctx.stroke();
        ctx.globalAlpha = 1;
        if (c.k > 0 && r > 13) {
          ctx.fillStyle = vellum;
          ctx.font = '500 ' + Math.round(Math.max(11, Math.min(r * 0.62, 54))) + 'px "IBM Plex Mono", ui-monospace, monospace';
          ctx.fillText(String(c.k), x, y + 1);
        }
      };
      quad.forEach(circle);
      const stack = [[quad, -1]];
      while (stack.length) {
        const [q, skip] = stack.pop();
        for (let i = 0; i < 4; i++) {
          if (i === skip) continue;
          let sk = 0, sx = 0, sy = 0;
          for (let j = 0; j < 4; j++) if (j !== i) { sk += q[j].k; sx += q[j].k * q[j].x; sy += q[j].k * q[j].y; }
          const k = 2 * sk - q[i].k;
          if (k <= q[i].k || scale / k < 1.1) continue;
          const c = { k, x: (2 * sx - q[i].k * q[i].x) / k, y: (2 * sy - q[i].k * q[i].y) / k };
          circle(c);
          const next = q.slice();
          next[i] = c;
          stack.push([next, i]);
        }
      }
    }

    function show(index) {
      const root = E.PACKINGS[index];
      cache[index] = cache[index] || E.packingFamilies(root, BOUND);
      const f = cache[index];
      draw(root);
      $('pack-present').textContent = group(f.present);
      $('pack-absent').textContent = group(f.absent);
      const body = $('pack-table').tBodies[0];
      clear(body);
      const empty = [];
      [1, 2, 3, 6].forEach((m) => {
        const fam = f.families[m];
        const none = fam.admissible > 0 && fam.present === 0;
        if (none) empty.push(m);
        body.appendChild(h('tr', { class: none ? 'miss' : '' }, [
          h('td', { class: 'num', text: familyName[m] }),
          h('td', { class: 'num', text: fam.admissible === 0 ? 'not allowed' : none ? 'none' : group(fam.present) }),
          h('td', { class: 'num', text: group(fam.admissible) }),
        ]));
      });
      const v = $('pack-verdict');
      v.textContent = empty.length
        ? 'Up to 100,000 this packing contains no ' + empty.map((m) => familyWords[m]).join(empty.length > 2 ? ', no ' : ' and no ').replace(/, no (?!.*, no )/, empty.length > 2 ? ' and no ' : ', no ') + '. Each of these families has members with an allowed remainder.'
        : 'No whole family is missing from this packing up to 100,000.';
      v.classList.toggle('hit', empty.length === 0);
    }
    segmented('pack-root', 'pack-root', E.PACKINGS.map((r, i) => [i, r.join(', ').replace(/-/g, '−')]), 3, show);
    show(3);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => {
      const chosen = document.querySelector('#pack-root input:checked');
      draw(E.PACKINGS[chosen ? Number(chosen.value) : 3]);
    });
  });

  // ------------------------------------------------------------------ rail and top bar
  (function chrome() {
    const sections = Array.from(document.querySelectorAll('main > section'));
    const links = Array.from(document.querySelectorAll('.rail a'));
    const year = $('now-year'), title = $('now-title'), bar = $('progress');
    let active = -1, queued = false;
    function update() {
      queued = false;
      const mark = window.innerHeight * 0.35;
      let current = 0;
      sections.forEach((sec, i) => { if (sec.getBoundingClientRect().top <= mark) current = i; });
      const max = document.documentElement.scrollHeight - window.innerHeight;
      bar.style.transform = 'scaleX(' + (max > 0 ? Math.min(1, window.scrollY / max) : 0) + ')';
      if (current === active) return;
      active = current;
      year.textContent = sections[current].dataset.year;
      title.textContent = sections[current].dataset.title;
      links.forEach((a, i) => {
        if (i === current) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
      });
    }
    window.addEventListener('scroll', () => { if (!queued) { queued = true; requestAnimationFrame(update); } }, { passive: true });
    window.addEventListener('resize', update);
    update();
  })();
})();
