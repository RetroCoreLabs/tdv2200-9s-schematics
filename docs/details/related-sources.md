# Other sources

Related repositories, ROM sets, manuals and photos. Each line says what it holds and whether it is
about the **9 S** or an **earlier** TDV 2200 board. For which fact on the drawing comes from where,
see [Sources](../SOURCES.md).

URLs were checked on 24 December 2026 (HTTP 200 unless a note says otherwise).

## Repositories

| Where | What it holds | Board |
|---|---|---|
| [RetroCoreLabs/RetroTerm](https://github.com/RetroCoreLabs/RetroTerm) | Terminal program that emulates the TDV 2200 family in software. Its `docs/spec/TDV2200/TDV2200-GRAPHIC-OPTION-TD720.md` is the main write-up of the graphics board; `docs/spec/TDV1200/ROM/TDV2200-9S-FIRMWARE-FINDINGS.md` and `ghidra-command-lists.md` hold the main board firmware readings; `docs/BUGS.md` (B59, B65, B69 and others) holds the graphics board findings and the photo readings | 9 S |
| [RetroCoreLabs/ndtermx](https://github.com/RetroCoreLabs/ndtermx) | "TDV 2200 and TDV 2215 emulators in TypeScript" (its own description); the old name RetroTermWeb redirects here | 9 S and 2215 |
| RetroCore (private, on Azure DevOps; no public URL) | Emulator that runs the real 9 S firmware on an emulated 8085 and the real TD720 firmware on an emulated Z80. The graphics board model in `Nuget/RetroCore.Machines.TDV2200/src/` (`Td720GraphicsBoard.cs`, `Td720Memory.cs`, `Td720Ports.cs`, `Td720Link.cs`, `Td720MainPorts.cs`, `Td720LightPen.cs`, `Tdv2200CombinedDisplay.cs`, `TDV2200Machine.cs`) is the main source of this drawing | 9 S |
| [tingox/tandberg-tdv2200-series](https://gitlab.com/tingox/tandberg-tdv2200-series) (GitLab) | KiCad 5 schematics of the original TDV 2200: four main board sheets (8085, CRT 5027), keyboard, power and deflection, tube board, current loop and V.24 adapters, with notes (address map, setting up, servicing). Its main board has the 40-pin connector W10 "Extension" | earlier |
| [Supermagnum/Tandberg](https://github.com/Supermagnum/Tandberg) (folder [TDV-2200](https://github.com/Supermagnum/Tandberg/tree/main/TDV-2200)) | Public copy of the ROM archive below: Frode van der Meeren's readme, the I/O map, the PROM notes, and the ROM folders of both terminals and four keyboards | 9 S and 2215 |
| [RetroCoreLabs/NDInsight](https://github.com/RetroCoreLabs/NDInsight) | Norsk Data documentation; the NOTIS-BG product page and captures, and the GPGS-F User's Guide (its TDV 2200 graphics driver), as cited in RetroTerm's TD720 document | 9 S software |

## ROM sets

Names, part numbers and checksum labels as written on the chips (from Frode van der Meeren's
readme, 2020). The images themselves are **not** in this repository; they are in Ronny's local
hardware archive (folder `Tandberg/TDV-2200/ROM-Files`) and in the public
[Supermagnum/Tandberg](https://github.com/Supermagnum/Tandberg) repository.

| File name | What it is | Board |
|---|---|---|
| `067141 92AF.2764.u61` | TD720 graphics card firmware 067 V1.4, part 1 of 2 (sum 92AF, checked) | 9 S graphics |
| `067142 229C.2764.u53` | TD720 graphics card firmware 067 V1.4, part 2 of 2 (sum 229C, checked) | 9 S graphics |
| `965090-24 -1-.27128.u93` | Main firmware 965090 Rev 23, part 1 of 2 | 9 S |
| `965094-24 -3-.2764.u32` | Main firmware 965090 Rev 23, part 2 of 2 | 9 S |
| `965115 -2-.27128.u63` | Character generator | 9 S |
| `965190 -0-.82S129.u27` | Address decoder PROM | 9 S |
| `961126 -0-.74S471.u67` | Display address translation PROM | 9 S |
| `961127 -0-.82S131.u55` | Attribute lookup PROM | 9 S |
| `965313 -0-.2716.u8` | Keyboard 4580 firmware | 9 S keyboard |
| `961264-10.2764.u31`, `49032-2-11.2764.u32`, `49032-11-3-.2716.u33` | Firmware 961755 Rev 11, parts 1-3 | earlier (TDV 2215) |
| `961133 0.2732.u63` | Character generator | earlier (TDV 2215) |
| `961125.82S129.u27`, `961126.74S471.u67`, `961127.82S131.u55` | Address decoder, display address translation, attribute lookup PROMs | earlier (TDV 2215) |
| `961292 2.2716.u8`, `961299 -3-.2716.u8` | Keyboard 4024 and 4076 firmware | earlier keyboards |
| `xxxVT100S.u8` | Siemens MTS 2000 keyboard firmware | other |

The same readme notes that U9 of the graphics card "may be programmable, but unfortunately
soldered down", so it has not been read.

## Documents and manuals

| Document | Where | Board |
|---|---|---|
| TDV 2200/9 S User's Guide (ND) | OCR text in RetroTerm `docs/spec/TDV2200/OCR/TDV-2200_9-User-s_Guide-ND_combined.md` | 9 S |
| TDV 2200 and TDV 2200 S User's Guide (TDV-397262-4; scanned by Jonny Oddene for Sintran Data, 2010) | OCR text in RetroTerm `docs/spec/TDV2200/OCR/` | 2200 and 2200 S |
| TDV 2200 Hardware Manual (TDV-392894-0; scanned by Torfinn Ingolfsen, 2013) - main board schematics of the 1980 board, connector W10 in section 3.9 | OCR text in RetroTerm `docs/spec/TDV2200/OCR/` | earlier |
| Part no. 391770, Publ. no. 5227, October 1980 (component list and schematic notes) | OCR text in RetroTerm `docs/spec/TDV2200/OCR/TDV-391170-0-EN_combined.md` | earlier |
| TDV 2200 Keyboard; TDV 2200 basic functions (graphics); TDV 2215 control sequences and character sets | PDFs in Ronny's local hardware archive (`Tandberg/TDV-2200/pdf-files`) | 2200 / 2215 |
| Disassembly listing of the 9 S main firmware (HTML and PDF) | Ronny's local hardware archive (`Tandberg/TDV-2200/ROM-Files`) | 9 S |
| Frode van der Meeren's notes: readme, I/O and memory map, PROM pinouts, keyboard technical info | Ronny's local hardware archive and Supermagnum/Tandberg | 9 S and 2215 |
| Norsk Data's library of TDV documents (TDV 2200 Hardware Manual, User's Guides, Keyboard, Specifications and Installation Guide, TDV 2215 documents, NOTIS reference cards for the TDV 2200/9) | the sintran.com library, kept as a local mirror outside this repository; the live site was not fetched | 2200, 2215, 9 S |
| Digital Engineering, *Retro-Graphics Preliminary Reference and Installation Manual*, 1982 (GEN.II, RG1000) and RG-512 brochure, 1980 | [bitsavers GEN.II/RG1000](https://www.bitsavers.org/pdf/digitalEngineering/GEN.II/RG1000/), [bitsavers RG-512](https://www.bitsavers.org/pdf/digitalEngineering/RG-512/) - other boards by the TD720's maker, not the TD720 (answers 403 without a browser user agent) | other boards |

## Photo pages and wiki links

| Link | What it shows | Board |
|---|---|---|
| [ND246-Notis-TDV2200-9S-1984.jpg](https://deskthority.net/wiki/images/f/f6/ND246-Notis-TDV2200-9S-1984.jpg) | Deskthority wiki photo of a TDV 2200/9 S NOTIS terminal (file named ND246, 1984) | 9 S |
| [TDV-2215-keyboard.jpg](https://deskthority.net/wiki/images/d/d5/TDV-2215-keyboard.jpg) | Deskthority wiki photo of a TDV 2215 keyboard (credited to Norsk Teknisk Museum) | earlier |
| [terminals-wiki: Digital Engineering](https://terminals-wiki.org/wiki/index.php/Category:Digital_Engineering) | The maker of the TD720's firmware and its other Retro-Graphics boards | maker |
| [Wikipedia: VT640](https://en.wikipedia.org/wiki/VT640) | Digital Engineering's VT100 graphics board, a sister product | maker |
| [SIGGRAPH 1985 exhibitor listing, Tandberg Data](https://history.siggraph.org/?p=185307) | "TDV 2200S graphics display terminal", Tektronix 4010/4014, 720 x 336 | 9 S |

No terminals-wiki page for Tandberg itself is cited in the archive notes, so none is listed.

## What the drawing is for

- **Seeing the graphics board's memory map and ports in one place** - ROM U61 and U53, the
  picture memory window and its four banks, the work RAM, and every I/O port the firmware uses.
- **Following the byte link between the two boards** - main board ports 80/90, graphics board
  ports 20/40, and what each status bit tells each side.
- **Checking an emulator against the firmware facts** - every fact carries the ROM address or
  file that proves it ([Sources](../SOURCES.md)).
- **Knowing what to look for on a real board** - each NOT KNOWN box is a question a photo, a probe
  or a trace can answer.
