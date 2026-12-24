# The picture memory

The picture is 720 dots across and 336 dot lines down. Each dot is one bit: on or off. The bits are
kept in four banks of 8 KB, and the Z80 sees one bank at a time through the window at C000-DFFF.

![From a dot to a bit: lines go to banks 0, 1, 2, 3 in turn; the byte is 96 times line divided by 4, plus x divided by 8; the leftmost dot is bit 7.](../images/dot-to-memory.svg)

*Three steps find any dot: the bank, the byte in the bank, the bit in the byte.*

## The three steps

Count the dot lines from the top, starting at 0. Count `x` across, starting at 0. Divisions throw
the remainder away.

1. **The bank** is the line number AND 3, which is the remainder after dividing by 4. Line 0 is in
   bank 0, line 1 in bank 1, line 2 in bank 2, line 3 in bank 3, and line 4 is in bank 0 again.
2. **The byte** inside the bank is 96 x (line / 4) + x / 8. Each dot line takes 96 bytes.
3. **The bit** inside the byte: the leftmost of its eight dots is bit 7, the rightmost bit 0.

**An example.** The dot at line 6, x 10: bank 6 AND 3 = 2; byte 96 x 1 + 1 = 97, which is address
C000 + 97 = C061 in the window; bit 7 - (10 AND 7) = 5.

So the Z80 reaches that dot with bank 2 chosen in port 00 (bits 0 and 1 set to 2), at address
C061, bit 5.

## One detail about x

`x` above is counted in the picture memory. The first dot shown on screen is 11, 19 or 33 columns in.
The firmware keeps that offset in its RAM at F2BB, and picks it together with one of three screen
timings at start (see
[Starting up](graphics-board.md#starting-up)).

## Where this comes from

The plot routine at 09DC in U61, and the RetroCore emulator's `Td720Memory.cs` and
`Tdv2200CombinedDisplay.cs`, which draw the picture from the four banks this way. The 720 x 336
size is the size the RetroCore display and light pen use (dots 0-719 across, lines 0-335). See
[Sources](../SOURCES.md#td720_display---display-chip-and-picture-memory) and the sheet
[Display chip and picture memory](../sheets/td720_display.md).
