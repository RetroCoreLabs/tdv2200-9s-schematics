# tdv2200-9s-schematics

<img src="docs/assets/tdv2200-9s-schematics.svg" alt="Icon: a chip with a line drawing on it" width="72" align="right">

[![docs site](https://github.com/RetroCoreLabs/tdv2200-9s-schematics/actions/workflows/docs.yml/badge.svg)](https://github.com/RetroCoreLabs/tdv2200-9s-schematics/actions/workflows/docs.yml)
[![licence](https://img.shields.io/github/license/RetroCoreLabs/tdv2200-9s-schematics)](LICENSE)

**A schematic of the TD720 graphics board in the Tandberg TDV 2200/9 S terminal, and of how it
connects to the terminal's main board.**

[The terminal](#about-the-tdv-22009-s) · [What is here](#what-is-in-this-repository) · [Where to start](#where-to-start) · [Status](#status) · [Working with the files](#working-with-the-files) · [Licence](#licence) · [Source on GitHub](https://github.com/RetroCoreLabs/tdv2200-9s-schematics)

> [!IMPORTANT]
> **How these schematics were made.** They were drawn by AI (Claude, a model made by Anthropic)
> from reverse engineering the firmware ROMs of the two boards. They were checked by getting the
> RetroCore emulator to run the real firmware of both boards. They are a **logical** schematic:
> they show what each part does, **not** a drawing traced from a real board. No schematic of
> either board has been found. Anything marked **NOT KNOWN** is not known.
>
> A second drawing has been started the other way round: **the real board, traced from photos**
> of its two sides. It is a draft, it is not complete and nothing in it has been tested on a
> board. See [The board, traced from photos](docs/traced-board/index.md).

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
- **A draft of the real board's wiring**, traced from photos of the two sides of a TD720 board:
  all 69 chips with their own pin numbers, a KiCad project in `trace/kicad-draft/`, a PDF
  ([docs/TD720-traced-draft.pdf](docs/TD720-traced-draft.pdf)), and the program that made it,
  in `trace/`.

![The link sheet of the KiCad drawing: two one-byte latches between the main board and the graphics board, the main board's status port 90, the board side of port 40, and the two `full` flags the firmware of both boards polls, with the firmware addresses that prove them in the notes at the bottom left.](docs/images/schematic-link-sheet.png)

## Where to start

| Page | What it tells you |
|---|---|
| [How it works](docs/how-it-works/index.md) | The two boards, how they talk, and how the picture is stored, in pictures |
| [The schematics](docs/sheets/index.md) | One page per KiCad sheet: the drawing, then the details |
| [The traced board](docs/traced-board/index.md) | The real board read from photos: which chips are on it, what is traced, what is worked out, what is still open |
| [Measuring plan](docs/traced-board/measuring-plan.md) | For anyone with a board: the photos and the multimeter tests that would finish the trace |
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

- The traced draft is a separate KiCad project and is **not checked**. How many pins it covers
  is on [The traced board](docs/traced-board/index.md).

What is not known is listed on [Known and not known](docs/how-it-works/known-and-unknown.md).

## Working with the files

The tools you need, the commands to check and rebuild the drawing and these pages, and how to contribute are on [Working with the files](docs/details/working-with-the-files.md).

## Current limitations

- **The seven sheets are not traced from a board.** Chip types, pin numbers, values and connector
  pinouts are drawn only where a source shows them. The trace from photos is a separate draft
  that covers a little over half of the chip pins; none of it is in the seven sheets yet.
- **Designators.** U61 and U53 are the board's real names for its ROM sockets (from the ROM
  labels). `BLK` numbers are drawing numbers only.
- **Photo readings not checked again.** Some part markings come from one photo of Ronny Hansen's
  board, recorded in the RetroTerm repository; the photo is not in any repository. See
  [The graphics board](docs/how-it-works/graphics-board.md#the-real-boards).

## Licence

Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0). See [LICENSE](LICENSE).
