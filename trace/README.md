# Tracing the real board

This folder holds the work of reading the TD720 graphics board (Tandberg part number 965660) from
photos of its two sides: which chip pin is joined to which. The result is shown on the pages
under [The traced board](../docs/traced-board/index.md); this page says how it is made.
The KiCad project in `kicad/` is the high-level drawing made from the firmware. Nothing in this
folder has changed it.

**Next:** the photos and the multimeter tests of the
[measuring plan](../docs/traced-board/measuring-plan.md). Results go into `by-eye.txt`, then
`build`, `kicad_sheets.py` and `pages.py` are run again.

**Status: a draft made by a program. It is NOT CHECKED and it holds errors.** See
[What is wrong with the draft](#what-is-wrong-with-the-draft).

## The photos

Four photos of the board are published on the Norsk Data hardware pages (page "965660 TDV 2200S
Graphics board"). They are not copied into this repository.

| Photo | Board | Side | Size in pixels |
|---|---|---|---|
| nd-965660-1.jpg | version A (Digital Engineering, "Retro-Graphics") | component | 4240 x 2150 |
| nd-965660-2.jpg | version A | solder | 4235 x 2135 |
| nd-965660-3.jpg | version B (Tandberg Data, "TDG 2200S GRAPHICS BOARD 965660 REV L07") | component | 3780 x 1905 |
| nd-965660-4.jpg | version B | solder | 3925 x 1990 |

The work uses version B. Version A is a different layout (its tracks run differently), so its
photos cannot settle a doubt about version B.

## The limit of these photos

The board is 338 mm wide and the photo 3780 pixels, so 1 mm is 10.65 pixels. A thin track is
3 pixels wide and the gap to its neighbour 2.5 pixels. That is the reason the trace is not
complete: every setting that finds more of the faint tracks also joins tracks that lie side by
side. Eight ways of finding more copper were tried (see
[What was tried](#what-was-tried-to-find-more-copper)); by brightness alone, the best one that
makes no false join on the Z80's bus stops at about 110 nets.

Two things get further. One is knowing what the pins are (the pin rules). The other is walking
along one track at a time instead of asking of every pixel whether it is copper. Both are in
[How `build` works](#how-build-works). A sharper picture (a flatbed scan at 1200 dots per inch
gives 47 pixels per mm) would do more still.

## Files

| File | What it is |
|---|---|
| `pcbtrace.py` | the one program; see [Commands](#commands) |
| `board.txt` | every part: number, type as printed, pin count, where its first pad is on the component photo |
| `seeds.json` | the four mounting holes on each photo, to line the two sides up |
| `chips.txt` | pins of each chip type, written by `pcbtrace.py pins` from KiCad's symbol library |
| `chips-by-hand.txt` | pins of the types KiCad does not have, each with its data sheet page |
| `by-eye.txt` | readings made by eye on the enlarged photos, each with what was seen; the build applies them. "bare": the pad has no track on the solder side and the strip leaving it is the bent-over leg, so its solder point is taken out of the solder-side copper ("bare-in" and "bare-out": only on the side towards, or away from, the chip's other pin row, so the pad keeps a real track on its other side). "bare-top": no track ends on this pad on the component side. "apart": these pins are never on one net. "track": the track through this point ends on this pad. "join": these pads are on one track, followed by eye from end to end. "straight": in this box of the photo every track runs straight through (the ink stamp on the solder side) |
| `inferred.txt` | joins that are worked out, not seen, each with its reason and a blank for the multimeter test |
| `sheets.txt` | which part goes on which sheet of the draft drawing |
| `kicad_sheets.py` | writes the draft drawing: a KiCad project made from the nets and the inferred lists |
| `pages.py` | writes the three pages in `docs/traced-board/` from the files here, and with `--svg` the drawings beside them and `docs/TD720-traced-draft.pdf`. A sentence on those pages that says "traced" about named pins is checked against the nets: the program stops if the build no longer gives that join |
| `kicad-draft/` | that project, as last written. Machine output, NOT CHECKED |
| `out/nets-draft.txt` | machine output: the nets found. NOT CHECKED |
| `out/hidden-under-chips.txt` | machine output: every track that goes under a chip, and what was done with it |
| `out/followed.txt` | machine output: every walk along a track, both sides: from, to, length, how it ended |
| `out/under-chip-joins.txt` | machine output: nets taken to be one because a track runs under a chip. Inferred; same layout as `inferred.txt`; the drawing reads it |
| `out/faint-joins.txt` | machine output: nets that run together only at a looser copper setting and that the pin rules do not forbid. Inferred, the weakest kind; same layout as `inferred.txt`; the drawing reads it |
| `out/beep-test.txt` | machine output of `kicad_sheets.py`: every inferred join as pairs of pins to test with a multimeter, strongest reason first, with a blank for the result |
| `out/under-chip-walked.txt` | machine output: every gap between two pins where a track goes in under a chip: paired or not, and for a track that does not come out again the four pins it can end on |

## Commands

All take `--photos <folder with the four photos> --work <a scratch folder>`. Python 3 with OpenCV
and NumPy is needed.

| Command | What it does |
|---|---|
| `register` | lines the solder side up with the component side (1.67 pixels off in the middle case) |
| `rows` | finds the rows of pads |
| `build` | finds the copper at five settings, joins it into nets, writes the files in `out/` (about 18 minutes; with `PCB_ONLY_TIGHT=1` set, the tightest setting alone, 4 minutes) |
| `supply` | writes the +5 V and ground lines of `inferred.txt` from the pin tables |
| `pins --kicad <KiCad symbols folder>` | writes `chips.txt` |
| `check` | lists the nets that cannot be right (the rules of step 6 below), and says for each supply rail how many chips' supply pins are traced to it |
| `look <pin or x,y> <picture file>` | photo and found copper side by side, both sides, for checking by eye |
| `why <pin>` | every hole on that pin's net |
| `walk <top or bot> <picture file> <pin> ...` | walks the tracks that leave those pins and draws the walks over the photo, to check by eye that each stays on its own track |
| `path <pin> <pin>` | the chain of holes and copper that joins two pins: shows where a false join is |
| `under` | runs step 10 again from the state the last `build` saved in the work folder (seconds, not minutes) |

The drawing is written by the second program:

```text
python kicad_sheets.py --kicad <KiCad symbols folder> --out kicad-draft
```

It reads `inferred.txt`, `out/under-chip-joins.txt` and `out/faint-joins.txt`. Each sheet is made
as big as its parts need. A pin is drawn "inferred" when it is not
on the biggest traced part of its net. It prints a line starting with CLASH when one net holds
two different named signals of `inferred.txt`: one of the joins is then wrong.

## How `build` works

1. **Copper.** Each photo is enlarged three times. A pixel is copper when it is brighter than half
   way between the darkest and the brightest green spot within 1.5 mm. Breaks of up to 4 pixels
   along a straight thin track are filled.
2. **Solder side.** Tracks and solder together are the copper; pads that touch the same copper are
   joined.
3. **Component side.** Only green copper counts. The area under each chip is blanked. A track
   belongs to a hole when it points at the hole's middle and comes within 12.5 pixels of it; a
   track that passes a hole runs past at 10 pixels or more. Under a chip leg a narrow column
   straight out from the pad is searched too.
4. **Under chips.** Tracks on the component side run up and down between the pins of the chips,
   one or two per gap. Under a narrow chip (7.5 mm between its rows) the tracks that go in between
   two pins on one side are taken to come out between the same two pins on the other side, in the
   same left to right order. A track in line with a via under the chip is joined to that via.
   Both are inferred, not seen, and are written to `out/hidden-under-chips.txt`. Under a wide chip
   (15 mm between its rows) nothing is joined: there a track has room to turn, and at EPROM socket
   U53 the tracks from Z80 pins 13, 14 and 15 can be seen to go in one and a half pin steps to the
   right of the pads they must end at.
5. **Nets.** Every solder point on the solder side is taken as a hole through the board.
6. **Five settings and the pin rules.** Steps 1 to 5 are run five times, from a tight setting
   (little copper found, nothing joined that is not) to a loose one (faint tracks found, and
   neighbours joined too). The tightest run is the base, and only it and the walks of step 7
   make traced nets. A join that only a looser run makes is kept apart, as inferred, in
   `out/faint-joins.txt`, and only when the net it gives is possible. It is judged last, with
   the signals of `inferred.txt` and the under-chip joins of step 10 already in place, so that
   the three kinds of inferred join cannot add up to a net that breaks a rule. A net is
   possible when it keeps all of these:
   - at most one driving output on a net;
   - never two named signals of `inferred.txt` on one net (D0 with D4, +5 V with ground);
   - no output, three-state or two-way pin on a supply net;
   - never two numbered pins of one family of one chip on one net (two address pins of a memory
     chip, two data inputs of a register). The enable pins of a 74LS138 are left out of this;
   - never a plain output with a three-state or two-way pin (a bus line): a plain output always
     drives, so the two would fight;
   - never the output of a gate with an input of the same gate. Two inputs of one gate together
     are allowed (that makes an inverter);
   - never the clock pin of a flip-flop or register with another pin of that same flip-flop;
   - never two pins of one resistor pack;
   - never two pins that a reading in `by-eye.txt` says are apart.

   Which pins make up one gate or one flip-flop is the fourth column of `chips.txt`, from
   KiCad's symbols.

   What each pin is comes from `chips.txt` and `chips-by-hand.txt`. The rules know nothing
   about plain holes, connector pins and single resistors, which is why a join that only they
   judge is not taken as traced.
7. **Walking the tracks.** The copper of step 1 asks of every pixel "is this copper?" and takes
   touching pixels as one track, so two tracks side by side run together, or a thin one falls
   apart. The walk takes one track at a time: from the point where it leaves a hole, step by
   step onto the brightest point ahead, kept on the middle of the track, until it meets solder.
   Both photos are walked. A join is taken when
   - the walk ends on the solder of another hole (named from the blob of solder it ran into);
   - walking back from 12 steps out leads to the hole it started from (a jump onto a track that
     only passes the pad fails this);
   - a walk shorter than 25 pixels, between two pads side by side, is matched by a walk coming
     back (two solder points 13 pixels apart glow into each other);
   - the net it gives passes the pin rules of step 6.

   On the way a walk stops if it turns more than 100 degrees within 24 steps (no track does);
   goes straight on while it is in the dark, and crosses a dark break of up to 20 pixels when
   the track is there again in line; and, when it meets solder, looks straight ahead: if the
   track is there again beyond the solder point, it passes that point and goes on.
   A walk does not take a small pale patch of track for solder (a blob under 40 pixels with no
   hole in it), and does not look past solder over bare board: both made a walk jump 17 pixels
   over a bend onto the next track, below U52 pin 4.
   On the component side a chip pin hides its own solder point, and between two chip rows three
   kinds of track lie side by side: the pad's own, in the pin's column, and one or two that only
   pass the pad on their way in under the chip, 10 pixels and more to the side. The hole positions
   are up to 4 pixels off on this photo, so the true column of each chip row is measured first,
   from the small blob of solder on the outer side of each leg (the middle value of the row moves
   the whole row). A walk starts at a chip pin, and ends on one, only within 5 pixels of that
   column; the wide shoulder of a leg names no pin. A hole under a chip body is not seen on this
   side at all (the white label of an EPROM counted as solder and joined the hole under it to the
   pin beside it).
   Two solder points joined by a stub too short to walk (2 to 12 pixels of green copper between
   the two blobs) are joined as a "short link". Dull grey solder counts as such a stub only
   between a chip pin and a hole in that pin's column on the component side (seen at U5 pin 10).
   An inspector's ink stamp lies over about twenty tracks on the solder side; two "straight"
   readings in `by-eye.txt` carry the walks through it.
8. **The supply.** On the solder side two wide rails run across under each row of chips, in
   between the two pin rows: +5 V and ground. A rail has a hole under the chip in the column of
   the chip's supply pin; the short track from the hole to the pin is on the component side,
   under the chip. The rails are found on their own (copper 10 pixels wide or more). A hole on a
   rail, under a chip, in the column of that chip's ground pin says "this rail is ground"; the
   same for +5 V. Holes that lie at one height with wide copper between them are on one rail.
   Where the holes of a rail agree, each supply pin is joined to its hole, and a hole in another
   column is joined to the pin of that column when only one of the two can be an input (a pin
   tied to +5 V or ground). All of that is inferred and written to
   `out/hidden-under-chips.txt`, with the holes that could not be settled marked OPEN.
   Some +5 V pins are fed another way: a wide track on the solder side straight to the pad
   (seen at U20 pin 14 and U55 pin 16).
9. **A pad takes a track only when the track ends in line with it** (component side). A track
   that comes down in line with a pad and then steps aside to go in under the chip beside it is
   not joined (seen between memory chips U43 and U49).
10. **Tracks between pins.** Many lines run under a whole column of chips and have no hole in
    sight at either end, so no walk from a hole finds them. Every chip row is searched for
    tracks between each two neighbouring pins, on a line 12 pixels out from the row, and each
    one is walked away from the chip: to a hole, to a chip pin, or to the next chip's row, where
    it is matched to the track found there. Under a chip with its rows 0.3 inch apart a track
    that goes in between two pins is paired with the one between the same two pins on the other
    row, when both rows show the same number and no hole lies under the chip in that gap. The
    pairs are INFERRED: they are not put into `out/nets-draft.txt` but into
    `out/under-chip-joins.txt`, and a joined group that would break a pin rule is dropped. A
    track that goes in and does not come out ends under the chip; `out/under-chip-walked.txt`
    lists the four pins it can end on. When the pin rules forbid three of the four, the fourth
    is taken, also INFERRED (reason B8 in `inferred.txt`). All holes of one traced net count as
    one group in this step, so a net reached by two tracks under chips is judged once, whole.

Two things the next reader needs to know:

- The component photo is taken from above the middle of the board, so the tops of the chip legs
  lean away from the middle, by up to half a pin step (13 pixels) at the Z80. The holes are where
  the program puts them; the legs in the photo are beside them.
- A via 1.5 mm from a pad is not joined to it (seen at the via below Z80 pin 11).

## What the draft holds

What `build` gives as the program stands:

- 69 chips, 1168 chip pads; connectors J1, J2, J4, J5, resistor packs RP1 to RP6, 13 resistors,
  57 capacitors, Q1 and 23 strap pads.
- 204 nets with two or more pins. 895 chip pins stand alone in the traced nets.
- The walks: 3573 on the solder side, of which 1597 reach a hole with the start confirmed
  (825 joins added, 29 refused by the pin rules, 10 left out because one hole was joined to two
  neighbouring pads); 1740 on the component side, 334 reach a hole (152 joins added, 17
  refused). 34 joins are readings in `by-eye.txt`.
- The looser settings: 159 joins kept apart as inferred, in 72 groups; 142 refused.
- Tracks between pins (step 10): 676 found, 374 followed to a hole, a pin or another such
  track, 87 pairs under chips; 9 nets joined that way, 2 groups dropped by the pin rules.
  35 tracks go in and do not come out; 6 of them are settled by ruling out three pins of
  four, the rest are listed with the pins they can end on.
- No net breaks a pin rule. 5 nets hold pins side by side on one chip; in all five a pin is tied
  to the chip's own +5 V pin beside it.
- The draft drawing: 12 sheets, 1264 pins drawn (chips, connectors and resistor packs), 298 with
  a traced net, 414 more with an inferred one. Of the 1168 chip pins alone, 270 are traced, 398
  inferred and 500 have no net. KiCad's rules check on it lists the pins with no net (they are meant to show) and finds
  no output joined to another output and no output on a bus line.
- Supply: 68 supply pins are joined to a rail hole under their chip, 2 other pins are tied to
  ground that way, 39 rail holes are open. The ground pins of 41 chips and the +5 V pins of 22
  are on a net with another chip's. No supply pin is on the other rail. The rails are still in
  pieces in the trace, so one net for all of ground cannot be shown yet.

The Z80's address lines do not go straight to the EPROM sockets below it on either visible side:
on the solder side they run 1300 pixels to the right, to holes near U38 and U42. The lines to
the EPROMs are taken to run under the Z80 (they are in `inferred.txt`).

## What is wrong with the draft

Each of these is open. None is worked around.

1. **A net that passes the pin rules can still be wrong.** Two inputs joined by mistake break no
   rule. Only a few nets have been checked by eye.
2. **Bent-over chip legs join pads to the track that passes the pin row** (solder side, in the
   copper of step 1). A leg shows as a bright strip 2 to 3 pixels wide from the solder point.
   Seen at U17: pins 1 to 6 are on one net that way. Held off pad by pad with "bare" readings;
   the walks of step 7 are not caught by a leg that stops short of the track (seen at U50).
3. **Many pads show the walker no track.** 895 chip pins stand alone in the traced nets. Where the program finds
   no place a track leaves a pad, nothing is walked from it. Many of these pads have no track in
   sight on either side: theirs comes to the pad from under the chip.
4. **A short stub is walked from one end only, and then dropped.** A walk shorter than 25
   pixels counts only when a walk comes back from the other end, because the glow between two
   solder points gives short false walks. A pale stub between a chip pin and the hole beside
   it is real and fails the same test: 99 walks were dropped that way. 56 were read by eye;
   the 33 real ones are in `by-eye.txt` (most are a broad strip of copper between a capacitor
   pad and the hole beside it, or between two holes). Neither the length nor
   a "lies on something at every step" test told the real from the false.
5. **A track that comes to a chip pad from the side is no longer joined on the component
   side** (the price of the pin-column rule of step 7). How many true joins that costs is not
   counted.
6. **In the tightest bundles of tracks a walk can still change track.** The walks from Z80 pins
   33 to 37 were drawn and looked at; other bundles were not.
7. **272 tracks are lost under chips.** Under a wide chip, or where the number of tracks going in
   on the two sides of a narrow chip differs, a track ends at a pad from the inside. No photo
   shows that.
8. **The under-chip rules are not proved.**
9. **Pin 1 of each chip is taken to be bottom left** (the printing on the chips reads upright).
   Shown true only for U47 and U53, by the six bus lines.
10. **Parts not in `board.txt`:** the repair on U69, R6, R7, R14, a chip position U51 (not found
   on the photo), pads 4 to 7 of J1, six pins of J5. Listed at the end of `board.txt`.
11. **Connector and resistor pack pads are numbered by position**, not by pin number.
12. **Three chips have no readable print on the version B photo** (U10, U20, U32). The table gives
   the type printed on the version A board in the same place, in brackets.
13. **The version B board has a repair:** resistors soldered on top of U69. What they join is not
   read yet.
14. **The draft drawing has no supply symbols**, and only six of its twelve sheets are grouped by
    what the chips do. The other chips are grouped by where they sit on the board: what they do
    is not known from the trace yet.

## What was tried to find more copper

All measured against the same two tests (the Z80 bus lines, and `check`).

| Tried | Result |
|---|---|
| a lower brightness level (40 %, 33 % of the way from dark to bright) | one net of 500 to 900 pins |
| filling breaks in every direction | neighbouring pads joined |
| filling breaks only along straight thin tracks, 4 pixels | kept: a few more nets, no new false join |
| the same, 7 pixels and more | Z80 data pins joined |
| stretching every track end by 5 pixels | slanting tracks grew fat and joined; wide tracks grew sideways |
| "anything that stands out 10 steps from its surroundings" for faint tracks | more nets, and neighbouring Z80 pins joined |
| ridge strength (how sharply the brightness falls off across a track) with a start level and a carry-on level | at low levels the board's grain joins everything; at high levels less is found than by brightness |
| using the half-way test at lower contrast (35, 25 in place of 50 steps) | more nets, and the EPROM address pins joined to each other |
| solder side: dropping bright copper that is not green and narrower than 5 pixels (the legs) | the end of a real track at a solder point looks the same: 192 pins traced where 384 were; keeping 3 pixels round the solder point gave 319, with U17 still joined |
| solder side: tracks only, and a track counts for a hole only when it points at it (as on the component side) | 86 nets where 165 were; the rails no longer held together |
| finding the supply rails as "brighter than the board around it", and growing them 2.5 pixels to reach the solder points | both joined +5 V to ground: at the supply plug J1 and under U48, where the two rails run 3 pixels apart |
| solder side: dropping copper thinner than 1.67 pixels | thin tracks broke: 32 fewer pins traced; 1 pixel is used |
| evening out the contrast over the board first | many more nets, and many false joins; kept as the two loosest of the five settings, where the pin rules sort its joins |
| walking one track at a time along its bright middle line (step 7) | kept: 530 chip pins traced where 340 were, with no more nets holding side-by-side pins than before |
| the walk: also asking for a ridge under every step | walks were lost at sharp corners, where a walk cuts the corner for a few steps |
| the walk: two solder points in one blob of solder are joined | nearly nothing gained, and under an EPROM the paper label was the "blob"; kept only for holes in sight |
| the walk: dull grey solder between two blobs counts as a stub, on both sides | nets with side-by-side pins doubled (18 to 36): bent-over legs on the solder side are dull grey too; kept only for a chip pin and a hole in its column on the component side |
| the walk, component side: a chip pin is named by the solder blob the walk ran into | tracks passing a pad on their way under the chip were named as that pad; 558 pins "traced", with false joins (a latch output on its own input). With the measured pin column: 481, and KiCad's check finds no output on an output |
| the walk: two holes that are not pads, with less than 4 pixels between their solder, joined as one blob | two address lines of the memory joined (A1 with A6): side by side the rims run together in the photo; such a pair is no longer joined |
| taking the joins of the looser settings as traced when the pin rules allow them | 469 chip pins "traced" against 312 without them, with six pins of one resistor pack on one net and 17 nets holding side-by-side pins against 9. Kept apart as inferred |
| judging each kind of inferred join alone against the pin rules | together they put the display chip's address output on an inverter output, then on the Z80's address line. All kinds are judged as one |
| the walk: a hole joined to two neighbouring pins of one part by two walks | a walk from one pad crosses to the track of the pad beside it (U7 pins 11 and 12, U9 pins 9 and 10, two data pins of the Z80). The pair confirmed from both ends is kept; with neither confirmed, neither is taken. At U13 that dropped a true join with a false one; the true one is read by eye |

## Inferred joins and the beep test

A board can be tested with a multimeter when the trace has gone as far as the photos allow. So
every join that is worked out and not seen is kept in `inferred.txt`: the signal, the pins, why they are taken to be joined,
and a blank for the test result. On the drawing such a pin carries the word "inferred" beside its
label until it is tested. The list holds the Z80's data and address lines to the two EPROM sockets
(22 signals), the two supply rails, and the shared address and control lines of the two memory
arrays (pairs U43 and U49, U44 and U50; pair U16 and U25), the port decoder's third select line,
four wiring patterns completed (the link register pair, a buffer pair, a latch pair, the input
port U60) and three
refresh address lines into the address choosers of the picture memory so far. Each reason,
B1 to B11, is explained at the top of `inferred.txt`. The build adds two lists of its own in the same
layout: `out/under-chip-joins.txt` and `out/faint-joins.txt`. `out/beep-test.txt` turns all three
into pairs of pins to test: 418 pairs as the lists stand, more than half of them from the faint
joins. The [measuring plan](../docs/traced-board/measuring-plan.md) shows the same tests as
tables, with the pin names. A measured result is entered in `by-eye.txt` as a `join` or an
`apart` line; the build then takes it as traced.

## What comes next

1. The photos and tests of the [measuring plan](../docs/traced-board/measuring-plan.md): first
   the twelve tests that decide how the rest is read, then the inferred joins, then the pins
   with no net.
2. With sharper photos: run `register`, `rows` and `build` on them. `board.txt` holds pad
   positions in pixels of the present component photo and has to be measured again.
3. Go through the traced nets one by one against the photos.
4. When the joins are tested: group the rest of the sheets by what the chips do, add the supply,
   and take the tested parts into the KiCad project in `kicad/`.