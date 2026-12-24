"""MkDocs hooks for the TDV2200_9S site.

Links in the Markdown to files that are not on the site (.github/CONTRIBUTING.md, the kicad/
folder) work on github.com but would be broken on the site. This hook points them at the same
file on GitHub, and logs a WARNING for a relative link whose target does not exist at all, so
`mkdocs build --strict` fails on it.

GitHub's alert syntax (> [!IMPORTANT]) is turned into a Material admonition, so it renders as a
box on the site as it does on github.com.
"""
import logging
import os
import re

log = logging.getLogger("mkdocs.hooks.tdv2200_9s")
REPO = "https://github.com/RetroCoreLabs/tdv2200-9s-schematics"
BRANCH = "master"
LINK = re.compile(r"\]\(([^)#\s]+)(#[^)\s]*)?\)")
ALERT = re.compile(r"^> \[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\n((?:>.*\n?)*)", re.M)


def on_page_markdown(markdown, page, config, files):
    root = config["docs_dir"]
    here = os.path.dirname(page.file.src_path)

    def fix(m):
        target, anchor = m.group(1), m.group(2) or ""
        if re.match(r"^[a-z]+:", target):
            return m.group(0)
        rel = os.path.normpath(os.path.join(here, target)).replace(os.sep, "/")
        f = files.get_file_from_path(rel)
        if f is not None and not f.inclusion.is_excluded():
            return m.group(0)
        full = os.path.join(root, rel)
        if os.path.isdir(full):
            return "](" + REPO + "/tree/" + BRANCH + "/" + rel.rstrip("/") + anchor + ")"
        if os.path.isfile(full):
            return "](" + REPO + "/blob/" + BRANCH + "/" + rel + anchor + ")"
        log.warning("%s: link to %s, which does not exist", page.file.src_path, target)
        return m.group(0)

    # Links inside an HTML comment (a parked image block) are not links on the page.
    parts = re.split(r"(<!--.*?-->)", markdown, flags=re.S)
    markdown = "".join(p if p.startswith("<!--") else LINK.sub(fix, p) for p in parts)

    def alert(m):
        kind = m.group(1).lower()
        if kind == "caution":
            kind = "danger"
        body = re.sub(r"^> ?", "    ", m.group(2), flags=re.M)
        return "!!! " + kind + NEWLINE + body

    return ALERT.sub(alert, markdown)


NEWLINE = chr(10)
