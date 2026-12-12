# Old records that are data

Long series kept by people who did not know what we would use them for. Each is a measurement no modern instrument can repeat, because the events are gone.

**Everything on this page is recalled from the author model's own knowledge and has not been checked, except the lines marked "source-checked", which point to the excavation that holds the source.** Confidence marks as in the other atlas pages: **(H)**, **(M)**, **(L)**.

| Record | Span | What it has already yielded | Feeds |
|---|---|---|---|
| **Babylonian astronomical diaries** | about 652 to 61 BCE | Nightly sky, weather, river level and the prices of six goods, month by month: the longest continuous scientific record of antiquity, and its longest price series. (H) | `astr0` |
| **Eclipse reports** from Babylon, China, Greece and the Arab world | 720 BCE on | The day is lengthening by about 1.8 milliseconds a century. Source-checked: [other-houses](../excavations/other-houses/REPORT.md). | `astr0` |
| **Chinese "guest stars"** | from about 200 BCE | The supernovae of 185, 1006, 1054 and 1181. The remnant of 1181 was identified only in 2021. Comet Halley at every return since 240 BCE. (H) | `astr0`, `plate-novae` |
| **Korean court records** | 1392 to 1910 | The nova of 11 March 1437, recovered in 2017 with Harvard plates. Source-checked: other-houses. | `plate-novae` |
| **Naked-eye sunspot and aurora reports**, China, Korea, Japan | 28 BCE on | Solar activity before the telescope, including the quiet of the late 1600s. (H) | `astr0` |
| **Tree rings with carbon-14 spikes** | 774 to 775 and 993 to 994 | Two bursts of radiation from the Sun (Miyake, 2012). The second dated Norse timber in Newfoundland to exactly 1021. (H) | `astr0` |
| **The Roda Nilometer**, Cairo | 622 to 1922, with gaps | Yearly low and high water. Hurst's study of it (1951) gave the first measure of long memory in a natural series. (H) | `fractals`, `cosmic-denoising` |
| **Kyoto cherry-blossom dates** | 812 on | Spring temperature for twelve centuries, from court diaries. (H) | `ground0` |
| **Seoul rain-gauge readings** | 1770s on | Among the longest instrumental rainfall series. (M) | `ground0` |
| **Japanese reports of a tsunami with no earthquake** | January 1700 | Dated the last great Cascadia earthquake to the evening of 26 January 1700, to within hours, from the far side of the Pacific (Satake and colleagues, 1996). (H) | `ground0` |
| **Chinese earthquake catalogue** | 780 BCE on | Twenty-eight centuries of dated shocks in one region. (M) | `ground0`, next to `wwssn-microseisms` |
| **Ships' logs** | 1600s to 1800s | Compass readings that map how the Earth's magnetic field has drifted for four centuries (Jackson, Jonkers and Walker, 2000). (H) | `ground0` |
| **Descriptions of how dark the eclipsed Moon looked**, medieval Europe and East Asia | 1100 to 1300 | Dates of volcanic eruptions that left no other written trace (Guillet and colleagues, 2023). (M) | `ground0` |
| **The Dunhuang star chart** | about 700 | The oldest complete star atlas: over 1,300 stars, positions good to a few degrees, drawn on a projection close to Mercator's nine centuries before Mercator. (M) | `astr0` |
| **Ulugh Beg's and Tycho's catalogues** | 1437 and 1598 | Positions before the telescope, usable for slow changes over six centuries. (H) | `astr0` |
| **The Almagest star catalogue** | 2nd century | A long dispute over whether Ptolemy observed it or shifted Hipparchus's positions. The evidence is in the last digits: the spread of the fractions of a degree. (H) | this repository: the method of [transformed-fits](../excavations/transformed-fits/REPORT.md), on a catalogue |
| **Harvard plates** | 1885 to 1992 | Already in `plate-novae`, `plate-eclipses`, `lost-eclipses`. | `astr0` |

## The common method

Three things recur in every case above.

1. **The record was made for another purpose.** Its makers could not have bent it toward our question. That is what makes it a held-out set.
2. **The low-order detail carries the provenance.** The fractions in the Almagest, the last digits of Liu Hui's working figures, the rounding of Āryabhaṭa's table: the part of a number that its author cared least about is the part that shows how it was made.
3. **Two unrelated records are needed to date one event.** Japanese tide notes and American tree rings; Korean annals and Harvard plates. Aletheia calls this a second instrument.
