/* check.js
   Compares what the site computes (exact.js) with the committed certificates of the studies.
   Run from the repository root:  node docs/check.js
   Prints one PASS line, or the first failure. Node standard library only. */
'use strict';
const fs = require('fs');
const path = require('path');
const E = require('./exact.js');

const rootDir = path.join(__dirname, '..');
const read = (p) => JSON.parse(fs.readFileSync(path.join(rootDir, p), 'utf8'));
const cert = (study, name) => read(`excavations/${study}/${name}_certificate.json`).payload;

let checks = 0;
function same(actual, expected, label) {
  const a = JSON.stringify(actual, (_, v) => (typeof v === 'bigint' ? v.toString() : v));
  const b = JSON.stringify(expected, (_, v) => (typeof v === 'bigint' ? v.toString() : v));
  if (a !== b) {
    console.error(`FAIL ${label}\n  site:        ${a}\n  certificate: ${b}`);
    process.exit(1);
  }
  checks++;
}

const houses = cert('other-houses', 'other_houses').witnesses;
const fits = cert('transformed-fits', 'transformed_fits').cases;
const wall = cert('polygon-wall', 'polygon_wall');
const jf = cert('jing-fang-table', 'jing_fang_table');
const ops = cert('exact-operators', 'exact_operators');

// Babylon
{
  const j = E.jupiter();
  same(E.sexagesimal(j.total, 1), [10, 45], 'Jupiter displacement 10;45');
  same(j.exactTime, fits.F7_jupiter_crossing_time.exact_time_whole_part_and_six_places, 'Jupiter exact crossing time');
  same(j.exactTime.slice(0, 6), houses.W08_babylon_merton_oresme.half_distance_time_days_sexagesimal, 'Jupiter time, first study');
  same(j.fromCut(5).time.slice(0, 5), fits.F7_jupiter_crossing_time.time_from_cut_velocity, 'Jupiter time from the cut velocity');
  same(j.fromCut(5).velocity, [0, 10, 49, 20, 44, 58], 'Jupiter crossing velocity cut at five places');
  const others = [1, 2, 3, 4, 6, 7, 8, 9, 10, 11].filter((p) => j.fromCut(p).time.slice(0, 5).join() === '28,15,42,0,48');
  same(others.length, fits.F7_jupiter_crossing_time.other_cut_places_giving_the_printed_digits, 'no other cut gives the printed digits');
}

// Hipparchus
{
  const w = houses.W01_hipparchus_schroeder;
  const s = E.littleSchroeder(11);
  same(s.slice(1, 12).map(Number), w.little_schroeder_1_to_11, 'little Schroeder numbers');
  same(Number(s[10]), w.bracketings_of_10_letters, 'Hipparchus 103,049');
  same(String((s[10] + s[11]) / 2n), w.second_number_computed, 'second number 310,954');
  for (let sides = 4; sides <= 8; sides++) same(BigInt(E.dissections(sides).length), s[sides - 1], `dissections of the ${sides}-gon`);
}

// Jing Fang
{
  const table = read('excavations/jing-fang-table/jing_fang_table.json');
  const by = Object.fromEntries(table.rows.map((r) => [r.name, r]));
  const order = [];
  for (let cur = '黃鐘'; cur && by[cur] && !order.includes(by[cur]); cur = by[cur].generates) order.push(by[cur]);
  same(E.JF_ROWS, order.map((r) => [r.name, r.number, r.direction === 'up' ? 1 : 0, r.string, r.pipe, r.pipe_mark]), 'embedded pitch table equals the transcription');
  const j = E.jingFang();
  same(j.agreeCount, jf.string_column_agrees, 'string column agrees in 53');
  same(j.rows.filter((_, k) => !j.agree[k]).map((r) => r[0]), jf.string_column_disagrees_at, 'the seven that disagree');
  same([j.changes, j.caught], [jf.single_digit_changes_tried, jf.single_digit_changes_caught], 'single-digit changes caught');
  same(j.stepsExact, Array.from({ length: 60 }, (_, k) => (31 * k) % 53), 'k-th pitch on step 31k mod 53');
  same(j.offStep.map((k) => j.rows[k][0]), jf.equal_steps.transmitted_numbers_off_their_step, 'only Jiexing leaves its step');
  same(j.twelve, jf.equal_steps.distinct_steps_with_12, 'twelve steps tell twelve apart');
  same([j.numbers[53], Number(j.exactFloor53)], [jf.step_53.number, jf.step_53.exact_cut_off], 'the 53rd step');
  same([j.cutOffMatches, j.roundedMatches], [jf.equal_to_exact_cut_off, jf.equal_to_exact_rounded], 'literal readings');
  same(3n ** 53n > 2n ** 84n, true, '3^53 exceeds 2^84');
  for (const [step, p] of Object.entries(jf.prediction_from_one_number)) same([j.numbers[step], j.implied[step]], [p.number, p.string_implied], `prediction at step ${step}`);
}

// Liu Hui and the wall
{
  const r = fits.F1_liu_hui_added_term.replay_of_his_working_figures;
  let all = 0;
  for (let places = 0; places <= 5; places++) for (const mode of ['floor', 'nearest']) if (E.liuHuiMatches(places, mode).every((m) => m.match)) all++;
  same(all, r.conventions_reproducing_all_seven, 'one convention reproduces all seven figures');
  same(E.liuHuiMatches(1, 'floor').every((m) => m.match), true, 'the working convention');
  same(Number(E.LIU_HUI.sides[12]), r.his_12_gon_squared_side, 'his 12-gon figure');
  same(Number(E.LIU_HUI.trueSide12CutOff), r.true_12_gon_squared_side_cut_off, 'true 12-gon figure');
  const rows = E.liuHuiReplay(E.LIU_HUI.radius, 1, 'floor', 10);
  const inc = Object.fromEntries(rows.map((x) => [x.n, Number(x.increment)]));
  same([768, 1536, 3072, 6144].map((n) => inc[n]), [768, 1536, 3072, 6144].map((n) => wall.liu_hui.increments_hu2[n]), 'increments at the wall');
  same(E.lastResolved(10n ** 6n), wall.liu_hui.last_resolved_polygon, 'Liu Hui wall at the 3072-gon');
  same(E.lastResolved(5n * 10n ** 7n), wall.zu_chongzhi.last_resolved_polygon, 'Zu Chongzhi wall at the 24576-gon');
  same(E.lastResolved(2n ** 53n), wall.last_resolved_polygon_by_radius['2^53'], 'wall for a radius of 2^53');
  const t = E.liuHuiThirtySix();
  same([String(t.diff), String(t.third), String(t.back)], ['21/125', '7/125', '36/625'], 'the 36 is the rounded result written back');
  same(String(t.hundredths), fits.F1_liu_hui_added_term.transformation_a.rounded_to_hundredths, '314.16');
}

// Aryabhata
{
  const w = houses.W14_aryabhata_sine_rule;
  const literal = E.ruleTable(225);
  same(literal.filter((v, i) => v === E.ARYABHATA[i]).length, w.entries_matching_table, 'divisor 225 matches seven');
  let best = 99;
  for (let twice = 400; twice <= 520; twice++) {
    const miss = E.ruleTable(E.q(twice, 2)).filter((v, i) => v !== E.ARYABHATA[i]).length;
    best = Math.min(best, miss);
  }
  same(best, w.best_single_divisor_in_200_to_260.entries_not_matching, 'best half-integer divisor misses 14');
  const witness = E.ruleTable(E.q(1166, 5)).map((v, i) => (v !== E.ARYABHATA[i] ? i + 1 : 0)).filter(Boolean);
  same(witness, [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15], 'divisor 1166/5 misses entries 5 to 15');
  const h = E.hayashi();
  same([h.before[7], h.before[23], h.adjustedIndex], [1720, 3439, 6], 'Hayashi anchors');
  same(h.after, E.ARYABHATA, 'Hayashi reproduces 24 of 24');
  // The five off-by-one entries, against floating point (the study certifies them with intervals).
  const off = E.ARYABHATA.map((v, i) => v - Math.round(3438 * Math.sin(((i + 1) * 3.75 * Math.PI) / 180)));
  same(off, E.ARYABHATA_OFF, 'five entries off by one');
}

// Dignaga
{
  const verdicts = {};
  for (let c = 1; c <= 9; c++) verdicts[c] = { sound: 'valid', contradictory: 'contradictory', unsettled: 'inconclusive' }[E.wheelVerdict(c)];
  same(verdicts, houses.W06_dignaga_hetucakra.cell_verdicts, 'wheel of reasons');
}

// al-Khalil and Shen Kuo
{
  const k = E.khalil();
  same(k.terms.map(Number), houses.W11_khalil_root_space.arrangements_of_2_3_4_5_letters_from_28, 'al-Khalil terms');
  same(Number(k.total), houses.W11_khalil_root_space.total, 'al-Khalil total');
  const s = E.shenKuo(), f = fits.F3_shen_kuo_go_count;
  same(s.myriads, f.main_text_count_of_myriads, 'ten thousand written 43 times');
  same(s.digits, houses.W09_shen_kuo_go['decimal_digits_of_3^361'], '173 digits');
  same(s.figures.filter((x) => x.match).length, f.figures_exact, 'four exact figures');
  same([s.fewest, s.procedure, s.procedure.length - 1], [f.quick_procedure.fewest_possible_for_19, f.quick_procedure.exponents_reached, f.quick_procedure.multiplications], 'six multiplications');
  const row = s.figures.find((x) => x.points === 19);
  same([Number(row.exact), Number(row.text), row.difference], [f.row_of_19.exact, f.row_of_19.transmitted, 10n ** 8n], 'the dropped character');
  same(String(s.figures.find((x) => x.points === 36).exact), f.board_of_36_points.exact, '36 points');
}

// al-Kashi, Madhava, Seki
{
  const k = E.sineOfOneDegree(6, 60);
  // This certificate value is too long for a JavaScript number, so it is read as text.
  const raw = fs.readFileSync(path.join(rootDir, 'excavations/exact-operators/exact_operators_certificate.json'), 'utf8');
  const floor20 = /"sin_1_deg_times_10_pow_20_floor":\s*(\d+)/.exec(raw)[1];
  same(k.steps[6].slice(2, 22), floor20.padStart(20, '0'), 'sine of one degree after six steps');
  const s60 = E.sexagesimal(E.q(BigInt(k.steps[6].replace('.', '')), 10n ** 60n), 10);
  same(s60.slice(1), ops.chord.sin_1_deg_base_60_truncated, 'sine of one degree in base sixty');
  same(String(E.madhava(3).quarterCircle[2]), '161/205', 'third correction gives 161/205');
  const a = E.acceleration(), w = houses.W05_liu_hui_seki_acceleration;
  same(a.seki.rawError, w['error_2^17_gon'][0], 'error of the 2^17-gon');
  same(a.seki.ruleError, w['error_seki_rule_on_2^15_2^16_2^17'][0], "error of Seki's rule");
  same(a.kashi.rawError, w['error_3x2^28_gon'][0], 'error of the 3x2^28-gon');
  same(a.kashi.ruleError, w['error_seki_rule_on_3x2^26_27_28'][0], "error of Seki's rule on al-Kashi's polygons");
}

// Post
{
  const w = houses.W07_peirce_post_connectives;
  const p = E.postTest();
  same([p.subsets, p.agree, p.complete, p.families], [w.subsets_of_binary_connectives_checked, 65535, w.functionally_complete_subsets, w.distinct_closed_sets_of_binary_functions], "Post's test");
  same(p.sole, [0b0001, 0b0111], 'NOR and NAND alone');
  const aff = E.affineFour();
  const weights = {};
  aff.forEach((t) => { const k = E.weight16(t); weights[k] = (weights[k] || 0) + 1; });
  same([aff.length, weights], [w.affine_functions_of_4_variables, w.affine_weight_distribution], '32 affine functions');
}

// Apollonian packings and the hexlet
{
  const w = houses.W04_descartes_soddy_gosset;
  for (const p of w.packings) {
    const mine = E.packingFamilies(p.root, w.curvature_bound);
    same([mine.residues, mine.admissible, mine.present], [p.residues_mod_24, p.admissible_integers, p.present], `packing ${p.root}`);
    for (const m of [1, 2, 3, 6]) same(mine.families[m], p.family_m_times_square[m], `packing ${p.root}, family ${m}n^2`);
  }
  same(E.hexlet().chain, w.integer_hexlet.chain, 'integer hexlet');
}

console.log(`PASS SITE_FIGURES ${checks} comparisons with the committed certificates`);
