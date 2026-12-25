# Known and not known

Everything on the schematic is one of three kinds: **known** from the firmware, **worked out
backwards** from the firmware's arithmetic, or **NOT KNOWN**. A NOT KNOWN part is drawn as a box
with that label, never as an invented chip.

![Known and not known: ten things known from the firmware, one worked out backwards, twelve not known.](../images/known-unknown.svg)

*Green is proven by the firmware. Amber was worked out backwards. Grey has no source yet.*

## Known from the firmware

- The graphics board's memory map, and every I/O port its firmware uses.
- The four mailbox status bits, on both boards, and the main board's ports 80 and 90.
- The codes on the link: the main board sends each host byte as 82h and the byte, and waits for
  the graphics board's 87h after every byte. See [How the boards talk](link.md#details).
- The display chip settings loaded at start, and how the picture memory is laid out.
- The light pen's status bits, and how the firmware reads the pen.
- The contents of both graphics ROMs (U61 and U53), and the reset and start-up code.

## Worked out backwards

- **What the bits of port 60 mean.** Bits 1 to 4 are a position inside a character (through a
  table at 0DD3), bit 0 a check bit, bits 5 and 6 the scan line, bit 7 which side of a row
  boundary. The RetroCore emulator worked these out from the firmware's arithmetic at 1F93. No
  schematic or photo shows the circuit.

## NOT KNOWN

Each of these is a box on a sheet. A photo, a probe or a trace of a real board can answer them.
A trace from photos has started and answers some of them in part: see
[What this adds to the firmware drawing](../traced-board/index.md#what-this-adds-to-the-firmware-drawing).
Nothing from it has been tested on a board, so the boxes below stay as they are.

| What | Sheet |
|---|---|
| Where the Z80 clock, the NMI and the reset come from | [Processor and memory](../sheets/td720_cpu_memory.md) |
| The work RAM chips and the memory decode chips | [Processor and memory](../sheets/td720_cpu_memory.md) |
| The port decode chips, and which address lines they use | [I/O ports](../sheets/td720_io_decode.md) |
| What control latch bits 3 to 7 drive, and what port C0 drives | [I/O ports](../sheets/td720_io_decode.md) |
| How the display chip's register lines are wired | [Display chip and picture memory](../sheets/td720_display.md) |
| How the display chip's addresses reach the picture memory | [Display chip and picture memory](../sheets/td720_display.md) |
| The picture memory chips | [Display chip and picture memory](../sheets/td720_display.md) |
| How the dots are shifted out, and mixed with the main board's text | [Display chip and picture memory](../sheets/td720_display.md) |
| The mailbox chips, and the gates that make their status bits | [Byte link to the main board](../sheets/td720_link.md) |
| The light pen connector and circuit, what latches port 60, what drives status bit 4 | [Light pen](../sheets/td720_lightpen.md) |
| How the 9 S main board decodes ports 80 and 90 | [The main board's side](../sheets/main_board_interface.md) |
| Where the graphics picture joins the main board's video | [The main board's side](../sheets/main_board_interface.md) |
| The job of U9 on the graphics board (not drawn) | - |

Whether the 9 S main board has the 40-pin extension connector W10 of the older TDV 2200 board, and
whether the graphics board's cable J2 plugs into it, is not known either. The sheet shows W10 as a
table and draws no wire to it.

The full list, with the block number of each box, is in [Sources](../SOURCES.md).
