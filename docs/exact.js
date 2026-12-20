/* exact.js
   Whole-number and exact-fraction calculations for the hist0ria site.
   Each function is a port of one in the verifiers under excavations/.
   No floating point is used for any figure the page labels "computed here".
   Loads as a plain script in a browser (window.Exact) and as a module in Node.
   Check it against the committed certificates with: node docs/check.js */
(function (root) {
  'use strict';
  const B = BigInt;

  // ------------------------------------------------------------------ basics

  function isqrt(n) {
    if (n < 0n) throw new RangeError('square root of a negative number');
    if (n < 2n) return n;
    let x = 1n << B((n.toString(2).length + 1) >> 1);
    for (;;) {
      const y = (x + n / x) >> 1n;
      if (y >= x) return x;
      x = y;
    }
  }

  function gcd(a, b) {
    if (a < 0n) a = -a;
    if (b < 0n) b = -b;
    while (b) [a, b] = [b, a % b];
    return a;
  }

  function floorDiv(a, b) {
    const q = a / b;
    return a % b !== 0n && (a < 0n) !== (b < 0n) ? q - 1n : q;
  }

  class Q {
    constructor(n, d = 1n) {
      n = B(n); d = B(d);
      if (d === 0n) throw new RangeError('zero denominator');
      if (d < 0n) { n = -n; d = -d; }
      const g = gcd(n, d) || 1n;
      this.n = n / g; this.d = d / g;
    }
    static of(x) { return x instanceof Q ? x : new Q(x); }
    add(o) { o = Q.of(o); return new Q(this.n * o.d + o.n * this.d, this.d * o.d); }
    sub(o) { o = Q.of(o); return new Q(this.n * o.d - o.n * this.d, this.d * o.d); }
    mul(o) { o = Q.of(o); return new Q(this.n * o.n, this.d * o.d); }
    div(o) { o = Q.of(o); return new Q(this.n * o.d, this.d * o.n); }
    cmp(o) { o = Q.of(o); const x = this.n * o.d - o.n * this.d; return x < 0n ? -1 : x > 0n ? 1 : 0; }
    eq(o) { return this.cmp(o) === 0; }
    floor() { return floorDiv(this.n, this.d); }
    roundHalfUp() { return floorDiv(2n * this.n + this.d, 2n * this.d); }
    toString() { return this.d === 1n ? String(this.n) : this.n + '/' + this.d; }
    /* Decimal expansion cut off (not rounded) after `places` places. Non-negative values only. */
    toDecimal(places) {
      const scaled = (this.n * 10n ** B(places)) / this.d;
      const s = scaled.toString().padStart(places + 1, '0');
      return s.slice(0, s.length - places) + '.' + s.slice(s.length - places);
    }
  }
  const q = (n, d = 1n) => new Q(n, d);

  function sexagesimal(x, places) {
    x = Q.of(x);
    const whole = x.floor();
    let frac = x.sub(whole);
    const out = [Number(whole)];
    for (let i = 0; i < places; i++) {
      frac = frac.mul(60);
      const d = frac.floor();
      out.push(Number(d));
      frac = frac.sub(d);
    }
    return out;
  }

  const group = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ',');

  // ------------------------------------------------- Babylon: Jupiter's trapezoid
  // other-houses W08 and transformed-fits F7 (after Ossendrijver 2016).

  function jupiter() {
    const v1 = q(1, 5), v2 = q(19, 120), days = q(60);
    const slope = v1.sub(v2).div(days);
    const total = days.mul(v1.add(v2)).div(2);
    const vc2 = v1.mul(v1).sub(slope.mul(total));
    const cutAt = (p) => {
      const root = isqrt((vc2.n * 60n ** B(2 * p)) / vc2.d);
      return q(root, 60n ** B(p));
    };
    const lo = cutAt(12), hi = lo.add(q(1, 60n ** 12n));
    const tLo = v1.sub(hi).div(slope), tHi = v1.sub(lo).div(slope);
    const exact = sexagesimal(tLo, 6);
    if (exact.join() !== sexagesimal(tHi, 6).join()) throw new Error('crossing time not certified');
    return {
      v1, v2, days: 60, total, vc2,
      exactTime: exact,
      fromCut(p) {
        const v = cutAt(p);
        return { velocity: sexagesimal(v, p), time: sexagesimal(v1.sub(v).div(slope), 6) };
      },
    };
  }

  // Plimpton 322, transformed-fits F5. The tablet's figures are recalled in that study.
  const PLIMPTON_SLIPS = [
    { cell: 'Row 9, short side', tablet: '9,1', expected: '8,1', slip: 'one wedge too many' },
    { cell: 'Row 13, short side', tablet: '7,12,1', expected: '2,41', slip: 'the square was written' },
    { cell: 'Row 15, diagonal', tablet: '53', expected: '1,46', slip: 'half was written' },
    { cell: 'Row 2, first column', tablet: '…14,56,15', expected: '…14,50,6,15', slip: 'two places written as one' },
    { cell: 'Row 8, first column', tablet: '…33,59,3,45', expected: '…33,45,14,3,45', slip: 'two places written as one' },
    { cell: 'Row 2, diagonal', tablet: '3,12,1', expected: '1,20,25', slip: null },
  ];

  // ------------------------------------------------------ Hipparchus's count
  // other-houses W01.

  function littleSchroeder(count) {
    const s = [0n, 1n, 1n];
    for (let n = 2; n < count; n++) {
      const num = 3n * B(2 * n - 1) * s[n] - B(n - 2) * s[n - 1];
      if (num % B(n + 1) !== 0n) throw new Error('recurrence divisibility');
      s.push(num / B(n + 1));
    }
    return s; // s[1] .. s[count]
  }

  /* Every way to cut a convex polygon with `sides` sides by non-crossing diagonals,
     the empty cut included. A second, independent count of the same numbers. */
  function dissections(sides) {
    const diagonals = [];
    for (let i = 0; i < sides; i++)
      for (let j = i + 2; j < sides; j++)
        if (!(i === 0 && j === sides - 1)) diagonals.push([i, j]);
    const cross = (a, b) => (a[0] < b[0] && b[0] < a[1] && a[1] < b[1]) || (b[0] < a[0] && a[0] < b[1] && b[1] < a[1]);
    const out = [];
    (function extend(start, chosen) {
      out.push(chosen.slice());
      for (let k = start; k < diagonals.length; k++) {
        if (chosen.every((c) => !cross(c, diagonals[k]))) {
          chosen.push(diagonals[k]);
          extend(k + 1, chosen);
          chosen.pop();
        }
      }
    })(0, []);
    return out;
  }

  // ------------------------------------------------------ Jing Fang's sixty pitches
  // excavations/jing-fang-table. Rows are in the text's own generation order:
  // [name, number, 1 if the next pitch is generated upward, string [chi, cun, numerator],
  //  pipe digits, remainder word].
  const JF_ROWS = [
    ["黃鐘",177147,0,[9,0,0],[9,0,0],""], ["林鐘",118098,1,[6,0,0],[6,0,0],""], ["太蔟",157464,0,[8,0,0],[8,0,0],""],
    ["南呂",104976,1,[5,3,6561],[5,3,3],"強"], ["姑洗",139968,0,[7,1,2187],[7,1,1],"微強"],
    ["應鐘",93312,1,[4,7,8019],[4,7,4],"微強"], ["蕤賓",124416,1,[6,3,4131],[6,3,2],"微強"],
    ["大呂",165888,0,[8,4,5508],[8,4,3],"弱"], ["夷則",110592,1,[5,6,3672],[5,6,2],"弱"],
    ["夾鐘",147456,0,[7,4,18018],[7,4,9],"強"], ["無射",98304,1,[4,9,18573],[4,9,9],"強"],
    ["中呂",131072,1,[6,6,11642],[6,6,6],"弱"], ["執始",174762,0,[8,8,15516],[8,8,7],"大強"],
    ["去滅",116508,1,[5,9,3783],[5,9,2],"弱"], ["時息",155344,0,[7,8,18166],[7,8,9],"少強"],
    ["結躬",103563,1,[5,2,12114],[5,2,6],"少強"], ["變虞",138084,0,[7,0,3030],[7,0,1],"半強"],
    ["遲內",92056,1,[4,6,15142],[4,6,8],"弱"], ["盛變",122741,1,[6,2,7064],[6,2,3],"大強"],
    ["分否",163654,0,[8,3,2851],[8,3,1],"強"], ["解形",119103,1,[5,5,8465],[5,5,4],"強"],
    ["開時",145470,0,[7,3,17841],[7,3,9],"微強"], ["閉掩",96980,1,[4,9,5333],[4,9,3],"弱"],
    ["南中",129308,1,[6,5,13685],[6,5,7],"微弱"], ["丙盛",172410,0,[8,7,11679],[8,7,6],"微弱"],
    ["安度",114940,1,[5,8,7786],[5,8,4],"弱"], ["屈齊",153253,0,[7,7,16939],[7,7,9],"弱"],
    ["歸期",102169,1,[5,1,17857],[5,1,9],"微強"], ["路時",136225,0,[6,9,4123],[6,9,2],"微強"],
    ["未育",90817,1,[4,6,2752],[4,6,1],"少強"], ["離宮",121819,1,[6,1,10227],[6,1,5],"微強"],
    ["凌陰",161452,0,[8,2,514],[8,2,1],"弱"], ["去南",107635,1,[5,4,13468],[5,4,6],"大強"],
    ["族嘉",143513,0,[7,2,17954],[7,2,9],"微強"], ["鄰齊",95675,1,[4,8,11966],[4,8,6],"微強"],
    ["內負",127567,1,[6,4,15958],[6,4,8],"強"], ["分動",170089,0,[8,6,8152],[8,6,4],"強"],
    ["歸嘉",113393,1,[5,7,11999],[5,7,6],"微強"], ["隨期",151190,0,[7,6,15992],[7,6,8],"強"],
    ["未卯",100794,1,[5,1,4087],[5,1,2],"微強"], ["形始",134392,0,[6,8,5476],[6,8,3],"弱"],
    ["遲時",89595,1,[4,5,10215],[4,5,5],"強"], ["制時",119460,1,[6,0,13620],[6,0,7],"弱"],
    ["少出",159280,0,[8,0,18160],[8,0,9],"強"], ["分積",106188,1,[5,3,18681],[5,3,9],"半強"],
    ["爭南",141582,0,[7,1,18327],[7,1,9],"強"], ["期保",94388,1,[4,7,18779],[4,7,9],"微強"],
    ["物應",125850,1,[6,3,18471],[6,3,9],"強"], ["質末",167800,0,[8,5,4945],[8,5,2],"強"],
    ["否與",111867,1,[5,6,16422],[5,6,8],"強"], ["形晉",149155,0,[7,5,15325],[7,5,8],"弱"],
    ["夷汗",99437,1,[5,0,10220],[5,0,5],"強"], ["依行",132582,1,[6,7,7059],[6,7,3],"大強"],
    ["色育",176776,0,[8,9,15973],[8,9,8],"微強"], ["謙待",117851,1,[5,9,17213],[5,9,9],"弱"],
    ["未知",157134,0,[7,9,16383],[7,9,8],"強"], ["白呂",104756,1,[5,3,4371],[5,3,2],"強"],
    ["南授",139670,0,[7,0,18930],[7,0,9],"大強"], ["分烏",93117,1,[4,7,6059],[4,7,3],"微強"],
    ["南事",124154,0,[6,3,1531],[6,3,1],"弱"],
  ];
  const JF_BASE = 177147, JF_DIVISOR = 19683;

  function jfStringImplied(row) {
    const [chi, cun, rem] = row[3];
    const value = JF_DIVISOR * (chi * 10 + cun) + rem;
    return value % 10 === 0 && rem < JF_DIVISOR ? value / 10 : null;
  }

  function jfExact() {
    const out = [q(JF_BASE)];
    for (let k = 0; k < JF_ROWS.length - 1; k++) out.push(out[k].mul(JF_ROWS[k][2] ? q(4, 3) : q(2, 3)));
    return out;
  }

  /* The nearest of `divisions` equal steps of the octave to the pitch BASE / value,
     by comparing whole-number powers. No logarithms. */
  function nearestStep(value, divisions) {
    let r = q(JF_BASE).div(value);
    while (r.cmp(2) >= 0) r = r.div(2);
    while (r.cmp(1) < 0) r = r.mul(2);
    const num = r.n ** B(divisions), den = r.d ** B(divisions);
    let k = 0;
    while (num >= 2n ** B(k + 1) * den) k++;
    if (num * num >= 2n ** B(2 * k + 1) * den * den) k++;
    return k % divisions;
  }

  function jingFang() {
    const exact = jfExact();
    const numbers = JF_ROWS.map((r) => r[1]);
    const implied = JF_ROWS.map(jfStringImplied);
    const agree = numbers.map((n, k) => implied[k] === n);
    const stepsExact = exact.map((x) => nearestStep(x, 53));
    const stepsRead = numbers.map((n) => nearestStep(q(n), 53));
    const twelve = new Set(exact.map((x) => nearestStep(x, 12))).size;
    // every single-digit change to a self-consistent number, tested against the string column
    let changes = 0, caught = 0;
    numbers.forEach((n, k) => {
      if (!agree[k]) return;
      const digits = String(n);
      for (let i = 0; i < digits.length; i++) {
        for (let d = 0; d <= 9; d++) {
          if (String(d) === digits[i] || (i === 0 && d === 0)) continue;
          changes++;
          if (Number(digits.slice(0, i) + d + digits.slice(i + 1)) !== implied[k]) caught++;
        }
      }
    });
    return {
      rows: JF_ROWS, exact, numbers, implied, agree, stepsExact, stepsRead, twelve, changes, caught,
      agreeCount: agree.filter(Boolean).length,
      offStep: numbers.map((_, k) => k).filter((k) => stepsRead[k] !== stepsExact[k]),
      exactFloor53: exact[53].floor(),
      cutOffMatches: numbers.filter((n, k) => B(n) === exact[k].floor()).length,
      roundedMatches: numbers.filter((n, k) => B(n) === exact[k].roundHalfUp()).length,
    };
  }

  // ------------------------------------------------------ Liu Hui's doubling
  // transformed-fits F1 and excavations/polygon-wall.

  const LIU_HUI = {
    radius: 10n ** 6n,
    sides: { 12: 267949193445n, 24: 68148349466n, 48: 17110278813n, 96: 4282154012n },
    quarters: { 24: 66987298361n, 48: 17037087366n, 96: 4277569703n },
    trueSide12CutOff: 267949192431n,
    figures: [['side', 12], ['quarter', 24], ['side', 24], ['quarter', 48], ['side', 48], ['quarter', 96], ['side', 96]],
  };

  /* His step: quarter the squared side; take the long leg by square root, kept to `places`
     decimal places of a unit; subtract it from the radius; square that; add the quarter back.
     Remainders are cut off (mode 'floor') or rounded (mode 'nearest'). */
  function liuHuiReplay(radius, places, mode, doublings) {
    radius = B(radius);
    const unit = 10n ** B(places);
    const cut = (num, den) => (mode === 'floor' ? num / den : (2n * num + den) / (2n * den));
    const rootOf = (v) => { const r = isqrt(v); return mode === 'floor' || v - r * r <= r ? r : r + 1n; };
    const rows = [];
    let square = radius * radius, n = 6;
    for (let k = 0; k < doublings; k++) {
      const quarter = cut(square, 4n);
      const short = radius * unit - rootOf((radius * radius - quarter) * unit * unit);
      const increment = cut(short * short, unit * unit);
      square = quarter + increment;
      n *= 2;
      rows.push({ n, quarter, squaredSide: square, increment });
    }
    return rows;
  }

  function liuHuiMatches(places, mode) {
    const rows = liuHuiReplay(LIU_HUI.radius, places, mode, 4);
    const by = {};
    rows.forEach((r) => { by[r.n] = r; });
    return LIU_HUI.figures.map(([kind, n]) => {
      const his = kind === 'side' ? LIU_HUI.sides[n] : LIU_HUI.quarters[n];
      const replayed = kind === 'side' ? by[n].squaredSide : by[n].quarter;
      return { kind, n, his, replayed, match: his === replayed };
    });
  }

  /* True squared sides of the inscribed polygons, bracketed at 60 decimal places, and what
     each doubling truly adds to a quarter of the squared side. */
  const WALL_SCALE = 10n ** 60n;
  function trueIncrements(radius, doublings) {
    radius = B(radius);
    const S2 = WALL_SCALE * WALL_SCALE, r2 = radius * radius;
    let lo = r2 * S2, hi = lo, n = 6;
    const out = [];
    for (let k = 0; k < doublings; k++) {
      const rootLo = isqrt(4n * r2 * S2 - hi), rootHi = isqrt(4n * r2 * S2 - lo) + 1n;
      const nlo = 2n * r2 * S2 - radius * WALL_SCALE * rootHi;
      const nhi = 2n * r2 * S2 - radius * WALL_SCALE * rootLo;
      // increment = new squared side minus a quarter of the old one, as a bracket
      out.push({ n: n * 2, lo: q(4n * nlo - hi, 4n * S2), hi: q(4n * nhi - lo, 4n * S2) });
      lo = nlo; hi = nhi; n *= 2;
    }
    return out;
  }

  /* The last polygon whose true increment is at least one unit. */
  function lastResolved(radius, doublings = 30) {
    let last = 0;
    for (const inc of trueIncrements(radius, doublings)) {
      if (inc.lo.cmp(1) < 0 && inc.hi.cmp(1) >= 0) throw new Error('increment too close to one unit');
      if (inc.lo.cmp(1) >= 0) last = inc.n;
    }
    return last;
  }

  function liuHuiThirtySix() {
    const a96 = q(313 * 625 + 584, 625), a192 = q(314 * 625 + 64, 625);
    const diff = a192.sub(a96);
    const third = diff.div(3);
    const sum = a192.add(third);
    const hundredths = q(sum.mul(100).roundHalfUp(), 100);
    return { a96, a192, diff, third, sum, hundredths, back: hundredths.sub(a192) };
  }

  // ------------------------------------------------------ Aryabhata's sines
  // other-houses W14 and transformed-fits F2.

  const ARYABHATA = [225, 449, 671, 890, 1105, 1315, 1520, 1719, 1910, 2093, 2267, 2431, 2585, 2728,
    2859, 2978, 3084, 3177, 3256, 3321, 3372, 3409, 3431, 3438];
  /* Table entry minus the true value rounded to the nearest whole number (transformed-fits F2). */
  const ARYABHATA_OFF = [0, 0, 0, 0, 0, -1, -1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0];

  function cumulativeSines(divisor) {
    divisor = Q.of(divisor);
    const s = [q(225)];
    let d = q(225);
    for (let i = 0; i < 23; i++) {
      d = d.sub(s[i].div(divisor));
      s.push(s[i].add(d));
    }
    return s;
  }

  function ruleTable(divisor) {
    return cumulativeSines(divisor).map((x) => Number(x.roundHalfUp()));
  }

  /* Hayashi (1997): carry the state exactly, round the differences, then lower by one the
     first difference that was rounded upward. */
  function hayashi() {
    const s = cumulativeSines(q(3438, 225).mul(q(3438, 225)));
    const differences = s.map((x, i) => (i ? x.sub(s[i - 1]) : x));
    const rounded = differences.map((x) => Number(x.roundHalfUp()));
    const sums = (list) => { let t = 0; return list.map((x) => (t += x)); };
    const before = sums(rounded);
    const first = differences.findIndex((x, i) => q(rounded[i]).cmp(x) > 0);
    const adjusted = rounded.slice();
    adjusted[first] -= 1;
    return { before, adjustedIndex: first + 1, differences: adjusted, after: sums(adjusted) };
  }

  // ------------------------------------------------------ Dignaga's wheel
  // other-houses W06. Rows: the sign is present in all / none / some of the cases that have
  // the property. Columns: in all / none / some of the cases that lack it.

  const WHEEL = ['all', 'none', 'some'];
  function wheelVerdict(cell) {
    const row = WHEEL[Math.floor((cell - 1) / 3)], col = WHEEL[(cell - 1) % 3];
    if (col === 'none' && row !== 'none') return 'sound';
    if (row === 'none' && col !== 'none') return 'contradictory';
    return 'unsettled';
  }

  // ------------------------------------------------------ al-Khalil and Shen Kuo
  // other-houses W11, W09 and transformed-fits F3.

  function khalil() {
    const terms = [];
    let p = 28n;
    for (let k = 2; k <= 5; k++) { p *= B(28 - k + 1); terms.push(p); }
    return { terms, total: terms.reduce((a, b) => a + b, 0n) };
  }

  const SHEN_KUO = {
    transmitted: { 4: 81n, 9: 19683n, 16: 43046721n, 25: 847288609443n, 36: 150094635282031926n,
      19: 1062261467n, 38: 1350851717448287334n },
  };
  const myriads = (n) => Math.floor((String(n).length - 1) / 4);

  function shortestAdditionChain(target) {
    for (let limit = 0; ; limit++) {
      const extend = (chain) => {
        const top = chain[chain.length - 1];
        if (top === target) return chain;
        if (chain.length - 1 === limit) return null;
        for (let i = chain.length - 1; i >= 0; i--)
          for (let j = i; j >= 0; j--) {
            const next = chain[i] + chain[j];
            if (top < next && next <= target) {
              const found = extend(chain.concat(next));
              if (found) return found;
            }
          }
        return null;
      };
      const found = extend([1]);
      if (found) return { steps: limit, chain: found };
    }
  }

  function shenKuo() {
    const board = 3n ** 361n;
    const figures = Object.keys(SHEN_KUO.transmitted).map(Number).sort((a, b) => a - b).map((points) => {
      const exact = 3n ** B(points), text = SHEN_KUO.transmitted[points];
      return { points, exact, text, match: exact === text, difference: exact - text };
    });
    // His quick procedure: square the row figure, cube, cube, multiply once more.
    const procedure = [1, 2, 4, 6, 12, 18, 19];
    const valid = procedure.every((x, i) => i === 0 || procedure.slice(0, i).some((a) => procedure.slice(0, i).includes(x - a)));
    if (!valid) throw new Error('procedure is not a chain of multiplications');
    return { board, digits: String(board).length, myriads: myriads(board), figures, procedure,
      fewest: shortestAdditionChain(19).steps };
  }

  // ------------------------------------------------------ al-Kashi's sine of one degree
  // exact-operators (chord.md): the small root of 3x - 4x^3 = sin 3 degrees.

  function sineOfOneDegree(iterations = 6, digits = 60) {
    const S = 10n ** B(digits);
    const root = (x) => isqrt(x * S);            // square root of a fixed-point number
    const mul = (a, b) => (a * b) / S;
    const r2 = root(2n * S), r5 = root(5n * S), r6 = root(6n * S);
    const sin18 = (r5 - S) / 4n, cos18 = root(10n * S + 2n * r5) / 4n;
    const sin15 = (r6 - r2) / 4n, cos15 = (r6 + r2) / 4n;
    const s = mul(sin18, cos15) - mul(cos18, sin15);
    const fmt = (x) => { const t = x.toString().padStart(digits + 1, '0'); return t.slice(0, t.length - digits) + '.' + t.slice(t.length - digits); };
    const steps = [];
    let x = s / 3n;
    steps.push(fmt(x));
    for (let i = 0; i < iterations; i++) {
      x = (s + 4n * mul(mul(x, x), x)) / 3n;
      steps.push(fmt(x));
    }
    return { sin3: fmt(s), steps };
  }

  // ------------------------------------------------------ pi, Madhava's corrections, Seki's rule
  // other-houses W05; benchmarks/kerala.md and exact-operators (tails.md).

  function piFixed(digits) {
    const S = 10n ** B(digits + 10);
    const atanInv = (x) => {
      let term = S / B(x), sum = term, k = 1n, sign = -1n;
      const x2 = B(x * x);
      while (term > 0n) {
        term /= x2; k += 2n;
        sum += sign * (term / k);
        sign = -sign;
      }
      return sum;
    };
    return (16n * atanInv(5) - 4n * atanInv(239)) / 10n ** 10n;
  }

  /* The circle series cut after n terms, then with each of the three end corrections. Times four. */
  function madhava(n) {
    let sum = q(0);
    for (let k = 0; k < n; k++) sum = k % 2 ? sum.sub(q(1, 2 * k + 1)) : sum.add(q(1, 2 * k + 1));
    const N = B(n), sign = n % 2 ? -1n : 1n;
    const corrections = [q(1n, 4n * N), q(N, 4n * N * N + 1n), q(N * N + 1n, 4n * N * N * N + 5n * N)];
    return {
      plain: sum.mul(4),
      corrected: corrections.map((c) => sum.add(c.mul(sign)).mul(4)),
      quarterCircle: corrections.map((c) => sum.add(c.mul(sign))),
    };
  }

  /* How many decimal places of `value` (a fixed-point BigInt) agree with `target` before the first
     difference: the error is below 10^-g. */
  function errorExponent(value, target, digits) {
    let err = value - target;
    if (err < 0n) err = -err;
    if (err === 0n) return digits;
    return digits - err.toString().length;
  }

  /* Half-perimeters of inscribed polygons in the unit circle, by repeated doubling. */
  function halfPerimeters(startSides, startSideSquared, doublings, digits) {
    const S = 10n ** B(digits);
    const out = {};
    let m = B(startSideSquared) * S, n = B(startSides);
    for (let k = 0; k <= doublings; k++) {
      out[n] = (n * isqrt(m * S)) / 2n;
      m = 2n * S - isqrt((4n * S - m) * S);
      n *= 2n;
    }
    return out;
  }

  /* Seki's rule (1712), now named after Aitken (1926). */
  const sekiRule = (a, b, c) => b + ((b - a) * (c - b)) / ((b - a) - (c - b));

  function acceleration() {
    const digits = 110, work = 100;
    const pi = piFixed(digits);
    const square = halfPerimeters(4, 2, 15, digits), hexa = halfPerimeters(6, 1, 28, digits);
    const e = (v) => errorExponent(v, pi, digits);
    const fmt = (x) => { const t = x.toString(); return t[0] + '.' + t.slice(1, work - 40); };
    const sekiA = square[2n ** 15n], sekiB = square[2n ** 16n], sekiC = square[2n ** 17n];
    const kA = hexa[3n * 2n ** 26n], kB = hexa[3n * 2n ** 27n], kC = hexa[3n * 2n ** 28n];
    return {
      pi: fmt(pi),
      seki: { raw: fmt(sekiC), rawError: e(sekiC), rule: fmt(sekiRule(sekiA, sekiB, sekiC)), ruleError: e(sekiRule(sekiA, sekiB, sekiC)) },
      kashi: { raw: fmt(kC), rawError: e(kC), rule: fmt(sekiRule(kA, kB, kC)), ruleError: e(sekiRule(kA, kB, kC)) },
    };
  }

  // ------------------------------------------------------ Post's five families
  // other-houses W07. A two-input connective is a 4-bit truth table.

  function compose(f, g, h) {
    let out = 0;
    for (let p = 0; p < 4; p++) {
      const k = 2 * ((g >> p) & 1) + ((h >> p) & 1);
      out |= ((f >> k) & 1) << p;
    }
    return out;
  }

  function closeSet(mask) {
    const members = [];
    for (let f = 0; f < 16; f++) if ((mask >> f) & 1) members.push(f);
    let changed = true;
    while (changed) {
      changed = false;
      const snapshot = members.slice();
      for (const f of snapshot) for (const g of snapshot) for (const h of snapshot) {
        const r = compose(f, g, h);
        if (!((mask >> r) & 1)) { mask |= 1 << r; members.push(r); changed = true; }
      }
    }
    return mask;
  }

  function postClasses() {
    let t0 = 0, t1 = 0, mono = 0, dual = 0, aff = 0;
    for (let f = 0; f < 16; f++) {
      const b = [0, 1, 2, 3].map((p) => (f >> p) & 1);
      if (b[0] === 0) t0 |= 1 << f;
      if (b[3] === 1) t1 |= 1 << f;
      if (b[0] <= b[1] && b[0] <= b[2] && b[1] <= b[3] && b[2] <= b[3]) mono |= 1 << f;
      if (b[3] === 1 - b[0] && b[2] === 1 - b[1]) dual |= 1 << f;
      if ((b[0] ^ b[1] ^ b[2] ^ b[3]) === 0) aff |= 1 << f;
    }
    return { zeroPreserving: t0, onePreserving: t1, monotone: mono, selfDual: dual, affine: aff };
  }

  function postTest() {
    const classes = Object.values(postClasses());
    const base = (1 << 0b1100) | (1 << 0b1010);
    const closure = new Int32Array(65536);
    const memo = new Map();
    closure[0] = closeSet(base);
    let complete = 0, agree = 0;
    for (let mask = 1; mask < 65536; mask++) {
      const low = mask & -mask, f = 31 - Math.clz32(low);
      const prev = closure[mask ^ low], key = prev * 16 + f;
      if (!memo.has(key)) memo.set(key, closeSet(prev | (1 << f)));
      closure[mask] = memo.get(key);
      const isComplete = closure[mask] === 0xffff;
      const post = classes.every((cls) => (mask & ~cls) !== 0);
      if (isComplete === post) agree++;
      if (isComplete) complete++;
    }
    const sole = [];
    for (let f = 0; f < 16; f++) if (closure[1 << f] === 0xffff) sole.push(f);
    return { subsets: 65535, agree, complete, families: new Set(closure).size, sole };
  }

  /* The affine functions of four inputs, as 16-bit truth tables, by the binary Moebius transform. */
  function affineFour() {
    const out = [];
    for (let table = 0; table < 65536; table++) {
      const c = [];
      for (let i = 0; i < 16; i++) c.push((table >> i) & 1);
      for (let step = 1; step < 16; step <<= 1)
        for (let i = 0; i < 16; i++) if (i & step) c[i] ^= c[i ^ step];
      let degree = -1;
      for (let i = 0; i < 16; i++) if (c[i]) degree = Math.max(degree, (i & 1) + ((i >> 1) & 1) + ((i >> 2) & 1) + ((i >> 3) & 1));
      if (degree <= 1) out.push(table);
    }
    return out;
  }
  const weight16 = (t) => { let w = 0; for (let i = 0; i < 16; i++) w += (t >> i) & 1; return w; };

  // ------------------------------------------------------ Apollonian packings
  // other-houses W04.

  const PACKINGS = [[-1, 2, 2, 3], [-2, 3, 6, 7], [-3, 4, 12, 13], [-3, 5, 8, 8],
    [-4, 5, 20, 21], [-4, 8, 9, 9], [-5, 7, 18, 18], [-6, 11, 14, 15]];

  function packingCurvatures(rootQuad, bound) {
    const seen = new Uint8Array(bound + 1);
    for (const c of rootQuad) if (c > 0 && c <= bound) seen[c] = 1;
    const stack = [rootQuad.slice()];
    while (stack.length) {
      const [a, b, c, d] = stack.pop();
      const s = a + b + c + d;
      const na = 2 * (s - a) - a, nb = 2 * (s - b) - b, nc = 2 * (s - c) - c, nd = 2 * (s - d) - d;
      if (a < na && na <= bound) { seen[na] = 1; stack.push([na, b, c, d]); }
      if (b < nb && nb <= bound) { seen[nb] = 1; stack.push([a, nb, c, d]); }
      if (c < nc && nc <= bound) { seen[nc] = 1; stack.push([a, b, nc, d]); }
      if (d < nd && nd <= bound) { seen[nd] = 1; stack.push([a, b, c, nd]); }
    }
    return seen;
  }

  function packingFamilies(rootQuad, bound) {
    const seen = packingCurvatures(rootQuad, bound);
    const residues = new Set(rootQuad.map((c) => ((c % 24) + 24) % 24));
    let present = 0;
    for (let v = 1; v <= bound; v++) if (seen[v]) { present++; residues.add(v % 24); }
    let admissible = 0;
    for (let v = 1; v <= bound; v++) if (residues.has(v % 24)) admissible++;
    const families = {};
    for (const m of [1, 2, 3, 6]) {
      let adm = 0, hit = 0;
      for (let k = 1; m * k * k <= bound; k++) {
        if (!residues.has((m * k * k) % 24)) continue;
        adm++;
        if (seen[m * k * k]) hit++;
      }
      families[m] = { admissible: adm, present: hit };
    }
    return { root: rootQuad, bound, residues: [...residues].sort((x, y) => x - y), admissible, present, absent: admissible - present, families };
  }

  function hexlet() {
    const fixed = [-1, 2, 3], chain = [2, 3];
    const sum = fixed.reduce((a, b) => a + b, 0);
    for (let i = 0; i < 8; i++) chain.push(sum + chain[chain.length - 1] - chain[chain.length - 2]);
    return { fixed, chain: chain.slice(0, 6), closes: chain[6] === chain[0] && chain[7] === chain[1] };
  }

  const api = {
    Q, q, isqrt, sexagesimal, group,
    jupiter, PLIMPTON_SLIPS,
    littleSchroeder, dissections,
    JF_ROWS, JF_BASE, JF_DIVISOR, jingFang, nearestStep,
    LIU_HUI, liuHuiReplay, liuHuiMatches, trueIncrements, lastResolved, liuHuiThirtySix,
    ARYABHATA, ARYABHATA_OFF, cumulativeSines, ruleTable, hayashi,
    wheelVerdict, WHEEL,
    khalil, shenKuo, SHEN_KUO, myriads, shortestAdditionChain,
    sineOfOneDegree, piFixed, madhava, acceleration, sekiRule, halfPerimeters, errorExponent,
    postTest, postClasses, affineFour, weight16, closeSet,
    PACKINGS, packingCurvatures, packingFamilies, hexlet,
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.Exact = api;
})(typeof self !== 'undefined' ? self : this);
