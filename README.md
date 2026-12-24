# tdv2200-9s-schematics

[![docs site](https://github.com/RetroCoreLabs/tdv2200-9s-schematics/actions/workflows/docs.yml/badge.svg)](https://github.com/RetroCoreLabs/tdv2200-9s-schematics/actions/workflows/docs.yml)
[![licence](https://img.shields.io/github/license/RetroCoreLabs/tdv2200-9s-schematics)](LICENSE)

**tdv2200-9s-schematics is a KiCad drawing of the graphics board inside the Tandberg TDV 2200/9 S terminal and
its link to the main board, drawn from what the boards' own firmware does, for anyone repairing,
documenting or emulating the terminal.**

[Why](#why-it-exists) · [What is drawn](#what-you-can-use-it-for) · [Quick start](#quick-start) · [Building](#building-from-source) · [About the TDV 2200/9 S](#about-the-tdv-22009-s) · [Sources](#related-repositories-and-sources)

<!-- A still picture of one schematic sheet. Ronny's to capture.
![The TD720 graphics board's link sheet in KiCad: the two byte latches between the main board's ports 80/90 and the board's ports 20/40, with every unknown part drawn as a box marked NOT KNOWN.](docs/images/readme/link-sheet.png)
-->

> [!IMPORTANT]
> This is a **logical** schematic. It is drawn from the firmware and the documents cited on every
> sheet, **not traced from a board**. No schematic of the 9 S main board or of the graphics board
> has been found. Every part, line or connector that no source shows is a box marked **NOT KNOWN**.

## Why it exists

The TDV 2200/9 S (sold by Norsk Data as the ND-320) has a plug-in graphics board, the TD720, with
its own Z80 processor and firmware by Digital Engineering, Inc. (1984). It draws Tektronix-style
pictures on a 720 x 336 dot screen for programs such as NOTIS-BG.

No circuit drawing of that board, or of the 9 S main board, is known to exist. The firmware of
both boards does exist, and it says a great deal: which addresses hold ROM and RAM, which I/O ports
exist, what every status bit means, how the two processors pass bytes to each other, and how the
display chip is set up. This repository puts those facts into a schematic, each with its source,
and marks the rest as not known, so the gaps are plain to see when a board can be traced.

## What you can use it for

- **Seeing the graphics board's memory map and ports in one place** - ROM U61 and U53, the
  picture memory window and its four banks, the work RAM, and every I/O port the firmware uses.
- **Following the byte link between the two boards** - main board ports 80/90, graphics board
  ports 20/40, and what each status bit tells each side.
- **Checking an emulator against the firmware facts** - every fact carries the ROM address or
  file that proves it ([docs/SOURCES.md](docs/SOURCES.md)).
- **Knowing what to look for on a real board** - each NOT KNOWN box is a question a photo, a probe
  or a trace can answer.

## Status

No tagged release yet. What is in the repository, checked on 24 December 2026:

- Seven sheets: the top sheet and six sub-sheets (processor and memory, I/O ports, display chip
  and picture memory, byte link, light pen, main board interface). 32 blocks, 56 named nets.
- KiCad 9.0.7 `kicad-cli sch erc`: **0 errors, 0 warnings**.
- The firmware addresses for ports, the display chip table, the reset code and the NMI vector were
  read again in the ROM dumps for this drawing; the rest is cited to the RetroCore emulator source
  or to a document (see [docs/SOURCES.md](docs/SOURCES.md)).

## Prerequisites

| # | Requirement | Needed for | How to check |
|---|---|---|---|
| P1 | KiCad 9 | opening the project, ERC, exporting the PDF | `kicad-cli version` (9.0.7 was used) |
| P2 | Python 3 | the documentation checker `eng/check-docs.py` | `python --version` |
| P4 | The packages in `eng/docs-site/requirements.txt` (MkDocs 1.6.1, Material 9.8.3) | building the documentation site | `mkdocs --version` |
| P3 | A PDF viewer | reading the schematic without KiCad | open `docs/TDV2200_9S-schematic.pdf` |

## Quick start

```powershell
git clone https://github.com/RetroCoreLabs/tdv2200-9s-schematics.git
cd tdv2200-9s-schematics
kicad-cli sch erc kicad\TDV2200_9S.kicad_sch
start kicad\TDV2200_9S.kicad_pro
```

Without KiCad, read [docs/TDV2200_9S-schematic.pdf](docs/TDV2200_9S-schematic.pdf).

## Building from source

There is nothing to compile. After changing a sheet, check it and export the PDF again:

```powershell
# from the repository root
kicad-cli sch erc --severity-all kicad\TDV2200_9S.kicad_sch
kicad-cli sch export pdf -o docs\TDV2200_9S-schematic.pdf kicad\TDV2200_9S.kicad_sch
python eng\gen_sheet_pages.py --svg
python eng\check-docs.py
```

The documentation site (MkDocs Material, published to GitHub Pages by
`.github/workflows/docs.yml`) builds with:

```powershell
pip install -r eng\docs-site\requirements.txt
mkdocs build --strict -f eng\docs-site\mkdocs.yml -d <a folder outside the checkout>
```

The block symbols live in the project library `kicad/TDV2200_9S.kicad_sym` and are also embedded
in each sheet. A bus is drawn as one line (for example `TD720_A0-A15`). Pin numbers are hidden
because they are drawing numbers, not chip pins.

## Current limitations

- **Not traced from hardware.** Every block shows what a part does, as the firmware proves it.
  Chip types, pin numbers, values and connector pinouts are drawn only where a source shows them.
- **Designators.** U61 and U53 are the board's real designators (from the ROM labels). `BLK`
  numbers are drawing numbers only.
- **Photo readings not re-checked.** The Z80 marking (SGS Z8400BB1), the display chip marking
  (Hitachi HD46505RP-2), "no crystal on the board" and the cable name J2 come from one photo,
  recorded in the RetroTerm repository; the photo is not in any repository.
- **What is NOT KNOWN**, each drawn as a box: the Z80 clock, NMI and reset sources; the memory and
  I/O decode parts; the RAM and picture memory chips; what control latch bits 3-7 and port C0 drive;
  how the display chip's refresh address reaches the picture memory; dot shift-out and how the
  picture is mixed with the text; the link latch parts and their status gates; the light pen
  connector, circuit and status bit 4; what latches the port 60 bits; the 9 S main board's decode
  of ports 80/90; where the graphics video joins the main board; the job of U9.
- **Reconstructed, not from hardware:** the meaning of port 60's bits, worked backwards from the
  firmware's arithmetic.

## About the TDV 2200/9 S

Tandberg Data's TDV 2200 was a display terminal of the early 1980s, built around an
Intel 8085. The TDV 2200/9 S version was made for Norsk Data's NOTIS office programs and was sold by
Norsk Data as the ND-320. With the TD720 graphics board fitted it also draws Tektronix 4010/4014
pictures; Tandberg showed the "TDV 2200S graphics display terminal" at SIGGRAPH 1985. Today it is
of interest to people keeping these machines and their software running, and to the emulators
that run its original firmware. Reference: [SIGGRAPH 1985 exhibitor listing, Tandberg Data](https://history.siggraph.org/?p=185307).

## Documentation

- [docs/SOURCES.md](docs/SOURCES.md) - every fact on every sheet and the firmware address or file
  that proves it.
- [docs/TDV-MODELS-COMPARED.md](docs/TDV-MODELS-COMPARED.md) - the TDV 2200, 2200/9, 2200/9 S, 2215
  and 1200 side by side, every cell with its source.
- [docs/sheets/](docs/sheets/index.md) - one page per sheet: the drawing, every block with its
  pins and nets, every NOT KNOWN box and the notes on the sheet. Written by
  `eng/gen_sheet_pages.py` from the KiCad files.
- [docs/TDV2200_9S-schematic.pdf](docs/TDV2200_9S-schematic.pdf) - all seven sheets, exported
  from KiCad.
- [kicad/](kicad/) - the KiCad 9 project.

## Related repositories and sources

Each line says what it holds and whether it is about the **9 S** or an **earlier** TDV 2200 board.
URLs were checked on 24 December 2026 (HTTP 200 unless a note says otherwise).

### Repositories

| Where | What it holds | Board |
|---|---|---|
| [RetroCoreLabs/RetroTerm](https://github.com/RetroCoreLabs/RetroTerm) | Terminal program that emulates the TDV 2200 family in software. Its `docs/spec/TDV2200/TDV2200-GRAPHIC-OPTION-TD720.md` is the main write-up of the graphics board; `docs/spec/TDV1200/ROM/TDV2200-9S-FIRMWARE-FINDINGS.md` and `ghidra-command-lists.md` hold the main board firmware readings; `docs/BUGS.md` (B59, B65, B69 and others) holds the graphics board findings and the photo readings | 9 S |
| [RetroCoreLabs/ndtermx](https://github.com/RetroCoreLabs/ndtermx) | "TDV 2200 and TDV 2215 emulators in TypeScript" (its own description); the old name RetroTermWeb redirects here | 9 S and 2215 |
| RetroCore (private, on Azure DevOps; no public URL) | Emulator that runs the real 9 S firmware on an emulated 8085 and the real TD720 firmware on an emulated Z80. The graphics board model in `Nuget/RetroCore.Machines.TDV2200/src/` (`Td720GraphicsBoard.cs`, `Td720Memory.cs`, `Td720Ports.cs`, `Td720Link.cs`, `Td720MainPorts.cs`, `Td720LightPen.cs`, `Tdv2200CombinedDisplay.cs`, `TDV2200Machine.cs`) is the main source of this drawing | 9 S |
| [tingox/tandberg-tdv2200-series](https://gitlab.com/tingox/tandberg-tdv2200-series) (GitLab) | KiCad 5 schematics of the original TDV 2200: four main board sheets (8085, CRT 5027), keyboard, power and deflection, tube board, current loop and V.24 adapters, with notes (address map, setting up, servicing). Its main board has the 40-pin connector W10 "Extension" | earlier |
| [Supermagnum/Tandberg](https://github.com/Supermagnum/Tandberg) (folder [TDV-2200](https://github.com/Supermagnum/Tandberg/tree/main/TDV-2200)) | Public copy of the ROM archive below: Frode van der Meeren's readme, the I/O map, the PROM notes, and the ROM folders of both terminals and four keyboards | 9 S and 2215 |
| [RetroCoreLabs/NDInsight](https://github.com/RetroCoreLabs/NDInsight) | Norsk Data documentation; the NOTIS-BG product page and captures, and the GPGS-F User's Guide (its TDV 2200 graphics driver), as cited in RetroTerm's TD720 document | 9 S software |

### ROM sets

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

### Documents and manuals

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

### Photo pages and wiki links

| Link | What it shows | Board |
|---|---|---|
| [ND246-Notis-TDV2200-9S-1984.jpg](https://deskthority.net/wiki/images/f/f6/ND246-Notis-TDV2200-9S-1984.jpg) | Deskthority wiki photo of a TDV 2200/9 S NOTIS terminal (file named ND246, 1984) | 9 S |
| [TDV-2215-keyboard.jpg](https://deskthority.net/wiki/images/d/d5/TDV-2215-keyboard.jpg) | Deskthority wiki photo of a TDV 2215 keyboard (credited to Norsk Teknisk Museum) | earlier |
| [terminals-wiki: Digital Engineering](https://terminals-wiki.org/wiki/index.php/Category:Digital_Engineering) | The maker of the TD720's firmware and its other Retro-Graphics boards | maker |
| [Wikipedia: VT640](https://en.wikipedia.org/wiki/VT640) | Digital Engineering's VT100 graphics board, a sister product | maker |
| [SIGGRAPH 1985 exhibitor listing, Tandberg Data](https://history.siggraph.org/?p=185307) | "TDV 2200S graphics display terminal", Tektronix 4010/4014, 720 x 336 | 9 S |

No terminals-wiki page for Tandberg itself is cited in the archive notes, so none is listed.

## Contributing

See [.github/CONTRIBUTING.md](.github/CONTRIBUTING.md). Every new fact needs its source in
[docs/SOURCES.md](docs/SOURCES.md). Security problems go through
[.github/SECURITY.md](.github/SECURITY.md), never a public issue.

## Licence

Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0). See [LICENSE](LICENSE).
