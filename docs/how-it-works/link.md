# How the boards talk

The two boards pass bytes through two **mailboxes**. Each holds one byte and a flag that says
whether it is full.

![Two one-byte mailboxes between the main board (ports 80 and 90) and the graphics board (ports 40 and 20).](../images/mailboxes.svg)

*Each side writes and reads its data port, and checks its status port to see whether it may.*

| Board | Data port | Status port |
|---|---|---|
| Main board (8085) | 80 | 90 |
| Graphics board (Z80) | 40 | 20 |

## One byte, main board to graphics board

![Sequence: the main board reads port 90 until bit 1 is set and writes port 80; the mailbox is full; the graphics board reads port 20 until bit 6 is set and reads port 40; the mailbox is empty and port 90 bit 1 is set again.](../images/flow-main-to-graphics.svg)

*The main board waits for bit 1, the graphics board for bit 6.*

## One byte, graphics board to main board

![Sequence: the graphics board reads port 20 until bit 5 is set and writes port 40; the mailbox is full; the main board reads port 90 until bit 0 is set and reads port 80; the mailbox is empty and port 20 bit 5 is set again.](../images/flow-graphics-to-main.svg)

*The same the other way: bit 5 on the graphics board, bit 0 on the main board.*

## A whole exchange

![Sequence: the host sends US ESC " 1 7 h; the main board passes 1F, then 82h and each byte; the graphics board answers every byte with 87h, then sends its name and CR, which the main board passes to the host.](../images/flow-identify-exchange.svg)

*The host asks "who are you?"; every byte the main board passes is answered with 87h, "ready".*

## The four routines

![Flowcharts of the four link routines: main board send 96E2 and take 96D0, graphics board take 0C38 and send 0C52.](../images/flow-wait-loops.svg)

*What each firmware routine does. Neither side is interrupted; each one keeps reading a status port.*

## Details

**Codes on the link.** The main board sends a host byte in graphics mode as two bytes: 82h, then
the byte with bit 7 cleared (U32 97A9). The US that starts graphics mode goes over as a plain 1F
(U93 26FA). After every byte it sends, the main board stays in the loop at 9700 until the
graphics board sends 87h. In that loop a byte below 80h goes straight to the host line (00C4). A
byte of 80h or more runs one of eight handlers in the table at 9729, chosen by its low three bits:
the one for 87h only ends the wait (977F), and 84h homes the cursor and erases the text screen
(9754). The graphics board
sends 87h (0C47) the first time it waits for a byte after taking one, and keeps a mark at F012
so it sends it only once.

**Only with graphics set up.** Every main board link routine first checks that set-up byte 0Bh
(RAM 5953) holds the letter `G`. With `G` set and no graphics board fitted, the loop at 9700
waits for ever.

**The mailboxes are a model, not parts seen on a board.** Two one-byte latches, each with a
"full" flag, are the least hardware that gives the four status bits the firmware tests. The real
chips, and the gates that make the status bits, are **not known**.

**Where this comes from.** The status bits were read in both ROMs: the main board's U32 at 96D6,
96DF, 96E9 and 96F1, and the graphics board's U61 at 0C33, 0C3D, 0C52 and 0C59. The codes were
read in the same dumps at U93 26FA, U32 9700-977F and 97A9, and U61 0C2C-0C5A. The drawing is on
the sheets [Byte link to the main board](../sheets/td720_link.md) and
[The main board's side](../sheets/main_board_interface.md); every address is listed in
[Sources](../SOURCES.md#td720_link---byte-link-to-the-main-board).
