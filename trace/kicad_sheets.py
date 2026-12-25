"""Write a KiCad 9 drawing of the TD720 board from the traced nets.

    python kicad_sheets.py --kicad <KiCad symbols folder> --out <folder for the project>

Reads board.txt (the parts), sheets.txt (which part goes on which sheet), chips-by-hand.txt (pins
of the types KiCad has no symbol for) and out/nets-draft.txt (the nets). Writes a KiCad project of
two levels: a top sheet with one block per sheet, and under it the sheets with the real chips.

Every chip is drawn with KiCad's own symbol for its type, so pin numbers and pin names come from
KiCad's library. A pin whose net was traced carries a label with the net's name; pins that share a
name are joined. A pin with no traced net is left open: KiCad's rules check then reports it, and
that is meant - the count of open pins is the count of what is not traced yet.

Nothing here decides anything about the board. It only draws what the net file says.
"""
import argparse, os, re, sys, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pcbtrace import KICAD_SYMBOL, read_board, read_chips   # noqa: E402

PROJECT = "TD720_traced_draft"
NS = uuid.UUID("6f1d2c5e-8a43-4b7e-9c21-3d5e7f9a1b20")       # so the same input gives the same file
FONT = "(effects (font (size 1.27 1.27)))"
HIDE = "(effects (font (size 1.27 1.27)) (hide yes))"
BOLD = "(effects (font (size 1.524 1.524) (bold yes)))"
WRAP = 420.0                                     # a row of parts is broken off at this width, in mm


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(str(p) for p in parts)))


def block_at(text, i):
    """The bracketed block that starts at text[i] == '('."""
    depth, j = 0, i
    while True:
        ch = text[j]
        if ch == '"':
            j += 1
            while text[j] != '"':
                j += 2 if text[j] == "\\" else 1
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[i:j + 1]
        j += 1


LIB_TEXT = {}


def kicad_symbol(folder, lib, name):
    """(name actually used, its block of text) for a symbol of a KiCad library. A symbol that
    only "extends" another one has no drawing of its own: the one it extends is used."""
    if lib not in LIB_TEXT:
        LIB_TEXT[lib] = open(os.path.join(folder, lib + ".kicad_sym"), encoding="utf-8").read()
    text = LIB_TEXT[lib]
    i = text.find('\n\t(symbol "%s"' % name)
    if i < 0:
        return None, None
    block = block_at(text, i + 2)
    m = re.search(r'\(extends "([^"]+)"\)', block)
    if m:
        return kicad_symbol(folder, lib, m.group(1))
    return name, block


def units_of(name, block):
    """{unit number: [(pin number, pin name, kind, x, y, angle)]} of a symbol block.
    Unit 0 holds what all units share."""
    units = {}
    for m in re.finditer(r'\(symbol "%s_(\d+)_(\d+)"' % re.escape(name), block):
        unit, style = int(m.group(1)), int(m.group(2))
        if style > 1:                           # style 2 is the other way of drawing a gate
            continue
        sub = block_at(block, m.start())
        pins = units.setdefault(unit, [])
        for p in re.finditer(r'\(pin (\w+) \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(name "([^"]*)".*?\(number "([^"]*)"',
                             sub, re.S):
            pins.append((p.group(6), p.group(5), p.group(1), float(p.group(2)), float(p.group(3)), int(p.group(4))))
    return units


def box_symbol(name, pins, two_sides=True):
    """A plain box for a part KiCad has no symbol for. pins = [(number, name, kind)].
    two_sides: laid out like the chip itself, first half down the left side, second half up the
    right side. Otherwise all pins down the left side."""
    n = len(pins)
    rows = (n + 1) // 2 if two_sides else n
    h = rows * 2.54 / 2 + 1.27
    w = 7.62
    out = ['(symbol "%s" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)' % name,
           '(property "Reference" "U" (at 0 %.2f 0) %s)' % (h + 1.27, FONT),
           '(property "Value" "%s" (at 0 %.2f 0) %s)' % (name, -h - 1.27, FONT),
           '(property "Footprint" "" (at 0 0 0) %s)' % HIDE,
           '(property "Datasheet" "" (at 0 0 0) %s)' % HIDE,
           '(property "Description" "" (at 0 0 0) %s)' % HIDE,
           '(symbol "%s_0_1" (rectangle (start %.2f %.2f) (end %.2f %.2f) (stroke (width 0.254) (type default)) (fill (type background))))'
           % (name, -w, h, w, -h),
           '(symbol "%s_1_1"' % name]
    for k, (num, pname, kind) in enumerate(pins):
        if two_sides and k >= rows:
            x, y, ang = w + 2.54, -h + 2.54 + (k - rows) * 2.54 - 1.27 + 1.27, 180
        else:
            x, y, ang = -w - 2.54, h - 2.54 - k * 2.54 + 1.27 - 1.27, 0
        out.append('(pin %s line (at %.2f %.2f %d) (length 2.54) (name "%s" %s) (number "%s" %s))'
                   % (kind, x, y, ang, pname, FONT, num, FONT))
    out.append("))")
    return "\n".join(out)


def machine_name(sig):
    """A name the build gave (UNDER..., FAINT...): it says how the join was found, not what the line is."""
    return sig.startswith("UNDER") or sig.startswith("FAINT")


def read_nets():
    """The traced nets joined with the inferred signals.
    Returns ({pin: net name}, set of pins that hang on their net by inference only, problems).

    Inferred signals come from two files of one layout: inferred.txt (written by hand, each
    signal with a real name) and out/under-chip-joins.txt (written by the build: nets taken to
    be one because a track runs under a chip; their names, UNDER..., mean nothing).
    Traced nets and signals that share a pin form one net. Its name: the one real signal name
    on it; without one, the N number of its biggest traced net. Two real names on one net
    cannot both be right: that is reported, and every pin then keeps its own signal's name or
    its traced N number, so the clash stays visible on the drawing.
    A pin is "inferred" when it is not on the biggest traced part of its net."""
    traced, size = {}, {}                        # pin -> traced net name (nets of 2+ pins)
    for line in open(os.path.join(HERE, "out", "nets-draft.txt")):
        m = re.match(r"(N\d+) \((\d+) pins.*?\): (.*)", line)
        if m and int(m.group(2)) > 1:
            size[m.group(1)] = int(m.group(2))
            for p in m.group(3).split():
                traced[p] = m.group(1)
    signals = []
    for path in (os.path.join(HERE, "inferred.txt"), os.path.join(HERE, "out", "under-chip-joins.txt"),
                 os.path.join(HERE, "out", "faint-joins.txt")):
        if os.path.exists(path):
            for line in open(path, encoding="utf-8"):
                line = line.split("#")[0].strip()
                if line:
                    f = [s.strip() for s in line.split("|")]
                    signals.append((f[0], f[1].split()))
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for k, (sig, pins) in enumerate(signals):
        for p in pins:
            parent[find(("s", k))] = find(("n", traced[p]) if p in traced else ("p", p))
    for n in size:
        find(("n", n))
    groups = {}
    for node in list(parent):
        groups.setdefault(find(node), []).append(node)
    net_of, inferred, problems = {}, set(), []
    own_signal = {}
    for sig, pins in signals:
        if not machine_name(sig):
            for p in pins:
                own_signal[p] = sig
    pins_of_net = {}
    for p, n in traced.items():
        pins_of_net.setdefault(n, []).append(p)
    for nodes in groups.values():
        real = sorted({signals[k][0] for kind, k in nodes if kind == "s" and not machine_name(signals[k][0])})
        nets = sorted((k for kind, k in nodes if kind == "n"), key=lambda n: (-size[n], n))
        pins = [p for n in nets for p in pins_of_net[n]] + [k for kind, k in nodes if kind == "p"]
        if len(real) > 1:
            problems.append("one net holds the signals %s: one of the joins is wrong" % " and ".join(real))
            for p in pins:
                net_of[p] = own_signal.get(p) or traced.get(p)
                if p not in traced:
                    inferred.add(p)
            continue
        if not real and len(nodes) == 1:
            name = nets[0]                       # a traced net with no signal on it
        else:
            name = real[0] if real else (nets[0] if nets else [signals[k][0] for kind, k in nodes if kind == "s"][0])
        for p in pins:
            net_of[p] = name
            if not nets or traced.get(p) != nets[0]:
                inferred.add(p)
    net_of = {p: n for p, n in net_of.items() if n}
    return net_of, inferred, problems

def write_beep_list():
    """out/beep-test.txt: every inferred join as pairs of pins to test with a multimeter.
    One line of an inferred list names pins taken to be on one line. Those of them that a traced
    net already joins need no test between them, so the pins are grouped by traced net, and one
    pin of the first group is paired with one pin of every other group."""
    traced = {}
    for line in open(os.path.join(HERE, "out", "nets-draft.txt")):
        m = re.match(r"(N\d+) \((\d+) pins.*?\): (.*)", line)
        if m and int(m.group(2)) > 1:
            for p in m.group(3).split():
                traced[p] = m.group(1)
    rows = []
    for path in (os.path.join(HERE, "inferred.txt"), os.path.join(HERE, "out", "under-chip-joins.txt"),
                 os.path.join(HERE, "out", "faint-joins.txt")):
        if os.path.exists(path):
            for line in open(path, encoding="utf-8"):
                line = line.split("#")[0].strip()
                if line:
                    f = [s.strip() for s in line.split("|")]
                    first, seen = None, set()
                    for p in f[1].split():
                        key = traced.get(p, p)
                        if key in seen:
                            continue
                        seen.add(key)
                        if first is None:
                            first = p
                        else:
                            rows.append((f[2], f[0], first, p))
    order = ["B1", "B9", "B3", "B4", "B7", "B5", "B8", "B11", "B10", "B6", "B2"]
    rows.sort(key=lambda r: order.index(r[0]) if r[0] in order else len(order))   # stable: file order within a reason
    with open(os.path.join(HERE, "out", "beep-test.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# Machine output of kicad_sheets.py. Every join that is worked out and not seen, as pairs of\n"
                "# pins to test with a multimeter on the real board: do the two pins beep?\n"
                "# reason (explained in ../inferred.txt) | name | pin | pin | result (yes / no)\n"
                "# The strongest reasons come first; B6 is the weakest; B2, the supply pins, is last.\n")
        for reason, name, a, b in rows:
            f.write("%s | %-8s | %-7s | %-7s |\n" % (reason, name, a, b))
    return len(rows)


def read_sheets():
    sheets = []
    for line in open(os.path.join(HERE, "sheets.txt"), encoding="utf-8"):
        line = line.split("#")[0].strip()
        if line:
            f, title, refs = [s.strip() for s in line.split("|")]
            sheets.append((f, title, refs.split()))
    return sheets


def label(net, x, y, pin_angle, key):
    """A label at the open end of a pin. It points away from the symbol."""
    ang = {0: 180, 180: 0, 90: 270, 270: 90}[pin_angle]
    just = "right" if ang in (180, 270) else "left"
    return ('(global_label "%s" (shape passive) (at %.2f %.2f %d) (effects (font (size 1.27 1.27)) (justify %s)) (uuid "%s")'
            ' (property "Intersheetrefs" "${INTERSHEET_REFS}" (at 0 0 0) %s))' % (net, x, y, ang, just, uid("label", key), HIDE))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kicad", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    parts, points = read_board()
    by_hand = read_chips()
    net_of, inferred, problems = read_nets()
    print("pairs of pins to test with a multimeter (out/beep-test.txt):", write_beep_list())
    sheets = read_sheets()
    type_of = {c["ref"]: c["type"].strip("?()") for c in parts}
    pins_of = {c["ref"]: c["pins"] for c in parts}
    other = {}                                   # connectors and resistor packs: ref -> pad names
    for name, _x, _y in points:
        ref, pad = name.split("-")
        other.setdefault(ref, []).append(pad)

    # the symbol of every part: (lib_id, name inside the library, block, units)
    own_lib = {}                                 # symbols made here, for the project's own library
    sym = {}
    for ref in [r for _f, _t, refs in sheets for r in refs]:
        if ref in other:
            name = "%s_%dpads" % ("header" if ref.startswith("J") else "resistor_pack", len(other[ref]))
            if name not in own_lib:
                own_lib[name] = box_symbol(name, [(p, "pad_" + p, "passive") for p in other[ref]], two_sides=False)
            block, lib = own_lib[name], "TD720"
        else:
            ty = type_of[ref]
            if ty in KICAD_SYMBOL:
                lib, name = KICAD_SYMBOL[ty]
            else:
                m = re.match(r"(?:N)?74(?:LS|ALS|AS|S|F)?(\d+)$", ty)
                lib, name = ("74xx", "74LS" + m.group(1)) if m else (None, None)
            block = None
            if lib:
                name, block = kicad_symbol(a.kicad, lib, name)
            if not block:                        # no KiCad symbol: a box from the hand-made pin table
                lib, name = "TD720", re.sub(r"[^A-Za-z0-9]", "_", ty)
                if name not in own_lib:
                    table = by_hand.get(ty, {})
                    pins = [(str(n), table.get(str(n), ("pin_%d" % n, "passive"))[0],
                             table.get(str(n), ("", "passive"))[1]) for n in range(1, pins_of[ref] + 1)]
                    own_lib[name] = box_symbol(name, pins)
                block = own_lib[name]
        sym[ref] = (lib + ":" + name, name, block, units_of(name, block))

    root = uid("root")
    drawn = traced = guessed = 0
    summary = []
    for page, (fname, title, refs) in enumerate(sheets, start=2):
        sheet_id = uid("sheet", fname)
        libs, body = {}, []
        x, y, row_h = 25.4, 45.72, 0.0
        used_w = 0.0                                 # how far to the right the parts reach
        sheet_pins = sheet_traced = sheet_inferred = 0
        for ref in refs:
            lib_id, name, block, units = sym[ref]
            libs[lib_id] = '(symbol "%s"' % lib_id + block[len('(symbol "%s"' % name):]
            shared = units.get(0, [])
            for unit in sorted(u for u in units if u > 0):
                pins = units[unit] + shared
                if not pins:
                    continue
                xs, ys = [p[3] for p in pins], [p[4] for p in pins]
                upright = any(p[5] in (90, 270) for p in pins)
                w = max(xs) - min(xs) + 2 * 17.78 + 7.62
                h = max(ys) - min(ys) + 12.7 + (2 * 15.24 if upright else 0)
                if x + w > WRAP and x > 25.4:     # next row of the page
                    x, y, row_h = 25.4, y + row_h, 0.0
                sx = round((x + w / 2) / 2.54) * 2.54
                sy = round((y + h / 2) / 2.54) * 2.54
                ext = ["(symbol (lib_id \"%s\") (at %.2f %.2f 0) (unit %d) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid \"%s\")"
                       % (lib_id, sx, sy, unit, uid("sym", ref, unit)),
                       # the part number and the type stand to the left of the middle, clear of the supply pins
                       # that leave the symbol at the top and bottom
                       '(property "Reference" "%s" (at %.2f %.2f 0) %s)' % (ref, sx - 12.7, sy - (max(ys) - min(ys)) / 2 - 3.81, BOLD),
                       '(property "Value" "%s" (at %.2f %.2f 0) %s)' % (type_of.get(ref, name), sx - 12.7, sy + (max(ys) - min(ys)) / 2 + 3.81, FONT),
                       '(property "Footprint" "" (at %.2f %.2f 0) %s)' % (sx, sy, HIDE),
                       '(property "Datasheet" "" (at %.2f %.2f 0) %s)' % (sx, sy, HIDE)]
                for num, _n, _k, _px, _py, _a in pins:
                    ext.append('(pin "%s" (uuid "%s"))' % (num, uid("pin", ref, unit, num)))
                ext.append('(instances (project "%s" (path "/%s/%s" (reference "%s") (unit %d)))))'
                           % (PROJECT, root, sheet_id, ref, unit))
                body.append("\n".join(ext))
                for num, _n, _k, px, py, ang in pins:
                    sheet_pins += 1
                    net = net_of.get("%s-%s" % (ref, num))
                    if net:
                        sheet_traced += 1
                        body.append(label(net, sx + px, sy - py, ang, (ref, unit, num)))
                        if "%s-%s" % (ref, num) in inferred:
                            sheet_inferred += 1
                            dx = {0: -13.97, 180: 13.97}.get(ang, 7.62)     # beside the label of a pin that points up or down
                            body.append('(text "inferred" (exclude_from_sim no) (at %.2f %.2f 0) (effects (font (size 0.8 0.8))) (uuid "%s"))'
                                        % (sx + px + dx, sy - py, uid("inf", ref, unit, num)))
                x += w
                used_w = max(used_w, x)
                row_h = max(row_h, h)
        drawn += sheet_pins
        traced += sheet_traced - sheet_inferred
        guessed += sheet_inferred
        summary.append((fname, title, sheet_id, page, len(refs), sheet_pins, sheet_traced))
        note = ("TD720 graphics board (965660, version B) - %s\\n"
                "DRAFT, NOT CHECKED. Drawn by a program from photos of the two sides of the board.\\n"
                "Pins with the same label are joined. A label N... is a traced net. The word 'inferred' beside a label\\n"
                "means the join is worked out from what the chips are, not seen; it is to be tested on the real board.\\n"
                "A pin with no label is not traced yet. On this sheet: %d pins, %d traced, %d inferred."
                % (title, sheet_pins, sheet_traced - sheet_inferred, sheet_inferred))
        with open(os.path.join(a.out, fname + ".kicad_sch"), "w", newline="\n", encoding="utf-8") as f:
            # the page is made as big as its parts need, and never narrower than A4 lying down
            page_w = max(297.0, round(used_w + 25.4))
            page_h = max(148.0, round(y + row_h + 58.42))      # room for the title block below the parts
            f.write('(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "%s") (paper "User" %d %d)\n'
                    % (uid("file", fname), page_w, page_h))
            f.write('(title_block (title "%s") (rev "draft, not checked") (company "RetroCore Labs")'
                    ' (comment 1 "TD720 graphics board 965660, version B: traced from photos"))\n' % title)
            f.write("(lib_symbols\n%s\n)\n" % "\n".join(libs[k] for k in sorted(libs)))
            f.write('(text "%s" (exclude_from_sim no) (at 25.4 17.78 0) (effects (font (size 1.524 1.524)) (justify left top)) (uuid "%s"))\n'
                    % (note, uid("note", fname)))
            f.write("\n".join(body))
            f.write('\n(sheet_instances (path "/" (page "%d")))\n(embedded_fonts no))\n' % page)

    # the top sheet: one block per sheet
    with open(os.path.join(a.out, PROJECT + ".kicad_sch"), "w", newline="\n", encoding="utf-8") as f:
        f.write('(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "%s") (paper "A3")\n' % root)
        f.write('(title_block (title "TD720 graphics board - traced draft") (rev "draft, not checked") (company "RetroCore Labs") (comment 1 "Tandberg part 965660, version B: traced from photos"))\n')
        f.write("(lib_symbols)\n")
        f.write('(text "TD720 graphics board, Tandberg part 965660, version B - the wiring as traced so far\\n'
                'DRAFT, NOT CHECKED. Drawn by a program from photos of the two sides of the board.\\n'
                'Each block is one sheet. Of the %d pins drawn, %d have a traced net and %d more an inferred one." (exclude_from_sim no) (at 30.48 22.86 0)'
                ' (effects (font (size 1.524 1.524)) (justify left top)) (uuid "%s"))\n' % (drawn, traced, guessed, uid("note", "root")))
        for k, (fname, title, sheet_id, page, n_parts, n_pins, n_traced) in enumerate(summary):
            bx, by = 30.48 + (k % 3) * 124.46, 50.8 + (k // 3) * 55.88
            f.write('(sheet (at %.2f %.2f) (size 101.6 40.64) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (fields_autoplaced yes)'
                    ' (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000)) (uuid "%s")'
                    ' (property "Sheetname" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) (justify left bottom)))'
                    ' (property "Sheetfile" "%s.kicad_sch" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) (justify left top)))'
                    ' (instances (project "%s" (path "/%s" (page "%d")))))\n'
                    % (bx, by, sheet_id, fname, bx, by - 0.7, fname, bx, by + 41.34, PROJECT, root, page))
            f.write('(text "%s\\n%d parts, %d pins, %d with a traced net" (exclude_from_sim no) (at %.2f %.2f 0)'
                    ' (effects (font (size 1.27 1.27)) (justify left top)) (uuid "%s"))\n'
                    % (title, n_parts, n_pins, n_traced, bx + 2.54, by + 2.54, uid("blocktext", fname)))
        f.write('(sheet_instances (path "/" (page "1")))\n(embedded_fonts no))\n')

    with open(os.path.join(a.out, "TD720.kicad_sym"), "w", newline="\n", encoding="utf-8") as f:
        f.write('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n')
        f.write("\n".join(own_lib[k] for k in sorted(own_lib)))
        f.write("\n)\n")
    with open(os.path.join(a.out, "sym-lib-table"), "w", newline="\n", encoding="utf-8") as f:
        f.write('(sym_lib_table\n  (version 7)\n  (lib (name "TD720")(type "KiCad")(uri "${KIPRJMOD}/TD720.kicad_sym")(options "")'
                '(descr "Boxes for the TD720 parts KiCad has no symbol for"))\n)\n')
    with open(os.path.join(a.out, PROJECT + ".kicad_pro"), "w", newline="\n", encoding="utf-8") as f:
        f.write('{\n  "meta": {\n    "filename": "%s.kicad_pro",\n    "version": 3\n  },\n  "sheets": [\n    [\n      "%s",\n      "Root"\n    ]'
                % (PROJECT, root))
        for fname, _t, sheet_id, _p, _a, _b, _c in summary:
            f.write(',\n    [\n      "%s",\n      "%s"\n    ]' % (sheet_id, fname))
        f.write('\n  ],\n  "schematic": {\n    "legacy_lib_dir": "",\n    "legacy_lib_list": []\n  },\n  "boards": [],\n'
                '  "libraries": {\n    "pinned_footprint_libs": [],\n    "pinned_symbol_libs": []\n  }\n}\n')
    print("sheets: %d  pins drawn: %d  traced: %d  inferred: %d" % (len(summary), drawn, traced, guessed))
    for p in problems:
        print("CLASH:", p)


if __name__ == "__main__":
    main()
