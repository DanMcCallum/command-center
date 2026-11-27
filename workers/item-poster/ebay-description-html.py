#!/usr/bin/env python3
"""Turn the plain-block DESCRIPTION of an ebay_item.md into the small HTML
eBay's description editor takes in "Show HTML Code" mode.

Usage: ebay-description-html.py <path/to/ebay_item.md>   (HTML on stdout)

ALL-CAPS header lines become bold paragraphs, "- " lines a list, everything
else a paragraph. No styles, scripts or links: eBay strips active content.
"""
import html
import re
import sys


def render(description):
    out, bullets = [], []

    def flush():
        if bullets:
            out.append("<ul>" + "".join("<li>%s</li>" % b for b in bullets) + "</ul>")
            bullets.clear()

    for raw in description.splitlines():
        line = raw.strip()
        if not line:
            flush()
            continue
        text = html.escape(line, quote=False)
        if line.startswith("- "):
            bullets.append(html.escape(line[2:].strip(), quote=False))
            continue
        flush()
        if re.fullmatch(r"[A-Z][A-Z &]+", line):
            out.append("<p><b>%s</b></p>" % text)
        else:
            out.append("<p>%s</p>" % text)
    flush()
    return "".join(out)


def main():
    text = open(sys.argv[1], encoding="utf-8").read()
    m = re.search(r"^## DESCRIPTION.*?\n(.*?)(?=^## )", text, re.S | re.M)
    if not m:
        sys.exit("no DESCRIPTION section in %s" % sys.argv[1])
    sys.stdout.write(render(m.group(1).strip()))


if __name__ == "__main__":
    main()
