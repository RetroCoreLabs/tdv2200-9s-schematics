# tdv2200-9s-schematics

[![docs site](https://github.com/RetroCoreLabs/tdv2200-9s-schematics/actions/workflows/docs.yml/badge.svg)](https://github.com/RetroCoreLabs/tdv2200-9s-schematics/actions/workflows/docs.yml)
[![licence](https://img.shields.io/github/license/RetroCoreLabs/tdv2200-9s-schematics)](LICENSE)

**A schematic of the TD720 graphics board in the Tandberg TDV 2200/9 S terminal, and of how it
connects to the terminal's main board.**

[The terminal](#about-the-tdv-22009-s) · [What is here](#what-is-in-this-repository) · [Where to start](#where-to-start) · [Status](#status) · [Quick start](#quick-start) · [Licence](#licence)

> [!IMPORTANT]
> **How these schematics were made.** They were drawn by AI (Claude, a model made by Anthropic)
> from reverse engineering the firmware ROMs of the two boards. They were checked by getting the
> RetroCore emulator to run the real firmware of both boards. They are a **logical** schematic:
> they show what each part does, **not** a drawing traced from a real board. No schematic of
> either board has been found. Anything marked **NOT KNOWN** is not known.

![Overview: the main board between the host computer, the printer, the keyboard and the tube; the TD720 graphics board below it on a byte link, with its own Z80, firmware, picture memory, display chip and light pen.](docs/images/terminal-overview.svg)

## About the TDV 2200/9 S

The TDV 2200 is a family of display terminals made by Tandberg Data from the early 1980s. The
TDV 2200/9 S version (1984-1985) was made for Norsk Data's NOTIS office programs, and Norsk Data sold
it as the **ND320**. Its main board runs on an Intel 8085 processor. Tandberg showed it as the
"TDV 2200S graphics display terminal" at SIGGRAPH 1985
([exhibitor listing](https://history.siggraph.org/?p=185307)).

An extra board, the **TD720 graphics board**, lets the terminal draw pictures: charts and line
drawings in the style of the Tektronix 4010 and 4014 terminals, on a picture of **720 x 336 dots**.
The first version of the board was made by Digital Engineering, Inc. in the USA and called
"Retro-Graphics" (1984); a later version was made by Tandberg Data. The board has its own Z80
processor and firmware, and passes bytes to and from the main board one at a time.

## What is in this repository

- **A KiCad 9 project** of seven sheets: the graphics board's processor and memory, its ports, its
  display chip and picture memory, the link to the main board, the light pen, and the main board's
  end of the link.
- **A PDF of all seven sheets**, for reading without KiCad:
  [docs/TDV2200_9S-schematic.pdf](docs/TDV2200_9S-schematic.pdf).
- **These pages**, which explain the drawing in plain words, and list where every fact comes from.

## Where to start

| Page | What it tells you |
|---|---|
| [How it works](docs/how-it-works/index.md) | The two boards, how they talk, and how the picture is stored, in pictures |
| [The schematics](docs/sheets/index.md) | One page per KiCad sheet: the drawing, then the details |
| [Models compared](docs/TDV-MODELS-COMPARED.md) | The TDV 2200, 2200/9, 2200/9 S, 2215 and 1200 side by side |
| [Sources](docs/SOURCES.md) | Every fact on the drawing and the firmware address or file that proves it |
| [Other sources](docs/details/related-sources.md) | Related repositories, ROM sets, manuals and photos |

## Status

No tagged release yet. Checked on 24 December 2026:

- Seven sheets (a top sheet and six sub-sheets), 32 blocks, 56 named nets.
- KiCad 9.0.7 electrical rules check (`kicad-cli sch erc`): **0 errors, 0 warnings**.
- The firmware addresses for the ports, the display chip settings, the reset code and the NMI
  vector were read again in the ROM dumps for this drawing. The rest is cited to the RetroCore
  emulator source or to a document.

What is not known is listed on [Known and not known](docs/how-it-works/known-and-unknown.md).

## Quick start

| What you need | For | How to check |
|---|---|---|
| KiCad 9 | opening the project, the rules check, the PDF | `kicad-cli version` (9.0.7 was used) |
| Python 3 | the documentation checker `eng/check-docs.py` | `python --version` |
| The packages in `eng/docs-site/requirements.txt` (MkDocs 1.6.1, Material 9.8.3) | building these pages | `mkdocs --version` |
| A PDF viewer | reading the schematic without KiCad | open `docs/TDV2200_9S-schematic.pdf` |

```powershell
git clone https://github.com/RetroCoreLabs/tdv2200-9s-schematics.git
cd tdv2200-9s-schematics
kicad-cli sch erc kicad\TDV2200_9S.kicad_sch
start kicad\TDV2200_9S.kicad_pro
```

## Building from source

There is nothing to compile. After changing a sheet, check it, export the PDF and the drawings
again, and write the sheet pages again:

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

The block symbols are in the project library `kicad/TDV2200_9S.kicad_sym` and are also stored in
each sheet. A bus is drawn as one line (for example `TD720_A0-A15`). Pin numbers are hidden,
because they are drawing numbers, not chip pins.

## Current limitations

- **Not traced from a board.** Chip types, pin numbers, values and connector pinouts are drawn only
  where a source shows them.
- **Designators.** U61 and U53 are the board's real names for its ROM sockets (from the ROM
  labels). `BLK` numbers are drawing numbers only.
- **Photo readings not checked again.** Some part markings come from one photo of Ronny Hansen's
  board, recorded in the RetroTerm repository; the photo is not in any repository. See
  [The graphics board](docs/how-it-works/graphics-board.md#the-real-boards).

## Contributing

See [.github/CONTRIBUTING.md](.github/CONTRIBUTING.md). Every new fact needs its source in
[docs/SOURCES.md](docs/SOURCES.md). Security problems go through
[.github/SECURITY.md](.github/SECURITY.md), never a public issue.

## Licence

Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0). See [LICENSE](LICENSE).
