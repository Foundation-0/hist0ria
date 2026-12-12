# Jing Fang's sixty pitches: a table that checks itself

**Exploratory study.** The transcription and its arithmetic are reproducible. The history of the readings is uncertain.

```bash
python3 -I -B excavations/jing-fang-table/verify_jing_fang_table.py --check
python3 -I -B excavations/jing-fang-table/test_verify_jing_fang_table.py
```

The first prints one `PASS JING_FANG_TABLE` line. The second prints nothing. Standard library only, whole numbers and exact fractions, no floating point.

## Labels

| Label | Meaning |
|---|---|
| **Computed** | Recomputed by `verify_jing_fang_table.py` from the transcription in `jing_fang_table.json`. |
| **Source-checked** | Checked in the named text or scan. |
| **Recalled** | From the author's memory. Not checked. |
| **Reading** | An interpretation. Not a result. |

## The source

The Later Han treatise on pitch pipes gives Jing Fang's sixty pitches (1st century BCE). It states the rule (Source-checked): start from 177,147; "multiply by two and divide by three" for a pitch generated downward, "multiply by four and divide by three" for one generated upward; divide by 19,683 for the pipe length in *cun* and the string length in *chi*; "by what is left over, set strong or weak".

Each entry then gives the same quantity three times:

| Column | Example: the 53rd step, Seyu | Form |
|---|---|---|
| Number | 176,776 | a whole number |
| Pipe | 8 *cun* 9 *fen*, small part 8, "slightly strong" | two decimal places and a word for the remainder |
| String | 8 *chi* 9 *cun* and 15,973 | a quotient and a numerator over 19,683 |

All sixty entries come from the Chinese Wikisource transcription. The counts describe that transcription. We compared four entries to printed commentary. A full collation remains open.

## What was found

1. **The table checks itself (Computed).** Ten times the number equals 19,683 times the string's quotient plus its numerator in 53 of 60 entries. The seven that fail are Jiexing, Ligong, Weimao, Bailü, Nanshou, Fenwu and Nanshi. Of 2,728 single-digit changes to the 53 good numbers, the string column catches every one: the two columns write one number in two notations, and a one-character slip in one is never a valid reading in the other.
2. **The pipe digits support two changes (Computed).** Under a floor convention they favor the string values for Jiexing and Ligong. Both also equal the floor of the exact recurrence. A weak mark can signify a value below the displayed digits, so the vote depends on the convention.
3. **The literal readings fail (Computed).** 39 of 60 numbers equal the exact value cut off; 38 equal it rounded. Seventeen of the 53 self-consistent entries are more than half a unit from the exact value, so the table was not made by rounding exact values.
4. **No single remainder convention fits (Computed).** Of 41 declared conventions (the value carried in units of 1/3⁰ to 1/3⁶, remainders cut off, rounded or raised, shown cut off or rounded, and the two exact readings), the best reproduces 45 of 60, counting a match with either column.
5. **A prediction made from one number failed (Computed).** `excavations/transformed-fits`, case F6, found one convention that gives the recalled figure 176,776 and wrote down four further figures it implied, before the source was read. The source confirms 176,776 (Source-checked). Of the four, one is right (132,582), two are wrong (90,817 where 90,816 was predicted; 139,670 or 139,674 where 139,675 was), and one is right in the number column and wrong in the string column. **That candidate is withdrawn.** It is the case the Aletheia domain pack warns about: one number explained by one free choice.
6. **Adjacent steps (Computed).** For 48 of 59 transitions the absolute error is strictly below one unit. Substituting the string values at 20 and 30 gives 52 of 59, with failures at 23, 44, 45, 50, 57, 58 and 59. Substituting 56 and 59 as well gives the same score but failures at 23, 44, 45, 50, 56, 57 and 58.
7. **The remainder words are ordered (Computed).** On the 53 self-consistent entries: no word means no remainder (3 entries); "slightly weak" and "weak" mean the true value is below the stated digits; "slightly strong", "a little strong", "strong", "half strong" and "greatly strong" mean it is above. "Slightly strong" covers 0.06 to 0.12 of the last place in 10 of its 11 entries, "half strong" 0.49 to 0.54, "greatly strong" 0.59 to 0.88. Two entries sit outside their word's range: Qibao (0.54, marked "slightly strong") and Lingyin (0.74 below, marked "weak").
8. **The 53rd step (Computed).** 3⁵³ exceeds 2⁸⁴. The exact 53rd value is 2⁸⁴/3⁴², whole part 176,777; the table has 176,776 in both columns.
9. **Fifty-three equal steps separate the table; twelve do not (Computed).** By whole-number comparison of powers, with no logarithms, the k-th pitch of the chain lands on step 31k mod 53 of an octave cut into 53 equal steps. The first 53 pitches fill all 53 steps once, and pitches 54 to 60 fall on the steps of pitches 1 to 7. With 12 equal steps only 12 of the sixty can be told apart. Of the sixty *transmitted* numbers, 59 land on their step. The one that does not is Jiexing, 119,103, the entry the string and pipe columns already convict; its repaired value 109,103 lands where it should.

## Printed corrections and the four-way tie

[《後漢書注補正》, juan 8, printed p. 108, image 113](https://upload.wikimedia.org/wikipedia/commons/5/5f/NLC416-06jh008859-2059_%E5%BE%8C%E6%BC%A2%E6%9B%B8%E6%B3%A8%E8%A3%9C%E6%AD%A3.pdf#page=113) already proposes both changes supported by the pipe digits. The last column interprets the printed notes. Step numbers start at zero with 黃鐘.

| Step | Name | Number | String implies | Printed proposal |
|---:|---|---:|---:|---:|
| 20 | 解形 | 119103 | 109103 | 109103 |
| 30 | 離宮 | 121819 | 121089 | 121089 |
| 44 | 分積 | 106188 | 106188 | 106187 |
| 58 | 分烏 | 93117 | 93116 | 93116 |

At **step 44** both columns give 106188. The note questions the last digit. A shared error can survive the single-digit check. The commentator may have recomputed the same rule, so these proposals document prior interpretation without providing independent measurements.

**Computed.** Start at 177147. At each edge take a = 2 downward or 4 upward and allow exactly the integers y with `|3y − ax| < 3`. Charge one point for each disagreement with the number and one for each disagreement with the string value. The verifier keeps all cheapest predecessors of each y. Any more expensive prefix ending at y has the same possible continuations and cannot be optimal.

**Four paths tie at 13 disagreements.** Each replaces 20 → 109103, 23 → 129307, 30 → 121089, 57 → 139674 and 58 → 93116. The remaining edits form all four combinations of two choices.

* At 44 choose 106186 or 106187.
* Change either 49 → 111866 or 50 → 149156.

The note at 44 favors the second value and leaves the 49/50 choice open. Doubling either column’s weight preserves the four paths. Scoring the number alone yields 24 paths. This exploratory model assumes correct directions and local rounding. It leaves the source untouched.

## How this meets work elsewhere in the organisation

- **`aletheia`, `studies/multimodal_historical_interposition`** has a zero-log operator for the nearest of N equal steps (`cmp_power`, `exact_nearest_tet_step_z`), and `bayt-al-hikma`'s tracker (`W17-BRIDGE-1`) uses the same idea to compare 53 equal steps with 12 on al-Fārābī's ratios. Run on Jing Fang's sixty transmitted numbers at aletheia `5fd1a24`, that function gives the result in item 9: step 31k mod 53 for 59 of 60, and Jiexing alone off its step (Computed, by hand, once; the verifier here carries its own copy of the comparison so the result does not depend on that file). Two checks that share no code, the table's own string column and a modern equal-step operator, name the same corrupt entry.
- **`bayt-al-hikma` issue 24** plans a markup for lacunae and exact provenance in scientific manuscripts. This table is a small test case: seven places where a transcription disagrees with itself, two of which the text's own redundancy repairs.
- **`cave-expedition`** treats a check as real only if changed inputs fail it (the refusal gate). The string column is that test, written into the table two thousand years ago: 2,728 of 2,728 changed digits are caught.
- **`aletheia`**, domain pack for transmitted sources (pull request 145): a copying slip can be located by a redundant column instead of being fitted, which is a stronger footing than the "one-step neighbourhood" the pack now describes.

## What this does not show

- Where an error entered the transmission. A comparison of four notes leaves the rest of the edition unchecked.
- Why steps 23, 44, 45 and 50 are off while both columns agree. Those look like slips made before the string column was computed; that is a guess.
- Anything about priority. That Jing Fang's 53rd step anticipates the 53-step division later named after Mercator and Holder is widely stated (Recalled) and is not examined here.

## Sources

- Later Han treatise 1, part 1: https://zh.wikisource.org/wiki/後漢書/卷91 (the SHA-256 of the raw text fetched is in `jing_fang_table.json`).

## Files

| File | What it is |
|---|---|
| `jing_fang_table.json` | The sixty entries as transcribed: name, number, what it generates and in which direction, days, pipe digits and remainder word, string figures. |
| `verify_jing_fang_table.py` | The checks. `--check`, `--json`, `--write`. |
| `test_verify_jing_fang_table.py` | Known answers, twelve changed tables that must fail, and the three interpreter modes. |
| `jing_fang_table_certificate.json` | The original results and SHA-256 digests. |

To repeat the run with the organisation's operator, with a clone of `aletheia` beside this repository:

```python
import sys; sys.path.insert(0, "aletheia/studies/multimodal_historical_interposition")
from fractions import Fraction
import verify_multimodal_interposition as team
team.exact_nearest_tet_step_z(Fraction(177147, 119103), 53)   # 30; the chain puts this pitch on step 37
team.exact_nearest_tet_step_z(Fraction(177147, 109103), 53)   # 37
```
