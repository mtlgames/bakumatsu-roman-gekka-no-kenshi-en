"""ngtext.py: faithful English for the Neo Geo version (The Last Blade, MAME set `lastblad`; D35).

The arcade's messages sit in P2 bank 2: a table at 0x2C0000 of 674 x 4 big-endian pointers (Japanese, English,
Spanish, Portuguese), and the strings after it, 0x2C2A20..0x2FC5F4, in table order. A string is u16 codes ending
in 0xFFFF: 0xFF00 new line, 0xFF01-0xFF14 controls (FF10-FF14 page time, as on PS1), else a fix-layer glyph
code (8x16: tiles code and code+0x20; Japanese glyphs are 16x16: code, code+1 and the two below). English is
capitals only (0x300 = A). MAME stores P ROMs byte-swapped.

The Japanese is the PS1's own text (TEMP.000 = message 0 ...): `align` learns each Japanese glyph code from our
PS1 script and finds each message's PS1 string; `extract` writes neogeo/script.tsv with SNK's English beside it
and `en` filled from our PS1 English (capitals, re-wrapped); `build` writes our `en` into the English slots,
repacks the string block and repoints the table. Japanese, Spanish and Portuguese are copied as shipped.

    python -X utf8 neogeo/ngtext.py align       # -> neogeo/glyphs.tsv, work/neogeo/match.tsv
    python -X utf8 neogeo/ngtext.py extract     # -> neogeo/script.tsv (keeps any `en` already edited)
    python -X utf8 neogeo/ngtext.py check       # charset and line widths of `en`
    python -X utf8 neogeo/ngtext.py build       # -> build/neogeo/lastblad.zip, build/neogeo/234-p2.sp2
    python -X utf8 neogeo/ngtext.py preview 000 661 "TEXT:LINE/LINE"   # QA: build/neogeo/preview/lastblad.zip
                                                # shows these in the How to Play slots (neogeo/preview.sh)
"""
import collections
import csv
import difflib
import glob
import hashlib
import json
import os
import re
import struct
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ZIP = os.path.join(ROOT, "rom", "lastblad.zip")
P2 = "234-p2.sp2"
P2_SHA1 = "1ff31c0b0f4f9ddbedaf4bcf927faaae81892ec7"
GLYPHS = os.path.join(HERE, "glyphs.tsv")
SCRIPT = os.path.join(HERE, "script.tsv")
MATCH = os.path.join(ROOT, "work", "neogeo", "match.tsv")
OUT = os.path.join(ROOT, "build", "neogeo")

TABLE, N, BLOCK_END = 0x2C0000, 674, 0x2FC5F4
# Our English is ~20% longer than SNK's: what the block can't hold goes to bank 2's 0xFF padding at the end of
# other sections (the text task maps bank 2 once, jsr $4633c d0=2 at P1 0x3E5D8, so it must stay in bank 2).
# Each region starts SPILL_MARGIN bytes into the padding; build checks it is still all 0xFF.
SPILL_MARGIN = 0x10
SPILL = [(0x2BF900 + SPILL_MARGIN, 0x2C0000), (0x222C52 + SPILL_MARGIN, 0x226000), (0x2209EC + SPILL_MARGIN, 0x221800)]
LANGS = "JEPS"  # pointer order per message: Japanese, English, Spanish, Portuguese
NL, END = 0xFF00, 0xFFFF
SPACE = 0x387

# English glyph codes (fix ROM 234-s1, the font SNK's English uses)
EN = {chr(65 + i): 0x300 + i for i in range(26)}
EN.update({str(d): 0x31A + d for d in range(6)})
EN.update({"6": 0x340, "7": 0x341, "8": 0x342, "9": 0x343, "?": 0x344, "!": 0x345, '"': 0x346, ":": 0x347,
           "~": 0x348, "-": 0x349, ".": 0x34C, ",": 0x34D, "(": 0x351, ")": 0x352, "'": 0x380, " ": SPACE})
EN_DEC = {v: k for k, v in EN.items()}
# what our PS1 English has that the font lacks
SUBST = {"—": "-", "♪": "", "…": "..."}


def swap(b):
    a = bytearray(b)
    a[0::2], a[1::2] = b[1::2], b[0::2]
    return bytes(a)


def load():
    raw = zipfile.ZipFile(ZIP).read(P2)
    got = hashlib.sha1(raw).hexdigest()
    if got != P2_SHA1:
        raise SystemExit(f"ngtext: {P2} SHA-1 {got}, expected {P2_SHA1}")
    return swap(raw), got


def table(s):
    return [struct.unpack_from(">I", s, TABLE + 4 * i)[0] for i in range(4 * N)]


def codes(s, a):
    out = []
    while True:
        x = struct.unpack_from(">H", s, a)[0]
        if x == END:
            return out
        out.append(x)
        a += 2


def messages(s):
    p = table(s)
    return [[codes(s, p[4 * i + k]) for k in range(4)] for i in range(N)]


# --- text forms ---------------------------------------------------------------------------------------------

def ctrl(x):
    return "\n" if x == NL else f"[{x:04X}]"


def en_text(cs):
    """SNK-style English codes -> text (unknown glyphs as <hex>)."""
    return "".join(ctrl(x) if x >= 0xFF00 else EN_DEC.get(x, f"<{x:X}>") for x in cs)


def jp_text(cs, gl):
    """Japanese codes -> text. Latin codes are the English font's letters (A / B buttons, where the PS1 has ○ / ×)."""
    return "".join(ctrl(x) if x >= 0xFF00 else EN_DEC[x] if x in EN_DEC else gl.get(x, "〓") for x in cs)


def encode_en(t):
    out = []
    for m in re.finditer(r"\[([0-9A-F]{4})\]|\n|.", t, re.S):
        g = m.group()
        if g == "\n":
            out.append(NL)
        elif m.group(1):
            out.append(int(m.group(1), 16))
        elif g in EN:
            out.append(EN[g])
        else:
            raise ValueError(f"no glyph for {g!r}")
    return out


def tsv_esc(t):
    return t.replace("\\", "\\\\").replace("\n", "\\n").replace("\t", "\\t")


def tsv_unesc(t):
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), t)


# --- PS1 script ----------------------------------------------------------------------------------------------

def ps1_strings():
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "script", "*.json"))):
        for e in json.load(open(f, encoding="utf8"))["strings"]:
            if "_g01" not in e["id"]:  # the group-1 copies repeat their tables
                out[e["id"]] = e
    return out


def ps1_chars(jp):
    """Japanese of a PS1 string as comparable tokens: glyphs, and the [84xx] marks (names' colon, quotes)."""
    out = []
    for m in re.finditer(r"\[(84[0-9A-F]{2}|FF[0-9A-F]{2})\]|.", jp, re.S):
        if m.group(1):
            if m.group(1).startswith("84") and m.group(1) != "8447":  # 8447: a PS1-only filler
                out.append(f"[{m.group(1)}]")
        elif not m.group().isspace():
            out.append(m.group())
    return out


def arc_codes(cs):
    return [x for x in cs if x < 0xFF00 and x != SPACE]


def cmd_align():
    s, _ = load()
    msgs = messages(s)
    ps = ps1_strings()
    pc = {k: ps1_chars(e["jp"]) for k, e in ps.items()}
    A = [arc_codes(m[0]) for m in msgs]
    # seed: TEMP.i is arcade message i wherever the lengths agree
    pairs = {i: f"TEMP.{i:03d}" for i in range(N) if f"TEMP.{i:03d}" in pc}
    gl = {}
    for it in range(4):
        cnt = collections.defaultdict(collections.Counter)
        for i, k in pairs.items():
            da = [gl.get(x, f"\0{x}") for x in A[i]]
            sm = difflib.SequenceMatcher(None, da, pc[k], autojunk=False)
            if it == 0 and len(A[i]) != len(pc[k]):
                continue
            for op, i1, i2, j1, j2 in sm.get_opcodes() if it else [("equal", 0, len(da), 0, len(da))]:
                if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):
                    for x, y in zip(A[i][i1:i2], pc[k][j1:j2]):
                        cnt[x][y] += 1
        gl = {x: c.most_common(1)[0][0] for x, c in cnt.items()}
        joined = {k: "".join(v) for k, v in pc.items()}
        pairs = {}
        for i, a in enumerate(A):
            if not a:
                continue
            da = "".join(gl.get(x, "〓") for x in a)
            pairs[i] = max(joined, key=lambda k: (difflib.SequenceMatcher(None, da, joined[k], autojunk=False)
                                                  .quick_ratio(), k.startswith("TEMP")))
    joined = {k: "".join(v) for k, v in pc.items()}
    os.makedirs(os.path.dirname(MATCH), exist_ok=True)
    with open(GLYPHS, "w", encoding="utf8", newline="") as f:
        f.write("code\tchar\n")
        for x in sorted(gl):
            f.write(f"{x:04X}\t{gl[x]}\n")
    exact = 0
    with open(MATCH, "w", encoding="utf8", newline="") as f:
        f.write("msg\tps1\tratio\n")
        for i in range(N):
            if i not in pairs:
                f.write(f"{i}\t\t0\n")
                continue
            da = "".join(gl.get(x, "〓") for x in A[i])
            r = difflib.SequenceMatcher(None, da, joined[pairs[i]], autojunk=False).ratio()
            exact += r == 1
            f.write(f"{i}\t{pairs[i]}\t{r:.2f}\n")
    unk = sum(1 for a in A for x in a if x not in gl)
    print(f"align: {len(gl)} glyph codes -> {os.path.relpath(GLYPHS, ROOT)}; {exact}/{N} messages match a PS1 "
          f"string exactly; {unk} glyphs unlabelled")


def glyphs():
    gl = {}
    with open(GLYPHS, encoding="utf8") as f:
        for row in list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))[1:]:
            gl[int(row[0], 16)] = row[1]
    return gl


# --- English layout ---------------------------------------------------------------------------------------------

WIDTH = 32  # characters a line (256 px): FF01/FF02/FF03 boxes wrap there by themselves (MAME, preview)
BUBBLE_WIDTH = 20  # FF09/FF0D: the story-battle speech bubbles wrap at 20


def box_width(t):
    """Line width of a string's box, from its header's first code."""
    return BUBBLE_WIDTH if t[:6] in ("[FF09]", "[FF0D]") else WIDTH
# who speaks in the endings: "KAEDE: ..." in our PS1 English, SNK's "KAEDE~ ..." with the rest hung under the speech
SPEAKERS = {"AKARI", "AMANO", "GAISEI", "JUZOH", "KAEDE", "KAGAMI", "LEE", "MORIYA", "MUSASHI", "OKINA", "SHIGEN",
            "SHIKYOH", "TROOPER", "WASHIZUKA", "YUKI", "ZANTETSU"}
SPEAKER = re.compile(r"^(" + "|".join(sorted(SPEAKERS)) + r"):\s+")


def head(cs):
    """Leading control codes of a string."""
    n = 0
    while n < len(cs) and cs[n] >= 0xFF01:
        n += 1
    return cs[:n]


def greedy(words, width, indent):
    out, cur = [], ""
    for w in words:
        if cur.strip() and len(cur) + 1 + len(w) > width:
            out.append(cur)
            cur = " " * indent + w
        else:
            cur = f"{cur} {w}" if cur.strip() else cur + w
    return out + [cur]


def wrap(line, width, indent=0, first=""):
    """`first` + line in as few lines as fit `width`, as even as they can be; later lines indented."""
    words = line.split(" ")
    n = len(greedy(words, width, indent)) if first == "" else len(greedy([first.rstrip()] + words, width, indent))
    for w in range(1, width + 1):  # the narrowest width that still needs only n lines
        ls = greedy(([first.rstrip()] if first else []) + words, w, indent)
        if len(ls) == n and all(len(x) <= width for x in ls):
            return ls
    return greedy(words, width, indent)


PAGE = 2  # the text box shows 2 lines, then pages (blank lines count); FF10-FF14 set each page's time
HEAD = re.compile(r"^(\[[0-9A-F]{4}\])+")


def body(t):
    return HEAD.sub("", t)


def pages(t):
    return -(-len(body(t).split("\n")) // PAGE)


def page_budget(jp, snk):
    """Pages our English may use: the Japanese's, as its timing codes were set for them. Win quotes (Japanese
    FF04, written vertically) get SNK's page count, at least one."""
    return max(pages(snk), 1) if jp.startswith("[FF04]") else max(pages(jp), pages(snk))


def set_line(ln, hang, width=WIDTH):
    """One source line -> (lines, hang): speakers as SNK writes them, the rest of a speech hung under the speech."""
    codes = re.match(r"^((?:\[[0-9A-F]{4}\])*)(.*)$", ln)
    pre, ln = codes.group(1), codes.group(2)
    m = SPEAKER.match(ln)
    if m:  # "KAEDE: IT'S HIM!!" -> "KAEDE~ IT'S HIM!!"
        hang = len(m.group(1)) + 2
        out = wrap(ln[m.end():], width, hang, first=m.group(1) + "~")
    elif not ln.strip():
        return [pre], 0
    else:
        out = [" " * hang + x for x in wrap(ln.strip(), width - hang, 0)]
    out[0] = pre + out[0]
    return out, hang


def visible(ln):
    return len(re.sub(r"\[[0-9A-F]{4}\]", "", ln))


def by_pages(src, width):
    """Lay the source lines out page by page as they stand (the Japanese's pages: same line count): each page's
    text may take both of its lines. None if a page can't hold its text."""
    out, hang = [], 0
    for p in range(0, len(src), PAGE):
        page = src[p:p + PAGE]
        last = p + PAGE >= len(src)

        def lay(lines, h):
            res = []
            for ln in lines:
                ls, h = set_line(ln, h, width)
                res += ls
            return res, h

        fit, h = lay(page, hang)  # each line as it is
        second = page[1] if len(page) == PAGE else None
        if len(fit) > PAGE and second is not None and not body(second).strip() and not HEAD.match(second):
            fit, h = lay(page[:1], hang)  # a text line and a plain blank: the text may take both lines
        if (len(fit) > PAGE and second is not None and body(second).strip() and not HEAD.match(second)
                and not SPEAKER.match(second)):
            fit, h = lay([page[0] + " " + second.strip()], hang)  # two lines of one speech: one paragraph
        if len(fit) > PAGE:
            return None
        if not last:
            fit += [""] * (PAGE - len(fit))  # keep the next page's start where the Japanese has it
        out += fit
        hang = h
    return out


def from_ps1(en, snk_codes, jp, snk):
    """Our PS1 English -> arcade English: capitals, SNK's header codes, laid out in the Japanese's pages.
    Returns (text, fits): fits is False when it needs more pages than page_budget allows."""
    t = en
    for a, b in SUBST.items():
        t = t.replace(a, b)
    t = HEAD.sub("", t.upper())  # the PS1 header: SNK's English header is used instead
    hdr = "".join(f"[{x:04X}]" for x in head(snk_codes)[:2])
    # a colour code (FF06-FF08) right after the Japanese's box and page-time codes opens its first words
    hdr += "".join(f"[{c}]" for c in re.findall(r"\[(FF0[678])\]", (HEAD.match(jp).group(0) if HEAD.match(jp) else "")))
    win_quote = jp.startswith("[FF04]")
    width = box_width(hdr)
    src = t.split("\n")
    jp_lines = body(jp).split("\n")
    lines = None
    if not win_quote and len(src) == len(jp_lines):
        # line for line: each line starts with the arcade Japanese's codes (its page times; the PS1's may differ)
        src = [(HEAD.match(j).group(0) if HEAD.match(j) else "") + HEAD.sub("", s) for s, j in zip(src, jp_lines)]
        lines = by_pages(src, width)
        jh = HEAD.match(jp)
        if lines is not None and jh and jh.group(0)[:6] == hdr[:6]:
            hdr = jh.group(0)  # the Japanese's pages, so its page times too
    if lines is None:
        if win_quote:  # PS1 broke these for its narrow box: one paragraph again
            src = re.sub(r"(?<![\n\]])\n(?![\n\[])", " ", t).split("\n")
        lines, hang = [], 0
        for ln in src:
            ls, hang = set_line(ln, hang, width)
            lines += ls
    text = hdr + "\n".join(lines)
    return text, pages(text) <= page_budget(jp, snk)


# --- extract / check / build -------------------------------------------------------------------------------------

COLS = ["id", "ps1", "jp", "snk", "en", "status", "notes"]


def read_script():
    with open(SCRIPT, encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    for r in rows:
        for k in ("jp", "snk", "en", "notes"):
            r[k] = tsv_unesc(r[k])
    return rows


def write_script(rows):
    with open(SCRIPT, "w", encoding="utf8", newline="") as f:
        f.write("\t".join(COLS) + "\n")
        for r in rows:
            f.write("\t".join(tsv_esc(r[c]) if c in ("jp", "snk", "en", "notes") else r[c] for c in COLS) + "\n")


def cmd_extract():
    s, _ = load()
    msgs = messages(s)
    gl = glyphs()
    ps = ps1_strings()
    match = {}
    with open(MATCH, encoding="utf8") as f:
        for row in list(csv.reader(f, delimiter="\t"))[1:]:
            match[int(row[0])] = (row[1], float(row[2]))
    old = {r["id"]: r for r in read_script()} if os.path.exists(SCRIPT) else {}
    rows = []
    for i, m in enumerate(msgs):
        mid = f"{i:03d}"
        k, r = match.get(i, ("", 0))
        snk = en_text(m[1])
        jp = jp_text(m[0], gl)
        if mid in old and old[mid]["status"] not in ("auto", "fit", "todo", "empty"):  # written by hand: kept
            row = {c: old[mid][c] for c in ("en", "status", "notes")}
        elif not snk.strip("[]0123456789ABCDEF\n"):
            row = {"en": snk, "status": "empty", "notes": "no text"}
        elif k and r >= 0.8:
            text, fits = from_ps1(ps[k]["en"], m[1], jp, snk)
            row = {"en": text, "status": "auto" if fits else "fit",
                   "notes": f"PS1 {k} ({r:.2f})" + ("" if fits else
                                                    f"; {pages(text)} pages, budget {page_budget(jp, snk)}")}
        else:
            row = {"en": "", "status": "todo", "notes": f"no PS1 string (closest {k} {r:.2f})"}
        rows.append({"id": mid, "ps1": k if r >= 0.8 else "", "jp": jp, "snk": snk, **row})
    write_script(rows)
    c = collections.Counter(r["status"] for r in rows)
    print(f"extract: {len(rows)} messages -> {os.path.relpath(SCRIPT, ROOT)}; {dict(c)}")


def line_widths(t):
    return [len(re.sub(r"\[[0-9A-F]{4}\]", "", ln)) for ln in t.split("\n")]


def cmd_check():
    bad = 0
    for r in read_script():
        if r["status"] in ("todo",):
            continue
        try:
            encode_en(r["en"])
        except ValueError as e:
            print(f"{r['id']}: {e}")
            bad += 1
        w = max(line_widths(r["en"]))
        if w > box_width(r["en"]):
            print(f"{r['id']}: line of {w} > {box_width(r['en'])}: {r['en']!r}")
            bad += 1
        if r["status"] not in ("fit", "empty"):
            for p in fit_problems(r, body(r["en"])):  # pages, widths, mid-string codes
                print(f"{r['id']}: {p}")
                bad += 1
    c = collections.Counter(r["status"] for r in read_script())
    print(f"check: {bad} problems, {c['todo']} todo, {c['fit']} to fit by hand")
    return 1 if bad else 0


# --- fitting by hand: batch files for a translator ----------------------------------------------------------------

FIT_DIR = os.path.join(ROOT, "work", "neogeo")
FIT_COLS = ["id", "box", "jp", "snk", "en"]


def fit_rule(r):
    return f"{box_width(r['en'])}x{PAGE}x{page_budget(r['jp'], r['snk'])}"


def cmd_fitprep(n_batches="2"):
    """work/neogeo/fit_<k>.tsv: the `fit` rows, headers cut (the build keeps them)."""
    rows = [r for r in read_script() if r["status"] == "fit"]
    k = int(n_batches)
    for b in range(k):
        part = rows[b::k]
        with open(os.path.join(FIT_DIR, f"fit_{b + 1}.tsv"), "w", encoding="utf8", newline="") as f:
            f.write("\t".join(FIT_COLS) + "\n")
            for r in part:
                f.write("\t".join([r["id"], fit_rule(r), tsv_esc(r["jp"]), tsv_esc(body(r["snk"])),
                                   tsv_esc(body(r["en"]))]) + "\n")
        print(f"fitprep: {len(part)} rows -> work/neogeo/fit_{b + 1}.tsv")


def mid_codes(t):
    return re.findall(r"\[FF[0-9A-F]{2}\]", body(t))


def fit_problems(r, en_body):
    """What is wrong with en_body (no header) for row r: [] when it fits."""
    t = HEAD.match(r["en"]).group(0) + en_body
    out = []
    try:
        encode_en(t)
    except ValueError as e:
        out.append(str(e))
    w = box_width(t)
    for ln in body(t).split("\n"):
        if visible(ln) > w:
            out.append(f"line over {w}: {ln!r}")
    if pages(t) > page_budget(r["jp"], r["snk"]):
        out.append(f"{len(body(t).split(chr(10)))} lines = {pages(t)} pages, budget {page_budget(r['jp'], r['snk'])}")
    want = [c for c in mid_codes(r["jp"]) if c not in ("[FF04]",)]
    if not r["jp"].startswith("[FF04]") and mid_codes(t) != want:
        out.append(f"mid-string codes {mid_codes(t)}, the Japanese has {want}")
    return out


def read_fit_out(path):
    with open(path, encoding="utf8", newline="") as f:
        lines = f.read().splitlines()
    out = {}
    for ln in lines[1:] if lines and lines[0].startswith("id\t") else lines:
        if ln.strip():
            i, _, en = ln.partition("\t")
            out[i] = tsv_unesc(en)
    return out


def cmd_fitcheck(path):
    rows = {r["id"]: r for r in read_script()}
    bad = 0
    for i, en in read_fit_out(path).items():
        for p in fit_problems(rows[i], en):
            print(f"{i}: {p}")
            bad += 1
    print(f"fitcheck: {bad} problems")
    return 1 if bad else 0


def cmd_fitapply(path):
    rows = read_script()
    by_id = {r["id"]: r for r in rows}
    got = read_fit_out(path)
    for i, en in got.items():
        if fit_problems(by_id[i], en):
            raise SystemExit(f"fitapply: {i} does not fit; run fitcheck")
        r = by_id[i]
        r["en"] = HEAD.match(r["en"]).group(0) + en
        r["status"] = "done"
        r["notes"] += "; fitted by hand"
    write_script(rows)
    print(f"fitapply: {len(got)} rows")


# --- patch ----------------------------------------------------------------------------------------------------------

PATCH_DIR = os.path.join(ROOT, "release", "neogeo")


def ips(old, new):
    """IPS patch old -> new (same size, < 16 MB; records of at most 0xFFFF bytes)."""
    out, i = bytearray(b"PATCH"), 0
    while i < len(new):
        if old[i] == new[i]:
            i += 1
            continue
        if i == 0x454F46:  # "EOF" as an offset would end the patch early
            i -= 1
        j = i  # extend over differing bytes, bridging equal runs under 6 bytes (cheaper than a new record)
        while j < len(new) and j - i < 0xFFFF:
            if old[j] != new[j]:
                j += 1
                continue
            k = j
            while k < len(new) and k - j < 6 and old[k] == new[k]:
                k += 1
            if k - j < 6 and k < len(new) and k - i < 0xFFFF:
                j = k
            else:
                break
        out += struct.pack(">I", i)[1:] + struct.pack(">H", j - i) + new[i:j]
        i = j
    return bytes(out + b"EOF")


def apply_ips(data, patch):
    d, p = bytearray(data), 5
    assert patch[:5] == b"PATCH"
    while patch[p:p + 3] != b"EOF":
        o = int.from_bytes(patch[p:p + 3], "big")
        n = int.from_bytes(patch[p + 3:p + 5], "big")
        p += 5
        if n == 0:  # RLE
            n, v = int.from_bytes(patch[p:p + 2], "big"), patch[p + 2]
            d[o:o + n] = bytes([v]) * n
            p += 3
        else:
            d[o:o + n] = patch[p:p + n]
            p += n
    return bytes(d)


def cmd_patch():
    """release/neogeo/lastblad_en_p2.ips (against MAME's 234-p2.sp2), checked by applying it."""
    cmd_build()
    old = zipfile.ZipFile(ZIP).read(P2)
    new = open(os.path.join(OUT, P2), "rb").read()
    patch = ips(old, new)
    if apply_ips(old, patch) != new:
        raise SystemExit("patch: the IPS does not reproduce the build")
    os.makedirs(PATCH_DIR, exist_ok=True)
    path = os.path.join(PATCH_DIR, "lastblad_en_p2.ips")
    with open(path, "wb") as f:
        f.write(patch)
    print(f"patch: {os.path.relpath(path, ROOT)} ({len(patch)} bytes); applied to {P2} (sha1 {P2_SHA1}) it gives "
          f"sha1 {hashlib.sha1(new).hexdigest()}")


PREVIEW_SLOTS = range(652, 657)  # the How to Play screen after Start shows these five, every run


def cmd_build(preview=None):
    """preview: up to 5 message ids or "TEXT:..." strings; their English goes into the How to Play slots of a QA
    build at build/neogeo/preview/ (MAME shows them a few seconds after Start)."""
    s, sha = load()
    msgs = messages(s)
    rows = read_script()
    if preview:
        rows = [dict(r) for r in rows]
        for slot, p in zip(PREVIEW_SLOTS, preview):
            if p.startswith("TEXT:"):
                t = p[5:].replace("/", "\n")
                rows[slot].update(en=t if t.startswith("[") else "[FF03][FF13]" + t, status="done")
            else:
                rows[slot].update(en=rows[int(p)]["en"], status=rows[int(p)]["status"])
                if rows[slot]["status"] == "empty":
                    rows[slot]["en"], rows[slot]["status"] = "[FF03][FF13]EMPTY", "done"
    if len(rows) != N:
        raise SystemExit(f"build: {len(rows)} rows in script.tsv, expected {N}")
    out = bytearray(s)
    for a, b in SPILL:
        if set(s[a - SPILL_MARGIN:b]) != {0xFF}:
            raise SystemExit(f"build: spill region {a:#x}..{b:#x} is not padding")
    regions = [[TABLE + 4 * 4 * N, BLOCK_END]] + [[a, b] for a, b in SPILL]
    out[regions[0][0]:BLOCK_END] = b"\xff" * (BLOCK_END - regions[0][0])
    ptrs, placed, spilled = [], {}, 0
    for i, (m, r) in enumerate(zip(msgs, rows)):
        en = m[1] if r["status"] in ("todo", "empty") else encode_en(r["en"])
        for k, cs in enumerate((m[0], en, m[2], m[3])):
            data = b"".join(struct.pack(">H", x) for x in cs) + struct.pack(">H", END)
            if data not in placed:  # identical strings are stored once
                reg = next((g for g in regions if g[1] - g[0] >= len(data)), None)
                if reg is None:
                    need = sum(len(d) for d in placed) + len(data)
                    raise SystemExit(f"build: out of room at message {i} (strings so far {need} bytes)")
                placed[data] = reg[0]
                out[reg[0]:reg[0] + len(data)] = data
                spilled += len(data) if reg is not regions[0] else 0
                reg[0] += len(data)
            ptrs.append(placed[data])
    for i, v in enumerate(ptrs):
        struct.pack_into(">I", out, TABLE + 4 * i, v)
    out_dir = os.path.join(OUT, "preview") if preview else OUT
    os.makedirs(out_dir, exist_ok=True)
    p2 = swap(bytes(out))
    if not preview:
        with open(os.path.join(out_dir, P2), "wb") as f:
            f.write(p2)
    src = zipfile.ZipFile(ZIP)
    with zipfile.ZipFile(os.path.join(out_dir, "lastblad.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for info in src.infolist():
            z.writestr(info.filename, p2 if info.filename == P2 else src.read(info.filename))
    free = sum(b - a for a, b in regions)
    print(f"build: {os.path.relpath(out_dir, ROOT)}/lastblad.zip ({P2} sha1 {hashlib.sha1(p2).hexdigest()}); "
          f"{spilled} bytes spilled past the string block, {free} bytes left")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "preview":  # preview ID|TEXT:... (up to 5; "/" = new line in TEXT)
        return cmd_build(sys.argv[2:7]) or 0
    if cmd == "patch":
        return cmd_patch() or 0
    if cmd in ("fitprep", "fitcheck", "fitapply"):
        return {"fitprep": cmd_fitprep, "fitcheck": cmd_fitcheck, "fitapply": cmd_fitapply}[cmd](*sys.argv[2:3]) or 0
    f = {"align": cmd_align, "extract": cmd_extract, "check": cmd_check, "build": cmd_build}.get(cmd)
    if not f:
        raise SystemExit(__doc__)
    return f() or 0


if __name__ == "__main__":
    sys.exit(main())
