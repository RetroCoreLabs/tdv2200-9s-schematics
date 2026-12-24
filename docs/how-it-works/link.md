# How the boards talk

The two boards pass bytes through two **mailboxes**. Each mailbox holds one byte and one flag that
says whether it is full. One mailbox carries bytes from the main board to the graphics board; the
other carries them back.

![Two one-byte mailboxes between the main board (ports 80 and 90) and the graphics board (ports 40 and 20).](../images/mailboxes.svg)

*Each side writes and reads its data port, and checks its status port to see whether it may.*

Each board has two ports for the link:

| Board | Data port | Status port |
|---|---|---|
| Main board (8085) | 80 | 90 |
| Graphics board (Z80) | 40 | 20 |

Neither side is interrupted when a byte arrives. Both keep checking their status port
(polling) until the bit they wait for is set.

## A byte from the main board to the graphics board

1. The main board reads port 90. When **bit 1** is set, the graphics board can take a byte.
2. The main board writes the byte to port 80. It lands in the mailbox, which is now full.
3. The graphics board reads port 20. When **bit 6** is set, a byte is waiting.
4. The graphics board reads port 40 and gets the byte. The mailbox is empty again, so bit 1 of
   port 90 is set again.

## A byte from the graphics board to the main board

1. The graphics board reads port 20. When **bit 5** is set, it may send.
2. The graphics board writes the byte to port 40. The mailbox is now full.
3. The main board reads port 90. When **bit 0** is set, a byte is waiting.
4. The main board reads port 80 and gets the byte. The mailbox is empty again, so bit 5 of
   port 20 is set again.

Because each mailbox holds only one byte, the faster side always waits for the slower one.

## Two things to know

- **The main board only uses the link when the terminal is set up for graphics.** Every one of its
  link routines first checks that set-up byte 0Bh holds the letter `G`. With `G` set and no
  graphics board fitted, the main firmware waits for ever.
- **The mailboxes are a model, not parts seen on a board.** Two one-byte latches, each with a
  "full" flag, are the least hardware that gives the four status bits the firmware tests. The real
  chips, and the gates that make the status bits, are **not known**.

## Where this comes from

The four status bits were read in both ROMs: the main board's U32 at 96D6, 96DF, 96E9 and 96F1,
and the graphics board's U61 at 0C33, 0C3D, 0C52 and 0C59. The drawing is on the sheets
[Byte link to the main board](../sheets/td720_link.md) and
[The main board's side](../sheets/main_board_interface.md); every address is listed in
[Sources](../SOURCES.md#td720_link---byte-link-to-the-main-board).
