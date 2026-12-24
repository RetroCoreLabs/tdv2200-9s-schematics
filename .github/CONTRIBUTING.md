# Contributing to tdv2200-9s-schematics

Thanks for looking. This file says what you need, what a change to the drawing must carry, and what
will get a change sent back.

---

## What you need

| # | Requirement | How to check |
|---|---|---|
| 1 | KiCad 9 (9.0.7 was used) | `kicad-cli version` |
| 2 | Python 3, for the documentation checker | `python --version` |

Open `kicad/TDV2200_9S.kicad_pro` in KiCad. The block symbols are in the project library
`kicad/TDV2200_9S.kicad_sym` (listed in `kicad/sym-lib-table`) and embedded in each sheet.

## The one rule: no fact without a source

This is a **logical** schematic, drawn from the firmware and the documents cited on every sheet.
It is not traced from a board.

 - **Every part, net, address and signal needs a source**: a firmware address, a file, a manual page
   or a photo. Write it in the sheet's text note and add a row to `docs/SOURCES.md`.
 - **Anything not known is drawn as a box marked `NOT KNOWN: ...`.** Never an invented part number,
   pin number, value, connector pinout or chip type. A generic block ("Z80 CPU", "6845-type display
   chip") is fine when the firmware proves the function.
 - **Say how sure a fact is.** Read again in the ROM, read in another emulator's source, read from a
   photo, or reconstructed from arithmetic - each is labelled in `docs/SOURCES.md`.
 - **A real board traced, photographed or measured beats everything here.** If you have one, a
   change that replaces a NOT KNOWN box with what is on the board is the most welcome change there is.
 - **No ROM images.** Name a ROM by its label, part number and checksum; do not add the image.

## Checking a change

```powershell
# from the repository root
kicad-cli sch erc --severity-all kicad\TDV2200_9S.kicad_sch
kicad-cli sch export pdf -o docs\TDV2200_9S-schematic.pdf kicad\TDV2200_9S.kicad_sch
python eng\gen_sheet_pages.py --svg
python eng\check-docs.py
```

`gen_sheet_pages.py --svg` writes the sheet pages in `docs/sheets/` and their drawings from the
KiCad files (it needs `kicad-cli`); commit them with the sheet change. CI runs it with `--check`
and fails when a page does not match the sheets.

### The documentation site

MkDocs Material, configured in `eng/docs-site/mkdocs.yml`, published to GitHub Pages by
`.github/workflows/docs.yml` on every push to `master`. Build it locally before pushing:

```powershell
# from the repository root
pip install -r eng\docs-site\requirements.txt
mkdocs build --strict -f eng\docs-site\mkdocs.yml -d <a folder outside the checkout>
```

The output folder must be outside the checkout, because the site's source folder is the
repository root. The build must finish with no warnings.

ERC must report 0 errors. Export the PDF again after every change to a sheet, so the PDF and the
project never disagree. `check-docs.py` must exit 0. It fails on a relative link that does not
resolve, a relative link that escapes the repository root, and a machine-specific absolute path.

> [!WARNING]
> **Never put an absolute path in anything committed here.** A drive letter or a home directory is
> correct on exactly one machine, and this repository is public. A path inside the repository goes
> repo-relative; another repository is named, not located; anything kept outside is described.

## Plain words

In sheet notes, commit messages and documentation alike. No jargon where a normal word works.

### Naming

The standard is `NAMING.md`, kept beside the repositories. The organisation is **RetroCoreLabs**;
the old name `HackerCorpLabs` is retired and must not appear in anything new.

---

## Submitting a change

 1. Branch off `master`. Do not commit to `master` directly.
 2. One logical change per commit. A commit message says **what changed and why**, in plain
    words, and names the source of any new fact.
 3. ERC, the PDF export and `check-docs.py` pass before you open the pull request.
 4. Say in the pull request what you checked and how.
 5. If something is still unknown, leave it as a NOT KNOWN box. A known gap that is written down is
    fine. One that is hidden behind a plausible part is not.

---

## Licence

By contributing you agree your work is licensed under Creative Commons Attribution-ShareAlike 4.0
International (CC BY-SA 4.0), the licence in [LICENSE](../LICENSE).
