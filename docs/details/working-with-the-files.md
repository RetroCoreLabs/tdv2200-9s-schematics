# Working with the files

How to open, check and rebuild the drawing and these pages, and how to contribute.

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

## The trace of the real board

The folder `trace/` holds the program that reads the board from photos, its input files and its
output. Its own README says how it works. It needs Python 3 with OpenCV and NumPy, and the four
photos of the board (they are not in this repository). After a run, the draft drawing and the
pages under [The traced board](../traced-board/index.md) are written again with:

```powershell
# from the repository root
python trace\pcbtrace.py --photos <folder with the photos> --work <a scratch folder> build
python trace\kicad_sheets.py --kicad <KiCad symbols folder> --out trace\kicad-draft
python trace\pages.py --svg
python eng\check-docs.py
```

The last two need no photos: `pages.py` reads the text files in `trace/` only.

## Contributing

See [.github/CONTRIBUTING.md](../../.github/CONTRIBUTING.md). Every new fact needs its source in
[docs/SOURCES.md](../SOURCES.md). Security problems go through
[.github/SECURITY.md](../../.github/SECURITY.md), never a public issue.
