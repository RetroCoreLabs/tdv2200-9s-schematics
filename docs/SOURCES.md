# Where every fact on the schematic comes from

This page maps each sheet of the KiCad project in `kicad/` to the firmware address, file or
document that proves it. The schematic is **logical**: it is drawn from what the firmware of the
two boards does, not traced from a board. Nothing here was measured on real hardware.

Labels used below:

| Label | Meaning |
|---|---|
| **ROM, checked** | Read in the ROM dump and checked again, byte by byte, when this drawing was made (24 December 2026). |
| **RetroCore** | Read in the RetroCore emulator of the graphics board, which runs the real firmware. RetroCore is a private repository (Azure DevOps); the file names below are inside `Nuget/RetroCore.Machines.TDV2200/` there. |
| **Photo (B65)** | Read from Ronny's photo of the board, 11 December 2026, as recorded in the RetroTerm repository, [`docs/BUGS.md` entry B65](https://github.com/RetroCoreLabs/RetroTerm/blob/ui-style-guide/docs/BUGS.md#b65---td720-board-the-graphics-text-mark-does-not-blink-on-screen-because-the-boards-tick-rate-is-not-known-open). The photo is not in any repository and was **not re-checked** for this drawing. |
| **Earlier board** | From documents of the original TDV 2200 (1980) main board, not the 9 S. Shown for comparison only. |
| **NOT KNOWN** | No source shows it. Drawn as a box with that label, never as an invented part. |

The ROM names, part numbers and checksums are listed in [Other sources](details/related-sources.md#rom-sets). The ROM images
themselves are not in this repository.

---

## td720_cpu_memory - processor and memory

| Fact | Source | Label |
|---|---|---|
| U61 is 067141, sum 92AF; U53 is 067142, sum 229C; both 2764 (8 KB) | ROM set [readme](https://github.com/Supermagnum/Tandberg/blob/main/TDV-2200/readme.md) by Frode van der Meeren (2020); sums computed again on the dumps: 92AF and 229C | ROM, checked |
| U61 holds "TD720 FW067 V1.4 (C) Copyright Digital Engineering, Inc. 1984" | RetroCore `Td720GraphicsBoard.cs` (class summary); RetroTerm [`docs/BUGS.md`](https://github.com/RetroCoreLabs/RetroTerm/blob/ui-style-guide/docs/BUGS.md) | RetroCore |
| The processor runs Z80 code | Both ROMs disassemble as Z80; RetroCore runs them on its Z80 | RetroCore |
| U61 starts `C3 8C 0E` (jump to 0E8C, the reset code) | Dump offset 0000 | ROM, checked |
| U61 at 0000-1FFF, U53 at 2000-3FFF | `Td720Memory.cs` (U61's restart vectors jump into U53, 0010 to 22E7) | RetroCore |
| Work RAM at E000-FFFF | 0E98: `LD HL,E000 / LD DE,E001 / LD BC,1FFF / ... LDIR` clears it; 0E8C sets `LD SP,0000` | ROM, checked |
| Picture window at C000-DFFF | Plot routine 09DC, `Td720Memory.cs` | RetroCore |
| 4000-BFFF is never addressed | `Td720Memory.cs` counts every access there; the tests keep the count at zero | RetroCore |
| NMI vector 0066 jumps to 0D3E, which only counts timers down | Dump offset 0066: `C3 3E 0D` | ROM, checked |
| The firmware cannot start without a periodic NMI (1BB2 waits for F048 to reach zero) | `Td720GraphicsBoard.cs` remarks | RetroCore |
| Start-up count at 0DF3 ties the Z80 clock to the NMI rate: count = 2 x clock / (49 x NMI rate) | `Td720GraphicsBoard.cs` remarks; RetroTerm [`docs/BUGS.md` B65](https://github.com/RetroCoreLabs/RetroTerm/blob/ui-style-guide/docs/BUGS.md#b65---td720-board-the-graphics-text-mark-does-not-blink-on-screen-because-the-boards-tick-rate-is-not-known-open) | RetroCore |
| Processor marking SGS Z8400BB1 | RetroTerm [`docs/BUGS.md` B65](https://github.com/RetroCoreLabs/RetroTerm/blob/ui-style-guide/docs/BUGS.md#b65---td720-board-the-graphics-text-mark-does-not-blink-on-screen-because-the-boards-tick-rate-is-not-known-open) | Photo (B65) |
| No crystal on the board | RetroTerm [`docs/BUGS.md` B65](https://github.com/RetroCoreLabs/RetroTerm/blob/ui-style-guide/docs/BUGS.md#b65---td720-board-the-graphics-text-mark-does-not-blink-on-screen-because-the-boards-tick-rate-is-not-known-open) | Photo (B65) |
| U9 "may be programmable, but unfortunately soldered down" | ROM set [readme](https://github.com/Supermagnum/Tandberg/blob/main/TDV-2200/readme.md) by Frode van der Meeren | ROM set notes |

**NOT KNOWN boxes:** the Z80 clock source, the NMI source, the reset source (one box, BLK4); the
work RAM chips (BLK2); the memory decode parts (BLK3). U9's job is not known, so U9 is not drawn.
RetroCore runs the Z80 at 4 MHz and takes the NMI from the main board's frame tick; both are
**marked assumptions** in its source (`TDV2200Machine.cs`), not facts, so neither is drawn.

## td720_io_decode - I/O ports

Every IN and OUT instruction in U61 is listed in RetroCore `Td720Ports.cs`. The addresses below
were checked on the dump.

| Port | What the firmware does | Address | Label |
|---|---|---|---|
| 00 write | Control latch, copy kept in RAM F004: `LD (F004),A / OUT (00),A` | 0E63 | ROM, checked |
| 00 bits 0-1 | Picture bank: `AND 03` merged into F004 | 0E7A | ROM, checked |
| 00 at reset | `XOR A / OUT (00),A` | 0E8F | ROM, checked |
| 00 bits 3-4, 5, 6, 7 | Set by 0E69; 0D79/0D81; 0D89/0D91 (the cross-hair blinks bit 6, 1F31-1F7D); bit 7 at reset 0D5E. What they drive is NOT KNOWN | as listed | RetroCore |
| 20 read, bit 6 | A byte from the main board waits: `IN A,(20) / BIT 6,A` | 0C33 | ROM, checked |
| 20 read, bit 5 | The board may send: `IN A,(20) / BIT 5,A` | 0C52 | ROM, checked |
| 40 read / write | Link data byte: `IN A,(40)` and `OUT (40),A` | 0C3D, 0C59 | ROM, checked |
| 60 read | Light pen input: `IN A,(60)` | 0DCA | ROM, checked |
| C0 write | `OUT (C0),A`; meaning NOT KNOWN | 0DAD | ROM, checked |
| E0 / E1 | Display chip register number / value | 0E3A, 0E3F | ROM, checked |

**NOT KNOWN boxes:** the decode parts and which address lines they use (BLK10); what latch bits
3-7 drive (BLK12); what port C0 drives (BLK15).

## td720_display - display chip and picture memory

| Fact | Source | Label |
|---|---|---|
| E0/E1 are a 6845-style register pair; light pen registers 16/17 read through E1 at 0DB0-0DBC | `Td720Ports.cs` | RetroCore |
| Registers 0-13 from the table at 0E55: `1E 18 18 01 63 02 55 57 00 03 00 00 00 00` | Dump offset 0E55 | ROM, checked |
| R0 1E: 31 characters a line; R1 18: 24 shown; R4 63: 100 rows; R6 55: 85 rows shown; R9 03: 4 scan lines a row | 6845 register meanings applied to the bytes above | ROM, checked |
| R2 comes from one of three timing sets, table 0E4C | `Tdv2200CombinedDisplay.cs` | RetroCore |
| Display chip marking Hitachi HD46505RP-2 | RetroTerm [`docs/BUGS.md` B65](https://github.com/RetroCoreLabs/RetroTerm/blob/ui-style-guide/docs/BUGS.md#b65---td720-board-the-graphics-text-mark-does-not-blink-on-screen-because-the-boards-tick-rate-is-not-known-open) | Photo (B65) |
| Four banks of 8 KB behind the window; dot line Y in bank (Y AND 3) at C000 + 96 x (Y >> 2) + X / 8, leftmost dot in bit 7 | Plot routine 09DC, `Td720Memory.cs` | RetroCore |
| 720 x 336 dots are drawn | RetroTerm [`docs/spec/TDV2200/TDV2200-GRAPHIC-OPTION-TD720.md`, section 3](https://github.com/RetroCoreLabs/RetroTerm/blob/main/docs/spec/TDV2200/TDV2200-GRAPHIC-OPTION-TD720.md#the-picture-rom) ("The picture", labelled ROM there) | RetroTerm document |

**NOT KNOWN boxes:** how RS and R/W reach the display chip (BLK21); the refresh address path from
the display chip to the picture memory (BLK24); the picture memory chips (BLK22); dot shift-out,
use of the sync signals and the mixing with the main board's text (BLK23). RetroCore overlays text
and graphics as a marked assumption (`Tdv2200CombinedDisplay.cs`).

## td720_link - byte link to the main board

| Fact | Address | Label |
|---|---|---|
| Main board: `IN A,(90) / AND 01` - a byte from the board waits; `IN A,(80)` takes it | U32 96D6, 96DF | ROM, checked |
| Main board: `IN A,(90) / AND 02` - the board can take a byte; `OUT (80),A` | U32 96E9, 96F1 | ROM, checked |
| Graphics board: status 20 bit 6 / data 40 in; status 20 bit 5 / data 40 out | U61 0C33, 0C3D, 0C52, 0C59 | ROM, checked |
| Both sides poll; no interrupt is seen | `Td720Link.cs` | RetroCore |
| Main board send routine: checks `G`, waits for 90 bit 1, `OUT (80),A`, then `CALL 9700` | U32 96E2-96F6 | ROM, checked |
| Main board take routine: checks `G`, tests 90 bit 0 once, returns with carry set when no byte waits | U32 96D0-96E1 | ROM, checked |
| 9700 loops until a byte comes; below 80h goes to the host line (`CALL 00C4`); 80h and up through the table at 9729 by the low three bits (`3ECA`: eight `RRC`, `ANI 07`); entry 7 (87h) is `RET`, entry 4 (84h) homes the cursor and erases the screen | U32 9700-977F, U93 3ECA | ROM, checked |
| US in graphics mode sends a plain 1F; each later host byte goes as 82h, then the byte `ANI 7F`; CAN ends graphics mode | U93 26FA, U32 97A9-97C0 | ROM, checked |
| The graphics board sends 87h (`LD L,87 / CALL 0C52`) when it waits for a byte and the mark F012 is 0; reading port 40 clears F012 | U61 0C2C, 0C47, 0C3D | ROM, checked |
| The host's identify request `US ESC " 1 7 h` is answered with the firmware name text | RetroCore test `Tdv2200GraphicsLinkTests.IdentifyRequestFromTheHost_IsAnsweredByTheGraphicsBoard` | RetroCore |

The two one-byte latches, each with a "full" flag, are the least hardware that gives the four
status bits (`Td720Link.cs`). They are a **model of the behaviour**, not parts seen on a board.
**NOT KNOWN boxes:** the latch parts (BLK30, BLK31), the port 40 select logic (BLK33), and the gates
that turn "full" into "may send" (BLK34) and "can take" (BLK35).

## td720_lightpen - light pen

| Fact | Address | Label |
|---|---|---|
| Status 20 bit 2: tip switch, low while pressed; the cross-hair command ESC SUB (1EB1) blinks latch bit 6 while it is low | 1F31-1F7D | RetroCore |
| Status 20 bit 3: a pen hit is latched; then display chip registers 16/17 and port 60 are read and turned into a dot | 0DB0, 0DCA, 1F93 | RetroCore |
| Reads twice and reports when both agree | 1EC6-1EF4, report routine 0741 | RetroCore |
| Status 20 bit 4 must be low for the command to start | 0D99 | RetroCore |

**RECONSTRUCTED, NOT FROM HARDWARE:** the meaning of port 60's bits (bits 1-4 a position inside a
character, through the table at 0DD3; bit 0 a check bit; bits 5-6 the scan line; bit 7 the row
side). RetroCore `Td720LightPen.cs` worked these backwards from the arithmetic at 1F93; no
schematic or photo shows the circuit.
**NOT KNOWN boxes:** the pen connector and pen circuit (BLK40), what latches the port 60 bits
(BLK45), what drives status bit 4 (BLK44), and the hit latch parts (BLK41).

## main_board_interface - the main board's side

| Fact | Source | Label |
|---|---|---|
| Data port 80, status port 90 | U32 96D6, 96DF, 96E9, 96F1 | ROM, checked |
| Every link routine first checks set-up byte 0Bh (RAM 5953) is `G` | `Td720MainPorts.cs`; 21CB in U93 reads set-up byte 0B (`LD HL,000B`) | RetroCore, 21CB checked |
| With `G` and no board the firmware waits for ever | 9700, `TDV2200Machine.cs` | RetroCore |
| The 8085 puts the port number on A8-A15 as well as A0-A7 | tingox [`notes/address_map.md`](https://gitlab.com/tingox/tandberg-tdv2200-series/-/blob/master/notes/address_map.md), "I/O addresses" | Earlier board notes |
| I/O 8000-FFFF are "Expansion cards"; 0000-7FFF the main board's own chips | Frode van der Meeren's I/O map for these terminals ([`Terminal Mem IO-map.txt`](https://github.com/Supermagnum/Tandberg/blob/main/TDV-2200/Terminal%20Mem%20IO-map.txt) in Supermagnum/Tandberg; also in Ronny's local hardware archive) | ROM set notes |
| Connector W10 "Extension Signal and Power Connection", 40 pins, pin table | TDV 2200 Hardware Manual TDV-392894-0 ([OCR text](https://github.com/RetroCoreLabs/RetroTerm/blob/main/docs/spec/TDV2200/OCR/TDV-392894-0-EN_combined.md)), section 3.9, pages 35-36; tingox [mainboard sheet 1](https://gitlab.com/tingox/tandberg-tdv2200-series/-/blob/master/Tandberg_TDV2000_schematics/mainboard_1.sch) (W10 "Extension") | Earlier board |
| The earlier board's I/O logic decodes A12-A15 and names enables for 0000-7000 only | tingox [`notes/mainboard.md`](https://gitlab.com/tingox/tandberg-tdv2200-series/-/blob/master/notes/mainboard.md), "I/O Logic" | Earlier board |
| The graphics board's cable is J2; main board "TDV2200 S MAINBOARD", level 3, week 50 of 1985, TMS9937 video controller | RetroTerm [`docs/BUGS.md` B65](https://github.com/RetroCoreLabs/RetroTerm/blob/ui-style-guide/docs/BUGS.md#b65---td720-board-the-graphics-text-mark-does-not-blink-on-screen-because-the-boards-tick-rate-is-not-known-open) | Photo (B65) |

**NOT KNOWN boxes:** the 9 S main board's I/O 80/90 decode (BLK51) and where the graphics picture
joins the main board video (BLK52). Whether the 9 S board has W10, and whether J2 plugs into it, is
not known, so W10 is shown as a table and no wire goes to it.
