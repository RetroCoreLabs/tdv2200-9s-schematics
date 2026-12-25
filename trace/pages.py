"""Write the three documentation pages about the traced board, from the trace's own files.

    python pages.py                     write docs/traced-board/*.md
    python pages.py --svg               also export the draft drawing with kicad-cli (needs KiCad 9):
                                        docs/traced-board/svg/*.svg and docs/TD720-traced-draft.pdf
    python pages.py --check             write nothing; exit 1 if a page is not what the files in
                                        trace/ give (the build server runs this on every push)

The pages:
    index.md            what the trace found, how much of the board it covers, the drawing
    chips.md            every chip, pin by pin: the net, how it is known, what else is on it
    measuring-plan.md   for someone with a board: the photos that would help, and every join to
                        test with a multimeter, in the order that settles the most

Everything with a number in it is read from board.txt, the pin tables, out/nets-draft.txt and the
three lists of inferred joins. A sentence that says "traced" about named pins is checked here
against the traced nets: if the build no longer gives that join, this program stops and says
which sentence is no longer true. Run it after every kicad_sheets.py run.

Nothing here decides anything about the board.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pcbtrace import read_board, read_chips                      # noqa: E402
from kicad_sheets import PROJECT, machine_name, read_nets, read_sheets   # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "docs", "traced-board")
NL = chr(10)

# What each chip type is, in a few plain words. Keyed by the number of a 74-series part, or by
# the whole type for the others. From the parts' data sheets.
WHAT = {
    "00": "four NAND gates, two inputs each", "02": "four NOR gates, two inputs each",
    "04": "six inverters", "08": "four AND gates, two inputs each",
    "10": "three NAND gates, three inputs each", "30": "one NAND gate with eight inputs",
    "32": "four OR gates, two inputs each", "86": "four exclusive-OR gates",
    "74": "two D flip-flops", "109": "two J-K flip-flops", "123": "two one-shot timers",
    "138": "decoder: three select inputs, eight outputs",
    "153": "two selectors, each picks one of four inputs",
    "157": "four selectors, each picks one of two inputs", "161": "four-bit counter",
    "166": "eight-bit shift register, loaded in parallel, shifted out one bit at a time",
    "244": "eight buffers whose outputs can be switched off",
    "273": "eight flip-flops with a common clock and clear",
    "367": "six buffers whose outputs can be switched off",
    "373": "eight latches whose outputs can be switched off",
    "374": "eight flip-flops whose outputs can be switched off",
    "MK3880N-4": "Z80 processor (Mostek)", "27128": "EPROM, 16 KB",
    "HD46505SP": "display controller (Hitachi's 6845)",
    "D41416C-15": "dynamic memory, 16,384 x 4 bits (NEC)",
    "N82S123": "PROM, 32 x 8 bits (Signetics)",
}

# The reasons of the inferred joins, short. The full texts are at the top of inferred.txt.
REASON = {
    "B1": "The Z80 runs the program in the two EPROMs, so their data and address pins are on the Z80's.",
    "B9": "The port decoder's third select input: the firmware's port numbers differ in A5, A6 and A7, and A6 and A7 are traced to it.",
    "B3": "Picture memory: a track is seen going in under the memory chip above, towards the pin with the same number.",
    "B4": "Picture memory: a track is seen ending under the memory chip below, beside the pin with the same job.",
    "B7": "The second memory pair (U16 above U25): tracks are seen going in under the other chip, towards the pin with the same number.",
    "B5": "A track goes in under a narrow chip between two pins and one comes out between the same two pins on the other side.",
    "B8": "A track ends under a chip on one of four pins, and the pin rules forbid three of them.",
    "B11": "Address choosers of the picture memory: the rule seen on two of them (input 3 takes refresh line n, input 2 line n+6), applied to three more.",
    "B10": "Two chips wired pin for pin where a track is seen are taken to be wired the same way in the rest.",
    "B6": "The two nets run together only at a looser copper setting. Nothing else speaks for the join: the weakest kind.",
    "B2": "Supply pins: every chip's +5 V pin is on +5 V and its ground pin on ground.",
}
REASON_ORDER = ["B1", "B9", "B3", "B4", "B7", "B5", "B8", "B11", "B10", "B6", "B2"]

# The order the chips come in where a list is long: the ones the rest hangs on first.
FIRST = ["U47", "U53", "U61", "U29", "U59", "U60", "U46", "U52", "U23", "U16", "U25",
         "U43", "U44", "U49", "U50", "U38", "U42", "U48", "U55"]


def nice(name):
    """A pin name as plain text: KiCad writes a bar as ~{X} and a small digit as _{6}."""
    name = re.sub(r"~\{([^}]*)\}", r"/\1", name).replace("//", "/")      # R/~{W} is R/W
    name = re.sub(r"_\{([^}]*)\}", r"\1", name)
    return "" if name == "~" else name


def ref_key(ref):
    m = re.match(r"([A-Z]+)(\d+)", ref)
    return (m.group(1), int(m.group(2)))


def pin_key(pin):
    ref, num = pin.split("-")
    m = re.match(r"([A-Z]*)(\d+)", num)
    return ref_key(ref) + (m.group(1), int(m.group(2)))


class Board:
    """Everything the pages need, read once."""

    def __init__(self):
        parts, points = read_board()
        tables = read_chips()
        self.chips = sorted((c["ref"] for c in parts), key=ref_key)
        self.printed = {c["ref"]: c["type"] for c in parts}          # as in board.txt, with ?( )
        self.type = {c["ref"]: c["type"].strip("?()") for c in parts}
        self.pins = {c["ref"]: c["pins"] for c in parts}
        self.table = {ref: tables.get(self.type[ref], {}) for ref in self.chips}
        self.other = {}                                               # connectors, packs: ref -> pads
        for name, _x, _y in points:
            ref, pad = name.split("-")
            if pad not in self.other.setdefault(ref, []):
                self.other[ref].append(pad)
        self.traced = {}                                              # pin -> N name (nets of 2+ pins)
        self.members = {}                                             # N name -> pins
        for line in open(os.path.join(HERE, "out", "nets-draft.txt")):
            m = re.match(r"(N\d+) \((\d+) pins.*?\): (.*)", line)
            if m and int(m.group(2)) > 1:
                self.members[m.group(1)] = m.group(3).split()
                for p in self.members[m.group(1)]:
                    self.traced[p] = m.group(1)
        self.net_of, self.inferred, self.problems = read_nets()
        self.on_net = {}
        for p, n in self.net_of.items():
            self.on_net.setdefault(n, []).append(p)
        self.lines = []                                               # (name, pins, reason, file)
        for fn in ("inferred.txt", os.path.join("out", "under-chip-joins.txt"), os.path.join("out", "faint-joins.txt")):
            path = os.path.join(HERE, fn)
            if os.path.exists(path):
                for line in open(path, encoding="utf-8"):
                    line = line.split("#")[0].strip()
                    if line:
                        f = [s.strip() for s in line.split("|")]
                        self.lines.append((f[0], f[1].split(), f[2], fn))
        self.reason = {}                                              # pin -> reason of the line that holds it
        for _name, pins, reason, _fn in self.lines:
            for p in pins:
                for q in self.members.get(self.traced.get(p), [p]):
                    self.reason.setdefault(q, reason)

    def name(self, pin):
        ref, num = pin.split("-")
        t = self.table.get(ref, {})
        return nice(t[num][0]) if num in t else ""

    def kind(self, pin):
        ref, num = pin.split("-")
        t = self.table.get(ref, {})
        return t[num][1] if num in t else ""

    def show(self, pin):
        """U47-14 (D0)"""
        n = self.name(pin)
        return "%s (%s)" % (pin, n) if n else pin

    def status(self, pin):
        if pin in self.inferred:
            return "inferred"
        return "traced" if pin in self.net_of else "none"

    def pin_named(self, ref, name):
        """The pin of a chip that carries this name. Stops if the chip has none or more than one."""
        hits = [n for n, (nm, _k) in self.table[ref].items() if nice(nm) == name]
        if len(hits) != 1:
            sys.exit("pages.py: %s has %d pins named %s" % (ref, len(hits), name))
        return "%s-%s" % (ref, hits[0])

    def T(self, *pins):
        """These pins are on ONE TRACED net: the text that names them. Stops if they are not."""
        nets = {self.traced.get(p) for p in pins}
        if len(nets) != 1 or None in nets:
            sys.exit("pages.py: a sentence says these are traced to each other, and the build does not give that: " + " ".join(pins))
        return ", ".join(self.show(p) for p in pins)

    def I(self, *pins):
        """These pins are on one net of the drawing and at least one hangs on it by inference."""
        nets = {self.net_of.get(p) for p in pins}
        if len(nets) != 1 or None in nets or not any(p in self.inferred for p in pins):
            sys.exit("pages.py: a sentence says these are joined by inference, and the lists do not give that: " + " ".join(pins))
        return ", ".join(self.show(p) for p in pins)

    def what(self, ref):
        ty = self.type[ref]
        if ty in WHAT:
            return WHAT[ty]
        m = re.match(r"N?74(?:LS|ALS|AS|S|F)?(\d+)$", ty)
        return WHAT.get(m.group(1), "") if m else ""

    def printed_type(self, ref):
        p = self.printed[ref]
        m = re.match(r"\?\((.*)\)$", p)
        return "%s (print not readable on this board; the type printed on the version A board in the same place)" % m.group(1) if m else p

    def chip_pins(self, ref):
        return ["%s-%d" % (ref, n) for n in range(1, self.pins[ref] + 1)]

    def ordered_chips(self):
        return FIRST + [r for r in self.chips if r not in FIRST]


def counts(b):
    """(chip pins, traced, inferred, with no net)"""
    t = i = n = 0
    for ref in b.chips:
        for p in b.chip_pins(ref):
            s = b.status(p)
            t += s == "traced"
            i += s == "inferred"
            n += s == "none"
    return t + i + n, t, i, n


STALE = []                                       # --check: the pages that are not what the files give


def write(name, lines):
    text = NL.join(lines) + NL
    path = os.path.join(OUT, name)
    if "--check" in sys.argv:
        # read in text mode, so a checkout with other line endings compares equal
        if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
            STALE.append(name)
        return
    os.makedirs(OUT, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


HEAD = "<!-- generated by trace/pages.py from the files in trace/; change those and run it again -->"


# ---------------------------------------------------------------------------- index.md
def page_index(b):
    total, traced, inferred, none = counts(b)
    sheets = read_sheets()
    T, I = b.T, b.I
    z = lambda name: b.pin_named("U47", name)               # a Z80 pin by its name
    out = ["# The board, traced from photos", "", HEAD, "",
           "The schematic in this repository was drawn from the firmware. It shows what each part of "
           "the TD720 graphics board does, and leaves a box marked NOT KNOWN wherever the firmware cannot "
           "say which chips do the job. This page is the other half: the real board, read from "
           "photos of its two sides, chip by chip and track by track.",
           "",
           "> [!IMPORTANT]",
           "> **This is a draft and it is not complete.** It was made by a program that finds the copper",
           "> in two photos, and the photos are not sharp enough to follow every track. Of the %d chip" % total,
           "> pins on the board, %d have a traced net, %d more have a net that is worked out and marked" % (traced, inferred),
           "> **inferred**, and %d have none yet. No join has been tested on a real board. The" % none,
           "> [measuring plan](measuring-plan.md) lists the tests that will settle it.",
           "",
           "## The three kinds of join", "",
           "| Kind | What it means | On the drawing |", "|---|---|---|",
           "| **Traced** | The program followed copper from one pad to the other on a photo, and the join breaks no rule about what the pins are (two outputs on one line, +5 V on ground, and so on). | a label on the pin |",
           "| **Inferred** | Not seen. Worked out from what the chips are, from the firmware, or from a track that disappears under a chip. Each one has a written reason and is on the list for the multimeter. | a label with the word *inferred* beside it |",
           "| **No net** | Nothing is known about where the pin goes. Most of these tracks reach their pad from under the chip, where no photo shows them. | an open pin |",
           "",
           "A traced join can still be wrong: two inputs joined by mistake break no rule. Only a few "
           "nets have been checked by eye.",
           "",
           "## The board", "",
           "Tandberg part number 965660, printed \"TDG 2200S GRAPHICS BOARD 965660 REV L07\": the later of "
           "the two versions of the board, made by Tandberg Data. It has two copper layers, %d chips, "
           "four connectors (J1, J2, J4, J5), six resistor packs, 13 resistors, 57 capacitors, one "
           "transistor and 23 strap pins. The photos are on the Norsk Data hardware pages, on the page "
           "\"965660 TDV 2200S Graphics board\"; they are not copied into this repository." % len(b.chips),
           "",
           "| Chip | Type printed on it | What that is | Pins | Traced | Inferred | No net |", "|---|---|---|---|---|---|---|"]
    for ref in b.chips:
        st = [b.status(p) for p in b.chip_pins(ref)]
        out.append("| [%s](chips.md#%s) | %s | %s | %d | %d | %d | %d |"
                   % (ref, ref.lower(), b.printed_type(ref), b.what(ref), len(st),
                      st.count("traced"), st.count("inferred"), st.count("none")))
    out += ["",
            "Every pin of every chip, with its net, is on [Every chip, pin by pin](chips.md).",
            "",
            "## What the trace shows", "",
            "Each line below names the pins. \"Traced\" means the program followed the copper between "
            "exactly these pins. Pin numbers are the chip's own; the name in brackets is the pin's name "
            "in the data sheet.",
            "",
            "### The processor and its program", "",
            "- U47 is a Mostek MK3880N-4, a Z80. U53 and U61 are 27128 EPROMs (printed MBM27128-30 and "
            "P27128A) with paper labels \"965786-2.1 U53-1AC7\" and \"965786 2.1-U61\". The firmware drawing "
            "was made from a ROM set labelled 067141 and 067142; whether the two sets hold the same "
            "program is not known.",
            "- The eight data lines and fourteen address lines from the Z80 to the two EPROMs are "
            "**inferred**: a Z80 cannot run the program any other way. On the solder side the Z80's "
            "address lines run to the address choosers of the picture memory instead (below).",
            "- The Z80's interrupt input is traced to a pad of the cable plug to the main board: %s.%s"
            % (T(z("/INT"), "J2-L18"),
               " At a looser copper setting that net runs together with +5 V, which would mean the "
               "interrupt input is tied off and the pad is a supply pin of the cable. Not settled."
               if b.net_of.get(z("/INT")) == "+5V" and z("/INT") in b.inferred else ""),
            "",
            "### The port decoder is U29", "",
            "The firmware uses the ports 00, 20, 40, 60, C0 and E0/E1. These numbers differ only in the "
            "address lines A5, A6 and A7.",
            "",
            "- Traced: %s." % T(z("A6"), "U29-2"),
            "- Traced: %s." % T(z("A7"), "U29-3"),
            "- Inferred: %s." % I(z("A5"), "U29-1"),
            "- Traced: %s. U59 holds eight bits and is loaded by the decoder's output 0, which is port "
            "00 when A5 is on pin 1: the firmware's control latch." % T("U29-15", "U59-11"),
            "- Two data inputs of U59 are traced to data pins of EPROM U61, which are the Z80's data "
            "lines: %s; %s." % (T("U59-3", "U61-18"), T("U59-8", "U61-15")),
            "- Traced, and not understood: %s. That puts a decoder output on a data input of a register."
            % T("U29-12", "U8-17"),
            "",
            "### An input port on the data lines: U60", "",
            "U60 has six buffers whose outputs can be switched off. Five of its outputs are traced to "
            "data pins of EPROM U61, output n on data line n-1:",
            "",
            "- %s" % T("U60-3", "U61-11"), "- %s" % T("U60-5", "U61-12"), "- %s" % T("U60-9", "U61-15"),
            "- %s" % T("U60-11", "U61-16"), "- %s" % T("U60-13", "U61-17"),
            "",
            "The sixth, pin 7, is entered on D2 as inferred. Which port U60 is, and what its inputs "
            "read, is not traced.",
            "",
            "### The link to the main board: U46 and U52 on plug J2", "",
            "The firmware reads and writes one byte at port 40. U46 and U52 each hold eight bits.",
            "",
            "- Inputs of U46 are traced to pads of J2: %s; %s; %s; %s; %s; %s."
            % (T("U46-3", "J2-R17"), T("U46-4", "J2-R16"), T("U46-8", "J2-R15"), T("U46-13", "J2-L15"),
               T("U46-14", "J2-L14", "J2-R14"), T("U46-18", "J2-R13")),
            "- An output of U52 is traced onto the same pad as the matching input of U46: %s. Another "
            "output: %s." % (T("U52-6", "U46-7", "J2-L16"), T("U52-2", "J2-L17")),
            "- U46 is clocked by a gate: %s." % T("U46-11", "U20-6"),
            "",
            "So U52 sends and U46 receives on the same eight lines of the cable. The other bits are "
            "entered as inferred. The pads of J2 are numbered by where they lie (L1 to L20 down the "
            "left column, R1 to R20 down the right), not by the plug's own pin numbers.",
            "",
            "### The picture memory: U43, U44, U49, U50", "",
            "Four chips of 16,384 x 4 bits are 32 KB: the firmware's four banks of 8 KB. A chip of this "
            "kind takes its address in two halves on the same eight pins, a row and then a column. So "
            "each address pin needs a choice of four: row or column, from the Z80 or from the display "
            "chip. U38, U42, U48 and U55 are four chips with two such choosers each.",
            "",
            "- Refresh address lines of the display chip U23, traced to chooser inputs: %s; %s; %s; %s; %s; %s; %s."
            % (T("U23-4", "U38-13"), T("U23-10", "U38-12"), T("U23-5", "U42-3"), T("U23-12", "U42-12"),
               T("U23-7", "U48-3"), T("U23-13", "U48-4"), T("U23-14", "U48-12")),
            "- Address lines of the Z80, traced to chooser inputs: %s; %s; %s; %s."
            % (T(z("A1"), "U38-6"), T(z("A7"), "U38-5"), T(z("A8"), "U38-10"), T(z("A4"), "U42-11")),
            "- Chooser outputs, traced to resistor packs beside the memory: %s; %s."
            % (T("U42-9", "RP4-8"), T("U48-7", "RP5-2")),
            "- Memory data pins are traced to the inputs of two eight-bit registers, U56 and U57, "
            "which share one clock: %s; %s; %s; %s."
            % (T("U49-2", "U57-13"), T("U49-3", "U56-13"), T("U43-2", "U57-17"), T("U56-11", "U57-11")),
            "- From a register to a shift register, and out of it: %s; %s. U65 and U66 are the two "
            "shift registers that turn eight dots into a stream." % (T("U57-9", "U66-5"), T("U66-13", "U67-12")),
            "",
            "The address and control lines the four chips share are inferred from tracks that go in "
            "under the chips (reasons B3 and B4 in the measuring plan).",
            "",
            "### A second memory, on the display chip's data pins: U16 and U25", "",
            "- Traced: %s; %s; %s; %s." % (T("U23-29", "U16-2"), T("U23-28", "U16-3"), T("U23-27", "U16-15"), T("U23-31", "U25-15")),
            "- U16 gets its column strobe from a flip-flop, and U25 its write line from a gate: %s; %s."
            % (T("U6-5", "U16-16"), T("U32-11", "U25-4")),
            "",
            "U16 carries three of the display chip's upper data lines and U25 one of the lower, so the "
            "two are the two halves of one memory a byte wide, 16 KB of it. The firmware's work memory "
            "is 8 KB at E000 to FFFF. That this pair is that work memory, and that the display chip's "
            "data pins are the Z80's own data lines, is **not traced**: it is the first thing on the "
            "measuring plan.",
            "",
            "### Small connectors", "",
            "- J4: %s; %s." % (T("J4-3", "U68-1"), T("J4-2", "U68-5")),
            "- J5: %s; %s; %s." % (T("J5-B2", "U69-1"), T("J5-B4", "U69-3"), T("J5-B3", "U69-2", "U70-9")),
            "",
            "## What this adds to the firmware drawing", "",
            "The page [Known and not known](../how-it-works/known-and-unknown.md) lists what the "
            "firmware cannot say. The trace answers some of it, in part:",
            "",
            "| Not known from the firmware | What the trace adds |", "|---|---|",
            "| The port decode chips, and which address lines they use | U29, on A6 and A7 (traced) and A5 (inferred) |",
            "| The control latch | U59, loaded by U29's output 0 (traced). What its outputs drive is not traced |",
            "| The mailbox chips of the link | U46 receives and U52 sends, on plug J2 (partly traced). The gates that make the status bits are not traced |",
            "| The picture memory chips | U43, U44, U49, U50: four D41416C-15 |",
            "| How the display chip's addresses reach the picture memory | Through the choosers U38, U42, U48, U55 and resistor packs (partly traced) |",
            "| How the dots are shifted out | Memory data into registers U56 and U57, then shift registers U65 and U66 (partly traced). The mixing with the main board's text is not traced |",
            "| The work RAM chips | Two more D41416C-15, U16 and U25, on the display chip's data pins. Not shown to be the work RAM |",
            "| Where the Z80 clock, the NMI and the reset come from | Still not known: these pins have no net |",
            "| The memory decode chips, the light pen circuit, the job of U9 | Still not known |",
            "",
            "The firmware drawing in `kicad/` is unchanged. It will take these parts in when they have "
            "been tested on a board.",
            "",
            "## The draft drawing", "",
            "A KiCad 9 project of two levels: a top sheet with one block per sheet, and under it %d "
            "sheets with the real chips, drawn with their own pin numbers. Pins with the same label "
            "are joined. It is in `trace/kicad-draft/`, and as one file in "
            "[TD720-traced-draft.pdf](../TD720-traced-draft.pdf)." % len(sheets),
            "",
            "[![Top sheet of the traced draft: one block per sheet](svg/%s.svg)](svg/%s.svg)" % (PROJECT, PROJECT),
            "",
            "| Sheet | Parts |", "|---|---|"]
    for fname, title, refs in sheets:
        out.append("| [%s](svg/%s.svg) | %s |" % (title, fname, " ".join(refs)))
    out += ["",
            "The first six sheets hold chips whose job is plain from their type or from the traced "
            "nets above. The rest are grouped by where the chips sit on the board, because what they "
            "do is not traced yet. KiCad's rules check on the draft reports the open pins, as it "
            "should, and finds no output joined to another output.",
            "",
            "## What is not right yet", "",
            "- **The photos are the limit.** One millimetre of board is 10.65 pixels. A thin track is 3 "
            "pixels wide and the gap to the next one 2.5.",
            "- **Tracks under chips.** Most tracks on the component side run in under the chips. Under "
            "a wide chip (the Z80, the EPROMs, the display chip) nothing can be followed.",
            "- **Pin 1 of every chip is taken to be at the bottom left**, with the print on the chip "
            "upright. That is shown for the Z80 and one EPROM only.",
            "- **Connector and resistor pack pads are numbered by position**, not by pin number.",
            "- **Parts that could not be read:** a repair on top of U69 (three resistors), resistors "
            "R6, R7 and R14, a chip position U51, some pads of J1 and J5, and the print on U10, U20 "
            "and U32.",
            "- **The supply rails are in pieces** in the trace, so +5 V and ground are inferred for "
            "most chips.",
            "",
            "The full list, with how the program works and what was tried, is in "
            "[the trace folder's README](../../trace/README.md).",
            ""]
    write("index.md", out)


# ---------------------------------------------------------------------------- chips.md
# The pins of a plain gate have no name in the data sheet: the table then says which way they go.
GATE_PIN = {"input": "input", "output": "output"}


def others_on(b, pin):
    """The other pins on this pin's net, chip pins first, as text."""
    net = b.net_of.get(pin)
    if not net:
        return ""
    rest = sorted((p for p in b.on_net[net] if p != pin), key=pin_key)
    if len(rest) > 12:
        return "%d other pins" % len(rest)
    return ", ".join(b.show(p) for p in rest)


def page_chips(b):
    total, traced, inferred, none = counts(b)
    out = ["# Every chip, pin by pin", "", HEAD, "",
           "The TD720 graphics board as traced from photos: %d chips, %d pins. %d pins have a traced "
           "net, %d an inferred one, %d none. What the three words mean is on "
           "[The board, traced from photos](index.md#the-three-kinds-of-join)." % (len(b.chips), total, traced, inferred, none),
           "",
           "- **Name**: the pin's name in the data sheet. The pins of a plain gate have none; there "
           "the column says *input* or *output*.",
           "- **Net**: a name such as D0 or +5V is a signal that is known by name. N and a number is a "
           "traced net with no name yet. UNDER and FAINT with a number are nets the program joined by "
           "inference; the name says how, not what the line is.",
           "- **How**: *traced*, or *inferred* with the code of its reason. The codes are explained in "
           "the [measuring plan](measuring-plan.md#3-the-inferred-joins).",
           "- **Also on this net**: the other pads on the same net. C is a capacitor, R a resistor, RP "
           "a resistor pack, J a connector, E a strap pin.",
           ""]
    for ref in b.chips:
        out += ["## %s" % ref, "", "%s: %s." % (b.printed_type(ref), b.what(ref) or "type not described"), "",
                "| Pin | Name | Net | How | Also on this net |", "|---|---|---|---|---|"]
        for p in b.chip_pins(ref):
            s = b.status(p)
            how = "traced" if s == "traced" else ("inferred, %s" % b.reason.get(p, "") if s == "inferred" else "")
            out.append("| %s | %s | %s | %s | %s |"
                       % (p.split("-")[1], b.name(p) or GATE_PIN.get(b.kind(p), ""), b.net_of.get(p, ""), how.rstrip(", "), others_on(b, p)))
        out.append("")
    out += ["## Connectors and resistor packs", "",
            "Pads are numbered by where they lie on the board, seen from the component side: a row "
            "from the left, a column from the top; J2 has two columns, L and R. These are not the "
            "parts' own pin numbers.", ""]
    for ref in sorted((r for r in b.other if r[0] == "J" or r.startswith("RP")), key=ref_key):
        out += ["### %s" % ref, "", "| Pad | Net | How | Also on this net |", "|---|---|---|---|"]
        for pad in b.other[ref]:
            p = "%s-%s" % (ref, pad)
            s = b.status(p)
            how = "traced" if s == "traced" else ("inferred, %s" % b.reason.get(p, "") if s == "inferred" else "")
            out.append("| %s | %s | %s | %s |" % (pad, b.net_of.get(p, ""), how.rstrip(", "), others_on(b, p)))
        out.append("")
    write("chips.md", out)


# ---------------------------------------------------------------------------- measuring-plan.md
def open_ends():
    """The tracks that end under a chip with more than one pin left: [(chip, from pins, pins it can end on)]."""
    rows = []
    for line in open(os.path.join(HERE, "out", "under-chip-walked.txt"), encoding="utf-8"):
        m = re.match(r"ENDS under (\w+), going in on the \w+ row, from (.*?): (.*)", line)
        if not m or "TAKEN" in line:
            continue
        can = [c.split(" (")[0].strip() for c in m.group(3).split(";") if "cannot be" not in c]
        rows.append((m.group(1), m.group(2).split(), can))
    return rows


def page_plan(b):
    total, traced, inferred, none = counts(b)
    z = lambda name: b.pin_named("U47", name)
    c = lambda name: b.pin_named("U23", name)
    e = lambda ref, name: b.pin_named(ref, name)
    sh = b.show

    def free(pin):
        """A pin named in a "try first" line must still be without a net, or the line is out of date."""
        if b.status(pin) != "none":
            sys.exit("pages.py: the measuring plan asks to find where %s goes, and it has a net now" % pin)
        return sh(pin)

    out = ["# Measuring plan", "", HEAD, "",
           "For someone who has a TD720 graphics board (Tandberg 965660, the Tandberg Data version), "
           "a multimeter and a camera. The trace from the published photos gives %d of the board's %d "
           "chip pins a net, %d of them only by inference; %d pins have none. Nothing below needs "
           "the board powered." % (traced + inferred, total, inferred, none),
           "",
           "The work is in four parts, in the order that settles the most for the least effort:",
           "",
           "1. [Photos](#1-photos) that would let the program trace more by itself.",
           "2. [Twelve first tests](#2-twelve-first-tests) that decide how the rest is read.",
           "3. [The inferred joins](#3-the-inferred-joins): every join that is worked out and not seen, to confirm or strike.",
           "4. [The pins with no net](#4-the-pins-with-no-net): where to look for each.",
           "",
           "## Before you start", "",
           "- **Power off, board out of the terminal.** Set the multimeter to continuity (the beeper). "
           "Use sharp probes: the pads are 2.5 mm apart.",
           "- **Measure on the solder side** where you can: the pads are bare there. Seen from the "
           "solder side the board is mirrored, so count pins on the component side first and mark "
           "pin 1 of the chip you work on.",
           "- **Pin numbers.** Every chip lies with its notch to the left when the print on the board "
           "reads upright. Pin 1 is the bottom left pad; the pins count along the bottom row to the "
           "right and back along the top row. Test 1 below checks that.",
           "- **A beep through a chip is not a track.** Two pins of one resistor pack beep at a few "
           "hundred ohms on some meters. If in doubt, read the resistance: a track is under 1 ohm.",
           "- **Connector and resistor pack pads** are numbered here by position, seen from the "
           "component side: a row from the left, a column from the top. J2 has two columns, L1 to L20 "
           "and R1 to R20.",
           "",
           "### How to write down a result", "",
           "Results go into the file `trace/by-eye.txt`, one line each. The build reads it and treats "
           "a measured join as traced, and never joins two pins measured apart:",
           "",
           "```text",
           "join  | U47-21 U53-22 | measured: beeps",
           "apart | U23-22 U10-7  | measured: no beep",
           "```",
           "",
           "A list on paper, or a photo of this page with ticks on it, is just as good: the lines can "
           "be typed in afterwards.",
           "",
           "## 1. Photos", "",
           "The published photos give 10.65 pixels per millimetre. A thin track is 3 pixels wide and "
           "the gap beside it 2.5, which is why the program cannot follow every track. Four times "
           "that would change the result more than any amount of measuring.",
           "",
           "| Photo | How | What it settles |", "|---|---|---|",
           "| Solder side, whole board | A flatbed scanner at 1200 dots per inch, board flat on the glass. Or a camera straight above, in six to eight overlapping pieces, with a ruler in each | Every track on that side, and the bent-over chip legs that now look like tracks |",
           "| Component side, whole board | Camera straight above each third of the board in turn, so the chip legs do not lean over their pads. Even light, no flash | The tracks between the chip rows |",
           "| Under every chip that sits in a socket | Lift the chip out, photograph the board under it, put it back the same way round | The tracks under the Z80, the EPROMs and the display chip, which no other photo shows |",
           "| Solder side with a strong lamp behind the board | Lamp on the component side, camera on the solder side, room dark | Copper on the far side shows as shadow through the board; worth one try for the tracks under soldered chips |",
           "| The repair on U69 | Close up, from two sides | Which legs the three resistors on top of the chip are soldered to |",
           "| The strap pins E1 to E23 | Close up, straight above | Which pins each strap joins, and which are joined by a track |",
           "| J1, J2, J4 and J5 | Close up, both sides; for J5 with the flat cable lifted | The printed pin 1 of each, the pads the trace could not find, and where each cable goes |",
           "| U10, U20, U32, U9 and the transistor Q1 | Close up of the print | The types that cannot be read on the published photo |",
           "| The places printed R6, R7, R14, U51 and C52 | Close up | Whether the part is fitted, and where its pads are |",
           "",
           "## 2. Twelve first tests", "",
           "Each of these decides how a large part of the rest is read. The pin in brackets is the "
           "name from the data sheet.",
           "",
           "| # | Test | Why |", "|---|---|---|",
           "| 1 | On five chips spread over the board, the ground pin against the ground pin of the Z80, %s, and the +5 V pin against %s. For a 14-pin chip the pins are 7 and 14, for a 16-pin chip 8 and 16, for a 20-pin chip 10 and 20 | Proves that pin 1 is where the trace takes it to be. If this fails, stop: every pin number on these pages is then wrong |"
           % (sh(z("GND")), sh(z("VCC"))),
           "| 2 | Each data pin of the Z80 against the data pin of the display chip with the same number: %s against %s, and so on to D7 | Decides whether the display chip and the memory pair U16 and U25 sit on the Z80's own data lines or behind buffers |"
           % (sh(z("D0")), free(c("D0"))),
           "| 3 | %s against %s and %s | The EPROMs' output enable. The usual wiring, not seen |"
           % (free(z("/RD")), free(e("U53", "/OE")), free(e("U61", "/OE"))),
           "| 4 | %s against the three enable pins of the port decoder: %s, %s, %s. Then %s against the same three | How a port access is told from a memory access |"
           % (free(z("/IORQ")), free("U29-4"), free("U29-5"), free("U29-6"), free(z("/M1"))),
           "| 5 | %s against %s | The port decoder's third select line (inferred, reason B9) |" % (sh(z("A5")), sh("U29-1")),
           "| 6 | Each of the outputs 1 to 7 of the port decoder (pins 14, 13, 12, 11, 10, 9, 7 of U29): one probe on the pin, the other along the clock pins (pin 11) and enable pins (pins 1 and 19) of the 20-pin chips, and along %s and %s | Which chip is which port. Output 0 is traced to the clock of U59 |"
           % (free(c("/CS")), free(c("E"))),
           "| 7 | %s against %s | Port E0 and E1 are the display chip's two registers, and differ in A0 |" % (sh(z("A0")), free(c("RS"))),
           "| 8 | %s against the ground pin of U10, %s | The trace puts the display chip's read/write pin on ground. The firmware reads from the display chip, which that would not allow, so this traced join is doubtful |"
           % (sh(c("R/W")), sh("U10-7")),
           "| 9 | %s: one probe on it, the other along every pad of J2 and J1, then along the outputs of the flip-flops and the counter U30 | Where the Z80's clock comes from. The board has no crystal in the photos |" % free(z("CLK")),
           "| 10 | %s and %s, the same way | The firmware cannot start without a regular pulse on the NMI pin; where it and the reset come from is not known |"
           % (free(z("/NMI")), free(z("/RESET"))),
           "| 11 | %s and %s, one after the other: the other probe along the outputs of U29 and of the second decoder, U36 (pins 15, 14, 13, 12, 11, 10, 9, 7), and along the pins of the gate chip U37 | What selects each EPROM. The trace joins the first to an input of a gate in U37, and, at a looser setting only, the second to that gate's output |"
           % (sh(e("U53", "/CE")), sh(e("U61", "/CE"))),
           "| 12 | The pads of J2 against the printed pin numbers on the board, and the cable's other end against the main board's connector | Turns the position numbers L1 to R20 into real pin numbers, and shows which main board connector the link uses |",
           "",
           "## 3. The inferred joins", "",
           "Every join in the draft that is worked out and not seen. One probe goes on the first pin, "
           "the other on each of the pins in the last column in turn. A group that beeps all the way "
           "is confirmed; a pin that does not beep is struck from it. The groups come strongest "
           "reason first.",
           ""]
    by_reason = {}
    for name, pins, reason, _fn in b.lines:
        groups, seen = [], set()                     # one pin of each traced net on the line
        for p in pins:
            key = b.traced.get(p, p)
            if key not in seen:
                seen.add(key)
                groups.append(p)
        if len(groups) > 1:
            by_reason.setdefault(reason, []).append((name, groups))
    n_pairs = 0
    for reason in REASON_ORDER + sorted(r for r in by_reason if r not in REASON_ORDER):
        if reason not in by_reason:
            continue
        rows = by_reason[reason]
        pairs = sum(len(g) - 1 for _n, g in rows)
        n_pairs += pairs
        out += ["### %s: %d tests" % (reason, pairs), "", REASON.get(reason, ""), "",
                "| Line | One probe on | The other on each of |", "|---|---|---|"]
        for name, groups in rows:
            label = "" if machine_name(name) else name
            out.append("| %s | %s | %s |" % (label, sh(groups[0]), ", ".join(sh(p) for p in groups[1:])))
        out.append("")
    out += ["That is %d tests in all. The long explanation of each reason is at the top of "
            "`trace/inferred.txt`." % n_pairs,
            "",
            "## 4. The pins with no net", "",
            "### Tracks that end under a chip", "",
            "On the component side the program saw each of these tracks go in under a chip between "
            "two pins and not come out. It ends on one of the pins in the last column. One probe on "
            "the first pin, the other on each candidate.",
            "",
            "| Under | The track comes from | It ends on one of |", "|---|---|---|"]
    ends = open_ends()
    for chip, src, can in ends:
        out.append("| %s | %s | %s |" % (chip, ", ".join(sh(p) for p in src), ", ".join(sh(p) for p in can)))
    out += ["",
            "### Every pin with no net", "",
            "For each of these, one probe on the pin and the other along the pin rows of the chips "
            "around it, the resistor packs and the connectors. A track on this board seldom goes "
            "far: start with the chips above and below, and with the pins of the same kind on the "
            "chip of the same type beside it. The chips the rest hangs on come first.",
            "",
            "| Chip | Type | Pins with no net |", "|---|---|---|"]
    for ref in b.ordered_chips():
        pins = [p for p in b.chip_pins(ref) if b.status(p) == "none"]
        if pins:
            out.append("| %s | %s | %s |" % (ref, b.type[ref], ", ".join(
                "%s%s" % (p.split("-")[1], " (%s)" % b.name(p) if b.name(p) else "") for p in pins)))
    out += ["",
            "The pads of the connectors and resistor packs that have no net are on "
            "[Every chip, pin by pin](chips.md#connectors-and-resistor-packs).",
            ""]
    write("measuring-plan.md", out)
    return n_pairs, len(ends)


def export_drawings():
    """The draft drawing as SVG files beside the pages and as one PDF in docs/."""
    cli = shutil.which("kicad-cli") or os.path.join(os.environ.get("ProgramFiles", ""), "KiCad", "9.0", "bin", "kicad-cli.exe")
    top = os.path.join(HERE, "kicad-draft", PROJECT + ".kicad_sch")
    svg = os.path.join(OUT, "svg")
    os.makedirs(svg, exist_ok=True)
    for old in os.listdir(svg):
        os.remove(os.path.join(svg, old))
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([cli, "sch", "export", "svg", "-o", tmp, top], check=True)
        shutil.copyfile(os.path.join(tmp, PROJECT + ".svg"), os.path.join(svg, PROJECT + ".svg"))
        for fname, _title, _refs in read_sheets():
            shutil.copyfile(os.path.join(tmp, PROJECT + "-" + fname + ".svg"), os.path.join(svg, fname + ".svg"))
    subprocess.run([cli, "sch", "export", "pdf", "-o", os.path.join(ROOT, "docs", "TD720-traced-draft.pdf"), top], check=True)


def main():
    b = Board()
    for p in b.problems:
        print("CLASH:", p)
    page_index(b)
    page_chips(b)
    pairs, ends = page_plan(b)
    total, traced, inferred, none = counts(b)
    print("chip pins: %d  traced: %d  inferred: %d  no net: %d  tests of inferred joins: %d  open tracks under chips: %d"
          % (total, traced, inferred, none, pairs, ends))
    if "--check" in sys.argv:
        for name in STALE:
            print("docs/traced-board/%s is not what the files in trace/ give: run python trace/pages.py" % name)
        sys.exit(1 if STALE else 0)
    if "--svg" in sys.argv:
        export_drawings()


if __name__ == "__main__":
    main()
