# The Tandberg TDV terminals compared

This page puts the TDV 2200, TDV 2200/9, TDV 2200/9 S, TDV 2215 and TDV 1200 side by side. Every
cell names its source in brackets; the keys are explained in [Sources](#sources) below.
**NOT KNOWN** means no source read for this page says it; it does not mean the terminal lacks the
thing.

Nothing here was measured on a real terminal. Facts marked "photo" were read by eye from a
photograph; facts marked "ROM" were read in the firmware images.

## In short

| Model | What it is | Key difference |
|---|---|---|
| TDV 2200 | the series name; the 1980 manuals describe the first base unit | the starting point; little is known about the 1980 unit itself (see the note below) |
| TDV 2215 | the general-purpose TDV 2200 terminal (ND-242) | smaller character generator (4 KB), firmware in three ROMs, no graphics |
| TDV 2200/9 and 2200/9 S | the Norsk Data NOTIS terminal (ND-246, ND-266, ND-267; ND320 for the 9 S) | the same terminal; the 9 S adds the TD720 graphics board, the 9 has none |
| TDV 1200 | the later NOTIS terminal, 1988-1989 | a new design: 80186/80188 processor, VT220 modes, optional 1024 x 1024 graphics |

## At a glance

| Model | Norsk Data name | Year | Processor | Graphics board |
|---|---|---|---|---|
| TDV 2215 | ND-242 (ND-240 a variant) | 1983 specification | Intel 8085 | none |
| TDV 2200/9 and 2200/9 S | ND-246, ND-266, ND-267; ND320 for the 9 S | 1982 (ND-246) to 1985 | Intel 8085 | 9: none; 9 S: TD720, 720 x 336 dots |
| TDV 1200 | ND 110335, ND 110766 | 1988-1989 | Intel 80186 or 80188 | option: 1024 x 1024, 4 greys |

The sources for each of these cells, and much more, are in the full tables below. The 720 x 336
size is from [The picture memory](how-it-works/picture-memory.md).

**The 1980 TDV 2200 base unit.** The 1980 manuals [2200HW] describe its hardware, but no source
read for this page gives its Norsk Data name, processor, ROMs, screen, keyboard or set-up, so it has
no row in the tables below. What is known: its manuals (Hardware Manual publ. 5192 and Keyboard part
no. 391770 publ. 5227, both October 1980 [2200HW, MIR]; Specifications and Installation Guide
398943, User's Guide 397262, Service Manual 961326 [2215FS appendix A]), and the V.24 printer
interface 961120 and current loop interface 961145, both released 20 May 1981 for TDV-22xx [MIR,
[`nd-102430`](http://norsk-data.com/hardware/hw-terminal/nd-102430.html), [`nd-102440`](http://norsk-data.com/hardware/hw-terminal/nd-102440.html)].

## The full tables, with sources

### Sources

Links to norsk-data.com are the original addresses taken from the index of the local copy of the
sintran.com / norsk-data.com site; they were **not checked live**, because those sites are too slow
to fetch.

| Key | What it is | Where |
|---|---|---|
| [2215FS] | TDV 2215 Functional Specifications, part no. 385604, publ. no. 5176, rev. 4, February 1983, firmware revision level 11 | RetroTerm repository, [`docs/spec/TDV2215/TDV2215-vs.md`](https://github.com/RetroCoreLabs/RetroTerm/blob/main/docs/spec/TDV2215/TDV2215-vs.md) (a transcription); original [TDV-385604-4-EN.pdf](http://norsk-data.com/library/libother/TDV-385604-4-EN.pdf) |
| [9SUG] | TDV 2200/9 S User's Guide (ND), part no. 408356, publ. no. 5599, November 1984 | RetroTerm, [`docs/spec/TDV2200/OCR/TDV-2200_9-User-s_Guide-ND_combined.md`](https://github.com/RetroCoreLabs/RetroTerm/blob/main/docs/spec/TDV2200/OCR/TDV-2200_9-User-s_Guide-ND_combined.md) (OCR) |
| [2200UG] | TDV 2200 and TDV 2200 S User's Guide, part no. 397262, publ. no. 5283, February 1984 | RetroTerm, [`docs/spec/TDV2200/OCR/TDV-397262-4-EN_combined.md`](https://github.com/RetroCoreLabs/RetroTerm/blob/main/docs/spec/TDV2200/OCR/TDV-397262-4-EN_combined.md) (OCR); original [TDV-397262-4-EN.pdf](http://norsk-data.com/library/libother/TDV-397262-4-EN.pdf) |
| [2200HW] | TDV 2200 Hardware Manual, publ. no. 5192, October 1980 | RetroTerm, [`docs/spec/TDV2200/OCR/TDV-392894-0-EN_combined.md`](https://github.com/RetroCoreLabs/RetroTerm/blob/main/docs/spec/TDV2200/OCR/TDV-392894-0-EN_combined.md) (OCR); original [TDV-392894-0-EN.pdf](http://norsk-data.com/library/libother/TDV-392894-0-EN.pdf) |
| [9SFW] | TDV 2200/9 S main firmware findings, read in the ROMs | RetroTerm (`ui-style-guide` branch), [`docs/spec/TDV1200/ROM/TDV2200-9S-FIRMWARE-FINDINGS.md`](https://github.com/RetroCoreLabs/RetroTerm/blob/ui-style-guide/docs/spec/TDV1200/ROM/TDV2200-9S-FIRMWARE-FINDINGS.md) |
| [EMU] | RetroCore emulator of the 9 S, which runs the real firmware of both boards. The file is named in each cell: `TdvDisplay.cs` (screen, character generator U63, attribute PROM U55), `TdvTerminalMachine.cs` (main board clocks), `TdvKeyboardBase.cs` (keyboard line), `TDV2200Machine.cs` (9 S memory map, graphics board clock), `Td720Memory.cs` (graphics board memory), and its notes `Nuget/_shared/docs/tdv2200-9s-hardware-facts.md` (each line read in the ROMs, or marked open) | RetroCore, `Nuget/RetroCore.Machines.TdvFamily/src/` and `Nuget/RetroCore.Machines.TDV2200/src/` (private repository; no public link) |
| [1200R] | TDV 1200 emulator report, read in the ROMs and from photos | RetroTerm (`ui-style-guide` branch), [`docs/spec/TDV1200/ROM/TDV1200-EMULATOR-REPORT.md`](https://github.com/RetroCoreLabs/RetroTerm/blob/ui-style-guide/docs/spec/TDV1200/ROM/TDV1200-EMULATOR-REPORT.md) |
| [1200PI] | ND Display Terminal 1200 general product information, 18 December 1989 | RetroTerm (`ui-style-guide` branch), [`docs/spec/TDV1200/ND-DISPLAY-TERMINAL-1200-PRODUCT-INFORMATION.md`](https://github.com/RetroCoreLabs/RetroTerm/blob/ui-style-guide/docs/spec/TDV1200/ND-DISPLAY-TERMINAL-1200-PRODUCT-INFORMATION.md) |
| [1200FS] | ND Display Terminal 1200 Functional Specifications, ND-12.054.1, June 1988 | RetroTerm, [`docs/spec/TDV1200/ND-12054-1-EN_combined.md`](https://github.com/RetroCoreLabs/RetroTerm/blob/main/docs/spec/TDV1200/ND-12054-1-EN_combined.md) (OCR); original [ND-12054-1-EN.pdf](http://norsk-data.com/library/libhw/ND-12054-1-EN.pdf) |
| [FVDM] | Frode van der Meeren's notes on his TDV 2215 and ND320 ROM dumps, 20 April 2020 | the TDV-2200 ROM collection, [`readme.md`](https://github.com/Supermagnum/Tandberg/blob/main/TDV-2200/readme.md) (public copy in Supermagnum/Tandberg) |
| [ROMSET] | the ROM files themselves: file names, sizes | the same ROM collection, [`ROM-Files/`](https://github.com/Supermagnum/Tandberg/tree/main/TDV-2200/ROM-Files); each file is linked in [Other sources](details/related-sources.md#rom-sets) |
| [MIR] | Norsk Data hardware pages and library index, local copy of the sintran.com site | page named and linked in the cell; the [hardware terminal index](http://norsk-data.com/hardware/hw-terminal.html) and the [product information library](http://norsk-data.com/library/libpdpi/libpdpi.html) |

### Models and Norsk Data names

| Model | What it is | ND name |
|---|---|---|
| TDV 2215 | general-purpose TDV 2200 terminal, successor of the TDV 2115 and code compatible with it [2215FS section 2] | ND-242: "Display Terminal Tandberg TDV 2215", June 1981 [MIR, [ND-242-A1-EN.pdf](http://norsk-data.com/library/libpdpi/ND-242-A1-EN.pdf)]. ND-240 also a 2215 variant |
| TDV 2215 national versions | International 4021, ECMA Norwegian 4023, Norwegian standard 4025, Norwegian standard MkII 4075, VIP Norwegian (VIP 7700) 4163, Swedish 4027, German 4040 [2215FS appendix A] | - |
| TDV 2200/9 and 2200/9 S | the same terminal; the 9 S has the TD720 graphics board and the 9 has none. Made for national requirements; no functional specification of its own, the 2215 one applies with the differences in [9SUG] | 2200/9: ND-246, ND-266, ND-267. The library lists ND-246 as "NOTIS Terminal", August 1982 [MIR, [ND-246-A1-EN.pdf](http://norsk-data.com/library/libpdpi/ND-246-A1-EN.pdf)]. 2200/9 S: ND320 [FVDM: "the ND320 was a TDV-2200-9S terminal"; unit label "TDV 2200S Series, Basic Unit, TDV 2200/9S"]; ND 103240 "Display Terminal TDV 2200/S Notis Green, 70 Hz", released 2 March 1984 [MIR, [`nd-326105`](http://norsk-data.com/hardware/hw-terminal/nd-326105.html)] |
| TDV 2200/9 and 2200/9 S national versions | Norwegian, Danish, Swedish, German, USASCII [9SUG section 4.2] | - |
| TDV 1200/1, TDV 1200/7 | 1200/1: standard NOTIS terminal; 1200/7: VT220/NOTIS combination [1200PI] | ND 110335 "TDV 1200/1 Notis Graphics", ND 110766 "TDV 1200/7 Notis VT220 Alpha" [MIR, [`hw-terminal`](http://norsk-data.com/hardware/hw-terminal.html)] |

### Year and manuals

| Model | Year | Manuals |
|---|---|---|
| TDV 2215 | 1983 specification, firmware level 11 [2215FS] | Functional Specifications 385604; Reference Card 404279 [2215FS]; [User's Guide 385956](http://norsk-data.com/library/libother/TDV-385956-3-EN.pdf), [Owner's Manual 391439](http://norsk-data.com/library/libother/TDV-391439-0-EN.pdf), [Quick Reference 389318](http://norsk-data.com/library/libother/TDV-389318-3-EN.pdf), [Product Release 396407](http://norsk-data.com/library/libother/TDV-396407-0-EN.pdf) [MIR library index] |
| TDV 2200/9 and 2200/9 S | ND-246 listed August 1982 [MIR]; User's Guide November 1984 [9SUG]; ND 103240 released March 1984 [MIR]; the 9 S unit's label reads "85" [FVDM] | User's Guide (ND) 408356; Specifications and Installation Guide 402227; Reference Manual for Graphics 401616 (9 S only) [9SUG related publications]; NOTIS-WP reference cards for the TDV 2200/9, [English](http://norsk-data.com/library/libquick/ND-63015-Q01-EN.pdf) and [Norwegian](http://norsk-data.com/library/libquick/ND-99007-2-NO.pdf) [MIR] |
| TDV 1200 | 1988 manuals [1200FS]; product sheet 1989 [1200PI] | [ND-12045 part 1](http://norsk-data.com/library/libhw/ND-12045-1-EN.pdf) and [part 2](http://norsk-data.com/library/libhw/ND-12045-2-EN.pdf), [ND-12054-1](http://norsk-data.com/library/libhw/ND-12054-1-EN.pdf), [ND-812061-1](http://norsk-data.com/library/libhw/ND-812061-1-EN.pdf) [MIR library index] |

### Processor, ROMs and RAM

| Model | Processor | ROMs (part number, chip, size) | RAM |
|---|---|---|---|
| TDV 2215 | Intel 8085 [FVDM] | firmware 961755 rev 11 in three parts: 961264-10 (2764, 8 KB, U31), 49032-2-11 (2764, 8 KB, U32), 49032-11-3- (2716, 2 KB, U33); character generator 961133 0 (2732, 4 KB, U63); address decoder 961125 (82S129, 256 x 4, U27); display address 961126 (74S471, 256 bytes, U67); attribute table 961127 (82S131, 512 x 4, U55) [FVDM, ROMSET] | NOT KNOWN. Optional print buffer 2 K, order no. 961262; standard 32-character buffer [2215FS appendix A] |
| TDV 2200/9 and 2200/9 S | Intel 8085 [FVDM; 9SFW: the code uses RIM, RST 5.5-7.5 and TRAP] | main firmware 965090-24 -1- (27128, 16 KB, U93) and 965094-24 -3- (2764, 8 KB, U32); character generator 965115 -2- (27128, 16 KB, U63); 965190 -0- (82S129, U27); 961126 -0- (74S471, U67); 961127 -0- (82S131, U55) [ROMSET]. The board has a 27128 socket beside U31, sharing its chip enable [FVDM]. The 9 S graphics board adds 067141 (2764, U61) and 067142 (2764, U53) [ROMSET]. RetroCore runs the 8085 at 2.4576 MHz, the TDV 2215's rate (a 4.9152 MHz crystal halved); for the 9 S that is the emulator's assumption, and its crystal is NOT KNOWN [EMU `TdvTerminalMachine.cs`] | work RAM 2 KB at 5800-5FFF, which holds the stack and the work bytes; the power-on test checks 5800-5FF0 [EMU `TDV2200Machine.cs`; 9SFW]. Screen RAM: one character byte and one attribute byte per cell, seen through the window at 6000-7FFF with rows 100h apart [EMU `TdvDisplay.cs`]. The chips: NOT KNOWN. The 9 S graphics board has 8 KB of work RAM at E000-FFFF [EMU `Td720Memory.cs`] |
| TDV 1200 | Intel 80186 or 80188; the marking is hidden [1200R] | U5 Intel D27512 64 KB and U15 27C010 128 KB, version 01.0 967200 [1200R, photo] | KM62256 32 KB, MB8464A 8 KB, M5M5165 8 KB, with a battery [1200R, photo] |

### Character set and fonts

| Model | Character cell | Character sets |
|---|---|---|
| TDV 2215 | 9 x 14 dot cell, 7 x 9 matrix [2215FS section 1] | national sets per version; a semigraphic set (line drawing, histogram, subscript, superscript, plot) [2215FS section 2] |
| TDV 2200/9 and 2200/9 S | 9 x 14 dot cell (8 dots drawn, the ninth blank), 80 x 25 cells; the character code and the scan line (0-13) address the 16 KB character generator U63 [EMU] | the national set and 14 more [9SUG]; `CSI n U` picks national set 1-11 [9SUG section 11.2]; 12 graphic pages by ESC A to ESC L [9SUG; 9SFW]. "A whole lot more pages in the character generator" than the 2215 [FVDM]: 16 KB against 4 KB [ROMSET] |
| TDV 1200 | 9 x 16 box, 7 x 9 character at 80 columns; 6 x 16 box, 5 x 9 at 132 [1200PI] | G0-G3, line drawing, DEC supplemental, 12 national sets, loadable characters [1200R] |

### Screen and attributes

| Model | Screen | Attributes |
|---|---|---|
| TDV 2215 | 25 lines at most ("the maximum of 25 lines possible on the screen") [2215FS]; 80 positions (tab stops to 80, 39 on a double-width line) [2215FS] | three modes by the GRM switch: field attributes that take a screen position (SO y SI), per-character underline by SO/SI, or SGR; low intensity, blink, inverse, underline, invisible; double-width lines [2215FS sections 4.2.3 and 4.2.4] |
| TDV 2200/9 and 2200/9 S | 25 x 80 [9SFW]; 70 Hz on the green-screen ND 103240 [MIR]. The firmware sets the video timer to 114 characters a line and 418 scan lines a frame; the character clock is NOT KNOWN, so the frame rate is not proved from the board [EMU `tdv2200-9s-hardware-facts.md`] | as the 2215, plus SGR mode [9SUG; 9SFW]. The attribute byte is 8 bits (4 on the 2215): the power-on screen test compares all 8 bits (U93 07A4) [EMU `tdv2200-9s-hardware-facts.md`]. The low four go through the attribute PROM U55: 1 inverse, 2 low intensity, 4 underline, 8 blink, E double width, F invisible. Bits 6 and 7 pick one 4 KB page of the 16 KB character generator. What bits 4 and 5 drive is NOT KNOWN [EMU `TdvDisplay.cs`] |
| TDV 1200 | 14 inch, white phosphor, 70 Hz; 80 or 132 columns; 24 or 25 lines [1200PI; 1200R] | per-character SGR in this ROM; field attributes in 2115 mode per the manual [1200R; 1200FS] |

### Graphics board

| Model | Graphics |
|---|---|
| TDV 2215 | none [1200R section 6, comparison table] |
| TDV 2200/9 and 2200/9 S | 9: none; 9 S: TD720. The TD720 graphics board is ND 965660: version A made by Digital Engineering ("Retro-Graphics"), version B by Tandberg Data; 6 DRAM of 16384 x 4 (48 KB); HD46505 or MC68B45 display controller; Z80A [MIR, [`nd-965660`](http://norsk-data.com/hardware/hw-terminal/nd-965660.html)]. On the version A photo: Z8400AB1 Z80A CPU at U47, MC68B45P at U23, D27128 EPROM at U6, TMS4416-15NL RAM, "1984 Digital Engineering, Inc." [photo, MIR [`nd-965660-1.jpg`](http://norsk-data.com/hardware/hw-terminal/nd-965660-1.jpg)]. ROMs 067141 (2764, U61) and 067142 (2764, U53) [ROMSET]. The board's Z80 clock is NOT KNOWN: the firmware only fixes its ratio to the NMI rate; RetroCore's 4 MHz and its NMI from the main board's frame tick are marked as assumptions [EMU `TDV2200Machine.cs`]. The drawing of this board is the [schematic in this repository](sheets/index.md) |
| TDV 1200 | option: 1024 x 1024 page, 4 greys, mouse [1200FS]; command set NOT KNOWN [1200R] |

### Keyboards

| Model | Keyboard |
|---|---|
| TDV 2215 | item 4024 (ROM 961292 2) and item 4076 (ROM 961299 -3-), 2716 [FVDM, ROMSET]; Intel 8035 [FVDM]; PUSH keys [2215FS] |
| TDV 2200/9 and 2200/9 S | item 4580, ROM 965313 -0- (2716) [FVDM, ROMSET]; MAB8035, 121 keys [MIR, [`nd-965133A`](http://norsk-data.com/hardware/hw-terminal/nd-965133A.html)]; item 4513 with two key locks, ROM 961299 -3- [MIR, [`nd-965133`](http://norsk-data.com/hardware/hw-terminal/nd-965133.html)]. Keyboard 961267 "TDV-2200 keyboard", item 4212, "for the terminal ND-246": 121 keys, Siemens D12-A5 switches, P8039HL with 961819 2716; magnetic card reader connector [MIR, [`nd-961267`](http://norsk-data.com/hardware/hw-terminal/nd-961267.html)]. NOTIS keyboards. The line: MC6850 at ports 10/11, set to divide by 64, 8 data bits, 2 stop bits (U93 0936). RetroCore runs it at 2400 bit/s from the keyboard and 600 to it, from the clocks on the 1980 drawings; the 9 S board's clocks are NOT KNOWN [EMU `TdvKeyboardBase.cs`] |
| TDV 1200 | item 8720: D8751, 114 keys; enhanced version 80C51, 122 keys [MIR, [`nd-967003`](http://norsk-data.com/hardware/hw-terminal/nd-967003.html), [`nd-967053`](http://norsk-data.com/hardware/hw-terminal/nd-967053.html)] |

### Interfaces

| Model | Host line | Printer | Current loop |
|---|---|---|---|
| TDV 2215 | interface channel A [2215FS section 10] | V.24 adapter 961120 or current loop 961145 on the printer interface, one of the two [2215FS appendix A] | 961145 on the line interface [2215FS appendix A] |
| TDV 2200/9 and 2200/9 S | internal V.24; optional serial interface [MIR, [`nd-326105`](http://norsk-data.com/hardware/hw-terminal/nd-326105.html)] | MC6850 at ports 18/19 [9SFW] | optional (the same 22xx adapters: NOT KNOWN) |
| TDV 1200 | channel A always V.24 with modem support; channel B normally current loop, also V.11 or V.24 [1200FS] | on channel A, B or none [1200FS] | channel B [1200FS] |

### Set-up and modes

| Model | Set-up |
|---|---|
| TDV 2215 | soft switches in non-volatile memory, set in set-up mode, most also from the host; TDV 2115 compatible mode; transparent mode; Roll/Page [2215FS sections 3 and 4] |
| TDV 2200/9 and 2200/9 S | as the 2215; "SGR On" set by NOTIS applications [9SUG]; Extended Control on/off [9SFW]; set-up stored in an EAROM [9SFW: the ROM text "Error in EAROM"]; the same on both |
| TDV 1200 | 2115 mode or native [1200FS]; this ROM has VT52, VT100 and VT200 modes [1200R] |
