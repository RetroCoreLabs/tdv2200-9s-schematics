# How it works

The TDV 2200/9 S is two computers in one box. The **main board** runs the terminal: it talks to the
host computer, reads the keyboard, drives the printer and shows the text on the screen. The
**TD720 graphics board** draws pictures. It has its own processor, its own program and its own
memory for the picture.

![The whole terminal: the main board between the host computer, the printer, the keyboard and the tube; the graphics board below it on a byte link.](../images/terminal-overview.svg)

*The main board does the terminal's work; the graphics board hangs off it on a byte link.*

## A few words first

- **Firmware** is the program built into a terminal. It sits in **ROM** chips (read-only memory),
  which keep their contents with the power off.
- A **port** is a numbered address that a processor uses to talk to a chip, apart from its memory.
  "Port 80" means the address 80 in hexadecimal.
- A **latch** is a chip that holds a byte until it is read or replaced.
- **Polling** means checking a status bit again and again until it changes.

## What each board does

**The main board** has an Intel 8085 processor and its firmware in two ROMs, U93 and U32. It takes
characters from the host line and puts text on the screen. When the host sends graphics commands,
the main board passes them on to the graphics board, one byte at a time.

**The graphics board** has a Z80 processor and its firmware in two ROMs, U61 and U53 (version 1.4,
by Digital Engineering, 1984). It turns the commands into dots in its picture memory, a picture of
720 x 336 dots. The firmware sets up a display chip of the 6845 type for that picture. A light pen
lets the user point at a place on the picture.

How the dots get from the picture memory to the tube, and how they are mixed with the text, is
**not known**.

## Read on

| Page | What it shows |
|---|---|
| [How the boards talk](link.md) | The two one-byte mailboxes, step by step |
| [The graphics board](graphics-board.md) | Its parts, its memory map, the real boards that have been photographed |
| [The picture memory](picture-memory.md) | Where each dot on the screen is kept |
| [Known and not known](known-and-unknown.md) | What the firmware proves, and what is still open |
