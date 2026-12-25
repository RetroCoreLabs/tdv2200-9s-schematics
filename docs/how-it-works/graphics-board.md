# The graphics board

The TD720 is a small computer of its own. A Z80 processor runs the firmware from two ROMs, keeps
its working data in 8 KB of RAM, and draws into a picture memory. A display chip and a light pen
sit on the same board.

![Inside the graphics board: the Z80, ROM U61, ROM U53, work RAM and the mailboxes on one board bus; below it the picture memory with four banks, the display chip and the light pen.](../images/graphics-board.svg)

*All parts share one bus. The dashed lines are paths that no source shows.*

## The parts

- **Z80 processor.** Both ROMs hold Z80 code, and the RetroCore emulator runs them on a Z80.
- **Firmware ROMs U61 and U53**, 8 KB each. U61 holds the text
  "TD720 FW067 V1.4 (C) Copyright Digital Engineering, Inc. 1984". The Z80 starts in U61.
- **Work RAM**, 8 KB. The firmware clears it at start and keeps its stack at the top.
- **Picture memory**, four banks of 8 KB. The Z80 sees one bank at a time through a window.
  See [The picture memory](picture-memory.md).
- **Display chip**, a 6845 type, at ports E0 and E1. At start the firmware loads it from a table
  at 0E55: 24 characters shown in a line of 31, 85 rows shown out of 100, 4 scan lines a row.
- **Light pen**, read through port 20 (tip switch, and "the pen saw the beam") and port 60. The
  firmware then reads the display chip's light pen registers and works out the dot. It reads twice
  and reports only when both readings agree.
- **Mailboxes** to the main board, at ports 20 and 40. See [How the boards talk](link.md).

## The memory map

![Graphics board memory map: 0000-1FFF ROM U61, 2000-3FFF ROM U53, 4000-BFFF not used, C000-DFFF picture window over four banks, E000-FFFF work RAM.](../images/memory-map.svg)

*The Z80 can address 64 KB. The firmware uses only the top and bottom 16 KB.*

The firmware never reads or writes 4000-BFFF. The RetroCore emulator counts every access there,
and its tests keep the count at zero.

## The ports

| Port | What the firmware does with it |
|---|---|
| 00 (write) | Control latch. Bits 0 and 1 choose the picture bank. Bits 3 to 7 are set too, but what they drive is **not known** |
| 20 (read) | Status: mailbox bits 5 and 6, light pen bits 2, 3 and 4 |
| 40 (read and write) | Mailbox data byte |
| 60 (read) | Light pen position inside a character. What its bits mean was worked out backwards from the firmware's arithmetic, not read from hardware |
| C0 (write) | Written at one place in the firmware (0DAD); what it does is **not known** |
| E0, E1 | Display chip: register number, then its value |

The address of every port use is on the sheet [I/O ports](../sheets/td720_io_decode.md) and in
[Sources](../SOURCES.md#td720_io_decode---io-ports).

## Starting up

The firmware cannot start on its own. It waits for a regular pulse on the Z80's NMI input (a
"non-maskable interrupt", here used as a timer tick). The NMI code only counts timers down. At
start the firmware also counts how fast it runs between two pulses, and picks one of three screen
timings from the count. So the Z80 clock and the NMI rate are tied together, but where either one
comes from is **not known**.

The RetroCore emulator runs the Z80 at 4 MHz and takes the NMI from the main board's frame tick.
Both are marked as assumptions in its source, so neither is drawn on the schematic.

## The real boards

Three boards are described here: the two versions on the Norsk Data hardware page, and Ronny
Hansen's own. Which version his is, is not known.

**Version A**, on the [Norsk Data hardware page for board 965660](http://norsk-data.com/hardware/hw-terminal/nd-965660.html)
("TDV-2200/S graphics board"; read in a local copy of the sintran.com site, photo
[`nd-965660-1.jpg`](http://norsk-data.com/hardware/hw-terminal/nd-965660-1.jpg), component side;
both links are the original addresses from the local copy's index, not checked live):

- printed "(C) 1984 Digital Engineering, Inc.", "Retro-Graphics", "Made in USA";
- an SGS Z8400AB1 Z80A processor at U47;
- a Motorola MC68B45P display chip at U23;
- an Intel D27128 EPROM at U6, and an empty socket at U53;
- six TMS4416-15NL RAM chips;
- a ribbon cable at J2.

The same page says: version A was made by Digital Engineering and called Retro-Graphics, version B
by Tandberg Data; 6 DRAM chips of 16384 x 4 bits (48 KB in all); an HD46505 or MC68B45 display
chip; an MK3880 or Z80A processor; chips marked 965786-2.1 at U53 and U61; a 338 x 165 mm board
with 2 layers; connectors J1 and J4 for power, J2 and J5 to the main board.

**Version B**, on the same hardware page (photos `nd-965660-3.jpg`, component side, and
`nd-965660-4.jpg`, solder side): printed "TDG 2200S GRAPHICS BOARD 965660 REV L07". This is the
board whose wiring is being read from the photos, chip by chip:
[The board, traced from photos](../traced-board/index.md). It has a Mostek MK3880N-4 processor
at U47, a Hitachi HD46505SP display chip at U23, six NEC D41416C-15 RAM chips, and 27128 EPROMs
at U53 and U61 with labels "965786-2.1".

**Ronny Hansen's board**, from one photo taken on 11 December 2026 and recorded in the RetroTerm
repository ([`docs/BUGS.md`, entry B65](https://github.com/RetroCoreLabs/RetroTerm/blob/ui-style-guide/docs/BUGS.md#b65---td720-board-the-graphics-text-mark-does-not-blink-on-screen-because-the-boards-tick-rate-is-not-known-open)). The photo is not in any repository and was **not checked
again** for this drawing:

- an SGS Z8400BB1 processor;
- a Hitachi HD46505RP-2 display chip;
- no crystal on the board;
- the cable to the main board is J2;
- the main board is marked "TDV2200 S MAINBOARD", level 3, week 50 of 1985, with a TMS9937 video
  controller.

The ROM set [readme](https://github.com/Supermagnum/Tandberg/blob/main/TDV-2200/readme.md) by Frode van der Meeren notes that U9 on the graphics card "may be
programmable, but unfortunately soldered down". It has not been read, and its job is not known.
