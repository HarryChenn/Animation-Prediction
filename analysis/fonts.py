"""Cut the fonts down to the characters the page uses.

    mkdir -p data/fonts && cd data/fonts
    npm pack @fontsource/source-serif-4 @fontsource/noto-serif-sc @fontsource/noto-serif-jp @ibm/plex-sans @ibm/plex-sans-sc @ibm/plex-sans-jp
    for f in *.tgz; do mkdir ${f%-*} && tar xzf $f -C ${f%-*}; done
    cd ../.. && python analysis/fonts.py data/fonts

Titles are set in Noto Serif, with the Latin letters of Source Serif, and everything else in IBM Plex Sans, all under
the SIL Open Font License 1.1.
Chinese and Japanese draw many characters differently, so each has its own files. `words` holds what the front
page needs, `names` the titles of the newer shows and `older` those of all others; `fonts.css` has the browser
load only what appears on the screen. Run it again when words or data change; a test tells when a character is missing.
"""
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
OUT = DOCS / "fonts"
WIDE = set(map(ord, "“”…—"))  # as wide as a Chinese character in Chinese and Japanese text
LANGUAGES = {"zh": 1, "ja": 0}  # and where their title stands in a pair of names
SERIF = "fontsource-noto-serif-{}/package/files/noto-serif-{}-{}-700-normal.woff2"
LATIN = "fontsource-source-serif-4/package/files/source-serif-4-{}-700-normal.woff2"
SANS = "ibm-plex-sans{}/package/fonts/complete/woff/{}IBMPlexSans{}-{}.woff"
REGION = {"zh": "sc", "ja": "jp"}
WEIGHTS = {"Title": {"Bold": "400 900"}, "Text": {"Regular": "400 500", "SemiBold": "600 900"}}


def read(name):
    return (DOCS / name).read_text(encoding="utf-8")


def data(name):
    return json.loads(read(name).split("=", 1)[1].rstrip(";\n"))


def is_wide(c):
    return c >= 0x2E80 or c in WIDE


def wanted():
    """{family: {file: characters}}"""
    html, script, words = read("index.html"), read("page.js"), read("text.js")
    start = {k: re.search(rf"^\s*{k}:\{{|TEXT\.{k}\s*=", words, re.M).start() for k in ("en", "zh", "ja")}
    text = {"zh": words[start["zh"]:start["ja"]], "ja": words[start["ja"]:]}
    names, more, shows = data("names.js"), data("search.js"), data("shows.js")
    newer = data("data.js")["prediction"]["titles"]
    headings = re.findall(r'<h[12][^>]*data-i="(\w+)"', html)
    headings += set(re.findall(r"\b(n[A-Z]\w+):'", words))  # the names of the six topics
    picks = set(re.findall(r"""'((?:[^'\\]|\\.)*)'|"([^"]*)\"""", re.search(r"const PICKS=\[(.*?)\]\.map", script).group(1)))
    picks = {a or b for a, b in picks}
    front = [p for t, p in zip(newer, names["titles"]) if t[0] in picks]
    front += [e[1:3] for k in ("hits", "studios", "quality") for e in names["examples"][k]]

    def leaves(x):
        if isinstance(x, dict):
            x = list(x.values())
        return [x] if isinstance(x, str) else [s for y in x for s in leaves(y)] if isinstance(x, list) else []

    codes = lambda strings: {ord(c) for s in strings for c in s}
    out, everything = {}, codes([html, words, script, *leaves(newer), *leaves(names), *leaves(more["titles"]),
                                 *leaves(more["names"]), *leaves(shows)])
    for lang, i in LANGUAGES.items():
        said = [m.group(1) for k in headings for m in [re.search(rf"\b{k}:'((?:[^'\\]|\\.)*)'", text[lang])] if m]
        rest = codes(leaves(names)) if lang == "zh" else codes(p[i] for p in names["titles"] + names["studios"])
        # Under a Chinese title stands the Japanese one.
        shown = [0, 1] if lang == "zh" else [i]
        old = {"Title": codes([p[i] for p in more["names"]]),
               "Text": codes([p[j] for p in more["names"] for j in shown] + [s[6 + j] for s in shows for j in shown])}
        first = {"Title": codes(said + [p[i] for p in front]), "Text": codes([text[lang], "中文日本語"] + [p[j] for p in front for j in shown])}
        for family in ("Title", "Text"):
            a = {c for c in first[family] if is_wide(c)}
            b = {c for c in (rest if family == "Text" else codes(p[i] for p in names["titles"])) if is_wide(c)} - a
            c_ = {c for c in old[family] if is_wide(c)} - a - b
            out[f"{family} {lang.upper()}"] = {"words": a, "names": b, "older": c_}
    narrow = set(range(0x20, 0x7F)) | {c for c in everything if 0x7F < c < 0x2E80}
    out["Title"] = {"latin": narrow}
    out["Text"] = {"latin": narrow, "languages": codes(["中文日本語"])}  # for the language buttons of the English page
    return out


def sources(folder, family, lang, weight):
    """The files to take characters from, in order."""
    folder = Path(folder)
    order = [lang] if lang else ["zh", "ja"]
    if family == "Title":
        parts = {"zh": "chinese-simplified", "ja": "japanese"}
        found = [folder / LATIN.format(part) for part in ("latin", "latin-ext", "greek")] * (not lang)
        found += [folder / SERIF.format(REGION[k], REGION[k], part) for k in order for part in ("latin", "latin-ext", parts[k], "extra")]
    else:
        found = [folder / SANS.format("", "", "", weight)] * (not lang)
        found += [folder / SANS.format("-" + REGION[k], "hinted/", REGION[k].upper(), weight) for k in order]
    return found


def ranges(codes):
    out = []
    for c in sorted(codes):
        if out and out[-1][1] == c - 1:
            out[-1][1] = c
        else:
            out.append([c, c])
    return ",".join(f"U+{a:X}" + (f"-{b:X}" if b > a else "") for a, b in out)


def covered(css, family):
    """The characters fonts.css knows about: those in the files, and those the font does not have."""
    parts = re.findall(rf'font-family:"{family}";[^}}]*unicode-range:([^}}]*)}}|/\* {family} lacks ([^*]*) \*/', css)
    found = re.findall(r"U\+([0-9A-F]+)(?:-([0-9A-F]+))?", " ".join(a + b for a, b in parts))
    return {c for a, b in found for c in range(int(a, 16), int(b or a, 16) + 1)}


def cut(source, codes, target, family):
    """Write the characters of one font file that are wanted. Returns which."""
    from fontTools import subset
    from fontTools.ttLib import TTFont
    font = TTFont(source)
    here = set(font.getBestCmap()) & codes
    if here:
        # Only Latin letters need kerning.
        features = ["kern", "liga", "mark"] if any(c < 0x2000 for c in here) else []
        tool = subset.Subsetter(subset.Options(layout_features=features, hinting=False, notdef_outline=True,
                                               drop_tables=["meta"], name_IDs=[0, 1, 2, 4, 6, 13, 14]))
        tool.populate(unicodes=here)
        tool.subset(font)
        # The licence reserves the name "Plex" for the unchanged font.
        for record in font["name"].names:
            if record.nameID in (1, 4, 6):
                record.string = "Page" + family.replace(" ", "")
        font.flavor = "woff2"
        font.save(target)
    return here


def piece(job):
    """One set of characters in one weight: its lines for fonts.css and a line for the reader."""
    folder, name, part, codes, weight = job
    family, lang = (name.lower().split() + [""])[:2]
    css, left, size, n = "", set(codes), 0, 0
    for source in sources(folder, name.split()[0], lang, weight):
        if not left:
            break
        words = [family, lang, part, weight.lower() if family == "text" else "", str(n or "")]
        file = "-".join(filter(None, words)) + ".woff2"
        done = cut(source, left, OUT / file, name)
        if done:
            css += (f'@font-face{{font-family:"{name}";src:url({file}) format("woff2");'
                    f"font-weight:{WEIGHTS[name.split()[0]][weight]};font-display:swap;unicode-range:{ranges(done)}}}\n")
            size, n, left = size + (OUT / file).stat().st_size, n + 1, left - done
    if left:
        css += f"/* {name} lacks {ranges(left)} */\n"
    return css, (f"{name:9}{part:10}{weight:9}{len(codes) - len(left):5} characters in {n} files, {size // 1024:4} KB; "
                 f"not in the font: {''.join(map(chr, sorted(left))) or 'none'}")


def main(folder):
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.woff2"):
        old.unlink()
    jobs = [(folder, name, part, codes, weight) for name, parts in wanted().items() for part, codes in parts.items()
            for weight in WEIGHTS[name.split()[0]] if (part, weight) != ("languages", "Regular")]
    with ProcessPoolExecutor(3) as pool:
        done = list(pool.map(piece, jobs))
    print("\n".join(line for _, line in done))
    head = "/* Written by analysis/fonts.py from Source Serif, Noto Serif and IBM Plex Sans, SIL Open Font License 1.1, see OFL.txt. */\n"
    (OUT / "fonts.css").write_text(head + "".join(css for css, _ in done), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
