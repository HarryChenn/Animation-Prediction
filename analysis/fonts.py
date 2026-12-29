"""Cut the title font down to the characters the page uses.

    npm pack @chinese-fonts/mkzyt && tar xzf chinese-fonts-mkzyt-*.tgz
    python analysis/fonts.py package

The font is MaokenZhuyuanTi, SIL Open Font License 1.1. It writes docs/fonts/: `latin.woff2`,
`words.woff2` with every other character of the page's own words, `names.woff2` with those only titles and
studios need, `older.woff2` with those of the older shows, which only load with the search, and `fonts.css`, which has the browser load only the files it needs.
Run it again when words or data change; the tests tell when a character is missing.
"""
import json
import re
import sys
import tempfile
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
OUT = DOCS / "fonts"
QUOTES = set(map(ord, "‘’“”"))  # as wide as a Chinese character in this font, so left to the text font


def characters(*files):
    return {ord(c) for f in files for c in (DOCS / f).read_text(encoding="utf-8")}


def wanted():
    more = json.loads((DOCS / "search.js").read_text(encoding="utf-8").split("=", 1)[1].rstrip(";\n"))
    words, names = characters("index.html", "text.js") - QUOTES, characters("names.js", "data.js") - QUOTES
    older = {ord(c) for t, pair in zip(more["titles"], more["names"]) for n in (t[0], t[1], *pair) for c in n} - QUOTES
    latin = set(range(0x20, 0x7F)) | {c for c in words | names | older if c < 0x2E80}
    return {"latin": latin, "words": words - latin, "names": names - words - latin,
            "older": older - names - words - latin}


def ranges(codes):
    out = []
    for c in sorted(codes):
        if out and out[-1][1] == c - 1:
            out[-1][1] = c
        else:
            out.append([c, c])
    return ",".join(f"U+{a:X}" + (f"-{b:X}" if b > a else "") for a, b in out)


def covered(css):
    """The characters fonts.css knows about: those in the files, and those the font does not have."""
    found = re.findall(r"U\+([0-9A-F]+)(?:-([0-9A-F]+))?", css)
    return {c for a, b in found for c in range(int(a, 16), int(b or a, 16) + 1)}


def cut(pieces, codes, target):
    from fontTools import merge, subset
    from fontTools.ttLib import TTFont
    done = set()
    with tempfile.TemporaryDirectory() as tmp:
        parts = []
        for i, piece in enumerate(pieces):
            font = TTFont(piece)
            here = (set(font.getBestCmap()) & codes) - done
            if not here:
                continue
            done |= here
            options = subset.Options(layout_features=[], notdef_outline=True, name_IDs=[0, 1, 2, 4, 5, 6, 13, 14])
            tool = subset.Subsetter(options)
            tool.populate(unicodes=here)
            tool.subset(font)
            for table in ("GSUB", "GPOS", "GDEF", "vhea", "vmtx", "VORG"):
                if table in font:
                    del font[table]
            font.flavor = None
            parts.append(f"{tmp}/{i}.ttf")
            font.save(parts[-1])
        font = merge.Merger().merge(parts) if len(parts) > 1 else TTFont(parts[0])
        font.flavor = "woff2"
        font.save(target)
    return done


def main(package):
    pieces = sorted(Path(package).glob("dist/*/*.woff2"))
    OUT.mkdir(exist_ok=True)
    css = "/* Written by analysis/fonts.py. MaokenZhuyuanTi, SIL Open Font License 1.1, see OFL.txt. */\n"
    for name, codes in wanted().items():
        done = cut(pieces, codes, OUT / f"{name}.woff2")
        css += (f'@font-face{{font-family:"Title";src:url({name}.woff2) format("woff2");font-weight:400 900;'
                f"font-display:swap;unicode-range:{ranges(done)}}}\n")
        if codes - done:
            css += f"/* Not in the font: {ranges(codes - done)} */\n"
        print(name, len(done), "characters,", (OUT / f"{name}.woff2").stat().st_size // 1024, "KB; not in the font:", ranges(codes - done) or "none")
    (OUT / "fonts.css").write_text(css, encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
