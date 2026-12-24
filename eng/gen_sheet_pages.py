"""Writes one documentation page per schematic sheet, read from the KiCad files themselves.

Each page holds: the sheet's title, its drawing (an SVG exported by kicad-cli), every block on the
sheet with each pin and the net it is wired to, the blocks marked NOT KNOWN, and the source notes
written on the sheet. Everything but the short summary at the top of each page is read from the
sheet: change the sheet, then run this again. The summaries are in SUMMARY below; keep them in
step with the sheets, and keep them plain.

Usage, from the repository root:

    python eng/gen_sheet_pages.py            write docs/sheets/*.md
    python eng/gen_sheet_pages.py --svg      also export the drawings with kicad-cli (needs KiCad 9)
    python eng/gen_sheet_pages.py --check    exit 1 if a page is not what the sheets give (CI)

The drawings need KiCad, so CI cannot make them; run --svg locally after every change to a sheet
and commit the SVGs with it.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KICAD = os.path.join(ROOT, "kicad")
PROJECT = "TDV2200_9S"
OUT = os.path.join(ROOT, "docs", "sheets")
NL = chr(10)


# ---------------------------------------------------------------------------- summaries
# A plain summary for the top of each sheet page, and the "How it works" page that explains it.
SUMMARY = {
    "td720_cpu_memory": (
        "The graphics board's Z80 processor, its two firmware ROMs U61 and U53, "
        "and 8 KB of work RAM, each at the place in the memory map the firmware shows. The clock, "
        "the NMI (a timer pulse the firmware needs before it can start) and the reset come from "
        "somewhere not yet known, so they are one NOT KNOWN box.",
        "../how-it-works/graphics-board.md", "The graphics board"),
    "td720_io_decode": (
        "The ports the firmware uses: 00 (control latch; bits 0 and 1 pick the picture bank), "
        "20 (status), 40 (mailbox data), 60 (light pen position), C0 (meaning not known) and "
        "E0/E1 (the display chip). Which chips decode these addresses is not known.",
        "../how-it-works/graphics-board.md#the-ports", "The ports"),
    "td720_display": (
        "The display chip (a 6845 type) and the picture memory: four 8 KB banks behind one window "
        "at C000-DFFF. How the chip's addresses reach the memory, and how the dots get to the "
        "screen, are not known.",
        "../how-it-works/picture-memory.md", "The picture memory"),
    "td720_link": (
        "The two one-byte mailboxes between the boards: the main board's ports 80 and 90 on one "
        "side, the graphics board's ports 40 and 20 on the other. The mailboxes are the least "
        "hardware that behaves the way both firmwares expect; the real chips are not known.",
        "../how-it-works/link.md", "How the boards talk"),
    "td720_lightpen": (
        "The light pen: a tip switch, a \"pen saw the beam\" signal, and port 60, which says where "
        "in a character the pen saw the beam. The meaning of port 60's bits was worked out "
        "backwards from the firmware's arithmetic, not read from hardware.",
        "../how-it-works/known-and-unknown.md#worked-out-backwards", "Worked out backwards"),
    "main_board_interface": (
        "The main board's end of the link: data port 80 and status port 90, used only when set-up "
        "byte 0Bh holds the letter G. How the 9 S main board decodes these ports, and where the "
        "graphics picture joins its video, are not known. The 40-pin connector W10 of the older "
        "TDV 2200 board is shown as a table, for comparison.",
        "../how-it-works/link.md", "How the boards talk"),
}


# ---------------------------------------------------------------------------- s-expressions
def parse(text):
    """Parses a KiCad s-expression file into nested lists of strings."""
    tokens = re.findall(r'"(?:[^"\\]|\\.)*"|\(|\)|[^\s()]+', text)
    stack = [[]]
    for t in tokens:
        if t == "(":
            stack.append([])
        elif t == ")":
            done = stack.pop()
            stack[-1].append(done)
        elif t.startswith('"'):
            body = t[1:-1]
            out = []
            i = 0
            while i < len(body):
                c = body[i]
                if c == "\\" and i + 1 < len(body):
                    n = body[i + 1]
                    out.append(NL if n == "n" else n)
                    i += 2
                else:
                    out.append(c)
                    i += 1
            stack[-1].append("".join(out))
        else:
            stack[-1].append(t)
    return stack[0][0]


def kids(node, name):
    return [n for n in node if isinstance(n, list) and n and n[0] == name]


def kid(node, name):
    k = kids(node, name)
    return k[0] if k else None


def prop(node, name):
    for p in kids(node, "property"):
        if p[1] == name:
            return p[2]
    return ""


def key(x, y):
    return (round(float(x) * 100), round(float(y) * 100))


# ---------------------------------------------------------------------------- one sheet
def read_sheet(path):
    sch = parse(open(path, encoding="utf-8").read())
    title = kid(kid(sch, "title_block"), "title")[1]
    # Pin geometry from the symbols embedded in the sheet.
    libs = {}
    for s in kids(kid(sch, "lib_symbols"), "symbol"):
        pins = []
        for unit in kids(s, "symbol"):
            for p in kids(unit, "pin"):
                at = kid(p, "at")
                pins.append((kid(p, "number")[1], kid(p, "name")[1], float(at[1]), float(at[2]),
                             float(at[3]), float(kid(p, "length")[1])))
        libs[s[1]] = pins
    # Wires join two points; labels name a point.
    links = {}
    for w in kids(sch, "wire"):
        a, b = [key(xy[1], xy[2]) for xy in kids(kid(w, "pts"), "xy")]
        links.setdefault(a, []).append(b)
        links.setdefault(b, []).append(a)
    names = {}
    for kind, glob in (("label", False), ("global_label", True)):
        for lab in kids(sch, kind):
            at = kid(lab, "at")
            names[key(at[1], at[2])] = (lab[1], glob)
    blocks = []
    for s in kids(sch, "symbol"):
        lib = kid(s, "lib_id")[1]
        at = kid(s, "at")
        sx, sy = float(at[1]), float(at[2])
        pins = []
        for num, pname, px, py, ang, length in libs[lib]:
            # The pin's connection point is its "at"; the schematic's Y runs down.
            pt = key(sx + px, sy - py)
            net = None
            seen = {pt}
            todo = [pt]
            while todo and net is None:
                p = todo.pop()
                if p in names:
                    net = names[p]
                    break
                for q in links.get(p, []):
                    if q not in seen:
                        seen.add(q)
                        todo.append(q)
            pins.append((pname, net))
        blocks.append(dict(ref=prop(s, "Reference"), value=prop(s, "Value"), pins=pins))
    notes = [t[1] for t in kids(sch, "text")]
    return title, blocks, notes


def pin_text(name):
    # KiCad writes an overbar (an active-low signal) as ~{X}; show it as /X.
    return re.sub(r"~\{([^}]*)\}", r"/\1", name)


def cell(text):
    return text.replace("|", "/").replace(NL, " ")


def sheet_page(name, title, blocks, notes, page_no):
    out = []
    out.append("# " + title)
    out.append("")
    out.append("<!-- generated by eng/gen_sheet_pages.py from kicad/" + name +
               ".kicad_sch; change the sheet and run it again -->")
    out.append("")
    text, more, more_title = SUMMARY[name]
    out.append(text + " Explained in plain words: [" + more_title + "](" + more + ").")
    out.append("")
    out.append("[![Sheet " + name + ": " + title + "](svg/" + name + ".svg)](svg/" + name + ".svg)")
    out.append("")
    out.append("Click the drawing to open it full size. Boxes marked NOT KNOWN are parts no source "
               "shows.")
    out.append("")
    out.append("## Details")
    out.append("")
    out.append("Sheet " + str(page_no) + " of the KiCad project, file `kicad/" + name + ".kicad_sch`. "
               "It is a logical drawing from the firmware, not traced from a board. Every fact and "
               "its source is in [Sources](../SOURCES.md); the whole project is in the "
               "[schematic PDF](../TDV2200_9S-schematic.pdf).")
    out.append("")
    unknown = [b for b in blocks if "NOT KNOWN" in b["value"]]
    out.append("### NOT KNOWN on this sheet")
    out.append("")
    if unknown:
        for b in unknown:
            out.append("- **" + b["ref"] + "** - " + b["value"])
    else:
        out.append("No block on this sheet is marked NOT KNOWN.")
    out.append("")
    out.append("### Blocks and the nets they are wired to")
    out.append("")
    out.append("A net shown in **bold** crosses to another sheet. A bus is one net (for example "
               "`TD720_A0-A15`). `BLK` numbers are drawing numbers, not board designators.")
    out.append("")
    out.append("| Block | What it is | Pin | Net |")
    out.append("|---|---|---|---|")
    for b in blocks:
        first = True
        for pname, net in b["pins"]:
            if net is None:
                nets = "(not wired)"
            else:
                label = "`" + pin_text(net[0]) + "`"
                nets = "**" + label + "**" if net[1] else label
            if first:
                out.append("| " + b["ref"] + " | " + cell(b["value"]) + " | " + cell(pin_text(pname)) + " | " + nets + " |")
                first = False
            else:
                out.append("| | | " + cell(pin_text(pname)) + " | " + nets + " |")
        if first:
            out.append("| " + b["ref"] + " | " + cell(b["value"]) + " | | |")
    out.append("")
    out.append("### Notes written on the sheet")
    out.append("")
    out.append("The text exactly as it stands on the drawing.")
    out.append("")
    for n in notes:
        out.append("```text")
        out.append(n)
        out.append("```")
        out.append("")
    return NL.join(out).rstrip() + NL


def sheet_list():
    root = parse(open(os.path.join(KICAD, PROJECT + ".kicad_sch"), encoding="utf-8").read())
    found = []
    for s in kids(root, "sheet"):
        name = prop(s, "Sheetname")
        page = kid(kid(kid(kid(s, "instances"), "project"), "path"), "page")[1]
        found.append((int(page), name))
    found.sort()
    return found


def index_page(sheets):
    out = ["# The schematics", "",
           "<!-- generated by eng/gen_sheet_pages.py from kicad/" + PROJECT + ".kicad_sch -->", "",
           "The KiCad project has a top sheet and six sheets below it: five for the parts of the "
           "TD720 graphics board, and one for the main board's end of the link. Each page starts with "
           "a short summary and the drawing; the pin and net tables are further down.", "",
           "![Top sheet: the six sub-sheets of the TD720 schematic](svg/" + PROJECT + ".svg)", "",
           "## How to read a sheet", "",
           "- Each box is a **block**: a part, or a group of parts, named by what it does.",
           "- A box marked **NOT KNOWN** is a part no source shows. It is drawn so the gap is plain "
           "to see, never as an invented chip.",
           "- `BLK` numbers are drawing numbers. Only U61 and U53 are the board's own names.",
           "- A line is a signal (a **net**). A bus of many lines is drawn as one, for example "
           "`TD720_A0-A15`. A name in **bold** in the tables crosses to another sheet.", "",
           "All sheets in one file: [schematic PDF](../TDV2200_9S-schematic.pdf).", "",
           "## The sheets", "",
           "| Sheet | Page | What it shows |", "|---|---|---|"]
    for page, name, title in sheets:
        short = SUMMARY[name][0].split(". ")[0].rstrip(".") + "."
        out.append("| " + str(page) + " | [" + title + "](" + name + ".md) | " + short + " |")
    return NL.join(out) + NL


def build():
    pages = {}
    listing = []
    for page, name in sheet_list():
        title, blocks, notes = read_sheet(os.path.join(KICAD, name + ".kicad_sch"))
        pages[name + ".md"] = sheet_page(name, title, blocks, notes, page)
        listing.append((page, name, title))
    pages["index.md"] = index_page(listing)
    return pages, listing


def export_svg(listing):
    cli = shutil.which("kicad-cli") or os.path.join(os.environ.get("ProgramFiles", ""), "KiCad", "9.0", "bin", "kicad-cli.exe")
    tmp = tempfile.mkdtemp()
    try:
        subprocess.run([cli, "sch", "export", "svg", "-o", tmp, os.path.join(KICAD, PROJECT + ".kicad_sch")], check=True)
        os.makedirs(os.path.join(OUT, "svg"), exist_ok=True)
        shutil.copyfile(os.path.join(tmp, PROJECT + ".svg"), os.path.join(OUT, "svg", PROJECT + ".svg"))
        for _, name, _ in listing:
            shutil.copyfile(os.path.join(tmp, PROJECT + "-" + name + ".svg"), os.path.join(OUT, "svg", name + ".svg"))
    finally:
        shutil.rmtree(tmp)


def main():
    pages, listing = build()
    if "--check" in sys.argv:
        bad = 0
        for fname, text in pages.items():
            path = os.path.join(OUT, fname)
            have = open(path, encoding="utf-8").read() if os.path.exists(path) else None
            if have != text:
                print("OUT OF DATE: docs/sheets/" + fname)
                bad += 1
            if not os.path.exists(os.path.join(OUT, "svg", fname[:-3] + ".svg")) and fname != "index.md":
                print("MISSING DRAWING: docs/sheets/svg/" + fname[:-3] + ".svg")
                bad += 1
        print(str(len(pages)) + " pages checked, " + str(bad) + " problem(s)")
        sys.exit(1 if bad else 0)
    os.makedirs(OUT, exist_ok=True)
    for fname, text in pages.items():
        with open(os.path.join(OUT, fname), "w", encoding="utf-8", newline=NL) as f:
            f.write(text)
    if "--svg" in sys.argv:
        export_svg(listing)
    print("wrote " + str(len(pages)) + " pages")


if __name__ == "__main__":
    main()
