"""Makes pkg/collate/tables.blood and languages.blood from Unicode's own files, which it fetches and checks.

python scripts/collation_tables.py FOLDER          FOLDER keeps the downloads
python scripts/collation_tables.py FOLDER --tests  unpacks Unicode's conformance tests there too, for scripts/collate-diff.sh conformance

To move to another version: change the numbers and sums of OURS, run it, and give VERSION in pkg/collate/collation.blood a new
number. Files keep that number, because an index made with other tables is in another order.
"""
import argparse
import hashlib
import json
import pathlib
import re
import struct
import urllib.request
import zipfile

from collation_root import COMMON, LINEAR_THIRD, Characters, Root
from collation_rules import Rules, Tailoring

UNICODE_SITE = "https://www.unicode.org/Public/"


class Version:
    def __init__(self, cldr, archive, unicode, sums):
        self.cldr, self.unicode = cldr, unicode
        self.files = [(f"cldr-{cldr}.zip", f"cldr/{cldr}/{archive}", sums[0])]
        for name, digest in zip(("UnicodeData.txt", "Scripts.txt", "PropertyValueAliases.txt"), sums[1:]):
            self.files.append((f"{unicode}-{name}", f"{unicode}/ucd/{name}", digest))


OURS = Version("49.1", "cldr-common-49.1.zip", "18.0.0", [
    "948c19a20b6d5c2856b6f4ee9bed2754503f7d0e49af3293873f451aee17a90a",
    "0736451de439ae7baf1425136617da495e09ee5afbe6e394374db7009ea08950",
    "0071fd81b6aeae25f6e8bce8efec3066a6476a91b49bdb2f52dc76e817862a6a",
    "06c4c8eaf7b0bf34abe73b113da1215bd784ac254d4c223600b90267caa4bbbd",
])
# What the ICU 76 of stock Postgres in docker/Dockerfile has.
STOCK = Version("46", "core.zip", "16.0.0", [
    "fbce9c2275862ad26668fb34783fe6c339f3d92ddfeb5a10a1775fb58181a15d",
    "ff58e5823bd095166564a006e47d111130813dcf8bf234ef79fa51a870edb48f",
    "9e88f0a677df47311106340be8ede2ecdacd9c1c931831218d2be6d5508e0039",
    "440fd3e5460b9bfe31da67b6f923992e1989d31fe2ed91e091c4b8f8e2620bf9",
])
TESTS = ["CollationTest_CLDR_NON_IGNORABLE_SHORT.txt", "CollationTest_CLDR_SHIFTED_SHORT.txt"]
PACKAGE = pathlib.Path(__file__).parent.parent / "pkg" / "collate"

# What a character's entry of 32 bits means, by its low byte. Under 0xC0 it's an element: primary 16 bits, secondary 8, tertiary 8.
NOTHING, LONG_PRIMARY, FEW, FULL, RUNS, LINEAR = 0xC0, 0xC1, 0xC4, 0xC5, 0xC6, 0xC7
TAIL = 0x8000
LAST = 1 << 31
HANGUL, BACKWARDS, SHIFTED, CASE_LEVEL, CASE_LOWER, CASE_UPPER = 1, 2, 4, 8, 16, 32
SPECIAL_GROUPS = {0xA0: "spac", 0x201C: "punc", 0x263A: "symb", 0x20AC: "curr", 0x34: "digi"}
SAME_GROUP = {"hrkt": "kana", "hans": "hani", "hant": "hani", "hira": "kana"}
TYPES = {"phonebook": "phonebk", "traditional": "trad", "dictionary": "dict", "gb2312han": "gb2312"}


def fetch(folder, version):
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, place, digest in version.files:
        path = folder / name
        if not path.exists():
            asked = urllib.request.Request(UNICODE_SITE + place, headers={"User-Agent": "collation-tables"})
            path.write_bytes(urllib.request.urlopen(asked).read())
        got = hashlib.sha256(path.read_bytes()).hexdigest()
        if got != digest:
            raise SystemExit(f"{name} isn't the file this was made for: {got}")
        paths.append(path)
    return zipfile.ZipFile(paths[0]), paths[1:]


class Blob:
    """Arrays one after the other, with a name for where each starts."""

    def __init__(self):
        self.data, self.at = bytearray(), {}

    def put(self, name, form, values):
        self.data += b"\0" * (-len(self.data) % 4)
        self.at[name] = len(self.data)
        self.data += struct.pack(f"<{len(values)}{form}", *values)


class Pools:
    """The entries that need more than 32 bits. Equal ones are kept once."""

    def __init__(self):
        self.few, self.full, self.nodes, self.known = [], [], [], {}

    def simple(self, ce):
        p, s, t = ce
        # What pkg/collate/key.blood counts on.
        assert not 0x61 <= p >> 24 < 0xE0 or 4 <= p >> 16 & 255 < 255, hex(p)
        assert s == COMMON or not 5 <= s >> 8 <= 0x45 and (p == 0 or s < 0x8000) and (p or not s or s >= 0x8000), hex(s)
        assert t & 0x3F3F == COMMON or t >> 8 & 63 != 5 and (p or s or not t or t >> 8 & 63 >= 0x3C), hex(t)
        if not p & 0xFFFF and not s & 0xFF and not t & 0xFF:
            return p | s >> 8 << 8 | t >> 8
        if not p & 0xFF and s == t == COMMON:
            return p | LONG_PRIMARY
        return None

    def keep(self, pool, values):
        key = (id(pool), tuple(values))
        if key not in self.known:
            self.known[key] = len(pool)
            pool += values
        return self.known[key]

    def entry(self, ces):
        ces = [ce for ce in ces if any(ce)]
        if not ces:
            return 0
        few = [self.simple(ce) or self.keep(self.full, [ce[0] << 32 | ce[1] << 16 | ce[2]]) << 8 | FULL for ce in ces]
        return few[0] if len(few) == 1 else self.keep(self.few, few) << 13 | len(few) << 8 | FEW

    def runs(self, default, runs):
        """A tree: a node has its entry, the number of children, and for each its character and node, or its entry if it ends there."""

        def node(entry, runs):
            children = sorted({r[0] for r in runs if r})
            links = []
            for c in children:
                below = {r[1:]: v for r, v in runs.items() if r and r[0] == c}
                entry_there = self.entry(below[()]) if () in below else NOTHING
                links += [c | LAST, entry_there] if len(below) == 1 and () in below else [c, node(entry_there, below)]
            return self.keep(self.nodes, [entry, len(children)] + links)

        assert max(map(len, runs)) < 32
        return node(self.entry(default), {r[1:]: v for r, v in runs.items()}) << 8 | RUNS


def trie(values, default, size):
    """Three steps: 2048 characters, 64 characters, one."""
    blocks, middles, top = {}, {}, []
    for a in range(0, 0x110000, 2048):
        middle = []
        for b in range(a, a + 2048, 64):
            block = tuple(values.get(c, default) for c in range(b, b + 64))
            middle.append(blocks.setdefault(block, len(blocks)))
        top.append(middles.setdefault(tuple(middle), len(middles)))
    assert len(blocks) < 65536
    return top, [x for m in middles for x in m], [x for b in blocks for x in b]


def runs_of(table, c):
    """Every run from c, with what follows another character turned into a run with it."""
    out = dict(table.runs(c))
    for layer_key in {k for layer in table.layers() for text in layer.after_starts.values() for k in text}:
        before, text = layer_key
        if before[0] == c and layer_key in table.after_runs(text[0]):
            # A run of the language's own begins sooner, so it counts first.
            out.setdefault(before + text, table.elements(before) + table.after_runs(text[0])[layer_key])
    return {r: v for r, v in out.items() if not any(x in (0xFDD0, 0xFDD1) for x in r)}


def tails_of(chars, runs, singles):
    """Characters that may belong to what's before them."""
    tails = {x for run in runs for x in run[1:]}
    tails |= {c for c, ces in singles.items() if not any(ces[:1] and ces[0][:1] or (0,))}
    return tails | {c for c, full in chars.full.items() if full[0] in tails}


def make_root(root, chars):
    pools, blob, values = Pools(), Blob(), {}
    starts = set(root.starts) | {k[0][0] for k in root.after}
    all_runs = {}
    singles = {c: root.singles[c] for c in root.singles if c < 0xFDD0 or c > 0xFDD1}
    for c in sorted(singles):
        runs = runs_of(root, c) if c in starts else {}
        all_runs.update(runs)
        values[c] = pools.runs(singles[c], runs) if runs else pools.entry(singles[c])
    assert all((c,) in root.maps for c in {r[0] for r in all_runs})
    # Long rows of characters whose weights go up by the same step need one entry together.
    linear = []
    for block in range(0, 0x110000, 64):
        cells = [values.get(c, NOTHING) for c in range(block, block + 64)]
        if any(v & 0xFF != LONG_PRIMARY for v in cells) or len({v >> 24 for v in cells}) > 1:
            continue
        ns = [(v >> 16 & 255) * LINEAR_THIRD + (v >> 8 & 255) - 2 for v in cells]
        step = ns[1] - ns[0]
        if any(b - a != step for a, b in zip(ns, ns[1:])):
            continue
        start, first = block, (cells[0] >> 24) << 24 | ns[0]
        last = linear[-3:]
        if not (last and last[2] == step and last[1] + (block - last[0]) * step == first):
            linear += [start, first, step]
        for c in range(block, block + 64):
            values[c] = (len(linear) // 3 - 1) << 8 | LINEAR
    top, middle, blocks = trie(values, NOTHING, 4)
    blob.put("TOP", "H", top)
    blob.put("MIDDLE", "H", middle)
    blob.put("BLOCKS", "I", blocks)
    blob.put("LINEARS", "I", linear)
    blob.put("FEW", "I", pools.few)
    blob.put("NODES", "I", pools.nodes)
    blob.put("FULL", "Q", pools.full)
    # Taking characters apart, their class, and whether they may belong to what's before them.
    tails = tails_of(chars, all_runs, singles) | set(chars.ccc)
    tails |= {c for c, full in chars.full.items() if full[0] in tails}
    parts, forms = [], {}
    for c, full in chars.full.items():
        forms[c] = 256 + len(parts)
        parts += list(full[:-1]) + [full[-1] | LAST]
    for c, k in chars.ccc.items():
        assert c not in forms or forms[c] >= 256
        forms.setdefault(c, k)
    assert 256 + len(parts) < TAIL
    for c in tails:
        forms[c] = forms.get(c, 0) | TAIL
    top, middle, blocks = trie(forms, 0, 2)
    blob.put("FORM_TOP", "H", top)
    blob.put("FORM_MIDDLE", "H", middle)
    blob.put("FORM_BLOCKS", "H", blocks)
    blob.put("PARTS", "I", parts)
    blob.put("DIGITS", "I", sorted(chars.digit_starts))
    han, first = [], 0
    ranks = []
    for a, b in sorted(root.han_ranges):
        han += [a, b, len(ranks)]
        ranks += [root.han_rank[c] for c in range(a, b + 1)]
    blob.put("HAN", "I", han)
    blob.put("RANKS", "H", [r & 0xFFFF for r in ranks])
    high = bytearray(len(ranks) // 8 + 1)
    for i, r in enumerate(ranks):
        high[i >> 3] |= (r >> 16) << (i & 7)
    blob.put("RANKS_HIGH", "B", list(high))
    groups = []
    for p, c, line in root.group_starts:
        if p >= 0xE0000000:
            continue
        name = SPECIAL_GROUPS.get(c) or chars.script_of(c).lower()
        groups.append((p >> 16, SAME_GROUP.get(name, name)))
    groups = sorted(set(groups))
    groups.append((0xE000, "    "))
    blob.put("GROUPS", "I", [x for p, name in groups for x in (int.from_bytes(name.encode(), "little"), p)])
    counts = {"LINEARS": len(linear) // 3, "DIGITS": len(chars.digit_starts), "HAN": len(han) // 3, "GROUPS": len(groups)}
    assert "NONE" not in groups
    return blob, counts, tails, {name for _, name in groups}


def filter_of(chars):
    mask = 0
    for c in chars:
        mask |= 1 << (c >> 6 & 63)
    return [mask & 0xFFFFFFFF, mask >> 32]


def add_language(tailoring, chars, root_tails, group_names, pools, blob, number):
    t = tailoring
    changed = {x[0] for x in t.maps} | {k[0][0] for k in t.after} | {k[1][0] for k in t.after}
    for c in t.dropped:
        if t.root.runs(c):
            changed.add(c)
        changed |= {k[0][0] for k in t.root.after_runs(c)}
    changed |= {k[0][0] for k in t.root.after if set(k[0] + k[1]) & changed}
    changed -= {0xFDD0, 0xFDD1}
    entries, all_runs, singles = {}, {}, {}
    for c in changed:
        assert c not in chars.simple, hex(c)
        runs = runs_of(t, c)
        all_runs.update(runs)
        singles[c] = t.one(c)
        entries[c] = pools.runs(singles[c], runs) if runs else pools.entry(singles[c])
    for c, full in chars.full.items():
        if set(full) & changed and (ces := t.elements(full)) != t.root.elements(full):
            entries[c] = pools.entry(ces)
            singles[c] = ces
    jamo = range(0x1100, 0x1200)
    flags = HANGUL if any(x in jamo for r in all_runs for x in r) else 0
    s = t.rules.settings
    assert s.get("strength", "3") == "3"
    flags |= BACKWARDS if s.get("backwards") == "2" else 0
    flags |= SHIFTED if s.get("alternate") == "shifted" else 0
    flags |= CASE_LEVEL if s.get("caseLevel") == "on" else 0
    flags |= {"upper": CASE_UPPER, "lower": CASE_LOWER}.get(s.get("caseFirst"), 0)
    # Thousands of Han characters in a row are quicker and smaller as a table of places.
    dense, base = 0, 0
    block = [c for c in range(0x4E00, 0xA000) if entries.get(c, 0) & 0xFF == LONG_PRIMARY]
    if len(block) > 3000:
        base = min(entries[c] for c in block)
        base = (base >> 24) << 24 | (base >> 16 & 255) * LINEAR_THIRD + (base >> 8 & 255) - 2
        places = [0xFFFF] * (0xA000 - 0x4E00)
        for c in block:
            e = entries[c]
            n = ((e >> 24) - (base >> 24)) * LINEAR_THIRD * 251 + (e >> 16 & 255) * LINEAR_THIRD + (e >> 8 & 255) - 2 - (base & 0xFFFFFF)
            assert 0 <= n < 0xFFFF
            places[c - 0x4E00] = n
            del entries[c]
        blob.put(f"dense{number}", "H", places)
        dense = blob.at[f"dense{number}"]
    listed = sorted(entries.items())
    blob.put(f"list{number}", "I", [x for pair in listed for x in pair])
    tails = tails_of(chars, all_runs, singles)
    tails = sorted(tails - root_tails - {0xFDD0, 0xFDD1})
    blob.put(f"tails{number}", "I", tails)
    reorder = [SAME_GROUP.get(x.lower(), x.lower()) for x in s.get("reorder", [])]
    reorder = [{"others": "zzzz", "digit": "digi"}.get(x, x) for x in reorder]
    assert all(x in group_names or x == "zzzz" for x in reorder), reorder
    blob.put(f"order{number}", "I", [int.from_bytes(x.encode(), "little") for x in reorder])
    return [flags, len(listed), blob.at[f"list{number}"], dense, base, len(tails), blob.at[f"tails{number}"],
            *filter_of(entries), *filter_of(tails), len(reorder), blob.at[f"order{number}"]]


def read_rules(cldr):
    rules, defaults = {}, {}
    for name in sorted(cldr.namelist()):
        if not re.match(r"common/collation/\w+\.xml$", name):
            continue
        text = re.sub(r"<!--.*?-->", "", cldr.read(name).decode(), flags=re.S)
        place = name.split("/")[-1][:-4]
        rules[(place, "")] = ""
        if m := re.search(r"<defaultCollation>(\w+)<", text):
            defaults[place] = m[1]
        for m in re.finditer(r"<collation\s+([^>]*)>\s*<cr><!\[CDATA\[(.*?)\]\]>", text, re.S):
            said = dict(re.findall(r"""(\w+)=["']([^"']*)["']""", m[1]))
            # The long forms for Chinese add characters outside the first plane. ICU, and so Postgres, takes the short ones.
            if said.get("alt") != "proposed" and ((place, said["type"]) not in rules or said.get("alt") == "short"):
                rules[(place, said["type"])] = m[2]
    return rules, defaults


def names_of(cldr, rules, defaults, numbers):
    """Which tailoring each language and place has, and the other orders there are by name."""
    data = cldr.read("common/supplemental/supplementalData.xml").decode()
    likely = cldr.read("common/supplemental/likelySubtags.xml").decode()
    other_script = re.search(r'localeRules="nonlikelyScript" locales="([^"]*)"', data)[1].split()
    other_script += re.findall(r"\bparent=\"root\"[^>]*locales=\"([^\"]*)\"", data)[0].split()
    places = {n.split("/")[-1][:-4] for n in cldr.namelist() if re.fullmatch(r"common/main/\w+\.xml", n)} | {p for p, _ in rules}
    likely = dict(re.findall(r'from="(\w+)" to="(\w+)"', likely))
    for a, b in likely.items():
        parts = b.split("_")
        if re.fullmatch(r"[a-z]+_[A-Z0-9]+", a) and len(parts) == 3 and "_".join(parts[:2]) in places | set(other_script):
            own = likely.get(parts[0], "").split("_")
            if len(own) > 1 and own[1] != parts[1]:
                places.add(a)

    def usual(place):
        at = place
        while at != "root":
            for kind in (defaults.get(at), "standard"):
                if (at, kind) in numbers:
                    return numbers[(at, kind)]
            if at in defaults:
                return numbers.get((at.split("_")[0], defaults[at]), 0)
            if re.fullmatch(r"[a-z]+_[A-Z0-9]+", at) and at in likely and "_".join(likely[at].split("_")[:2]) in {p for p in other_script}:
                at = "_".join(likely[at].split("_")[:2])
            elif at in other_script:
                return 0
            elif at in ("nb", "nn"):
                at = "no"
            elif at.startswith("yue"):
                at = "zh" if "Hans" in at or at == "yue_CN" else "zh_Hant"
            else:
                at = at.rpartition("_")[0] or "root"
        return 0

    lines = ["und 0"] + [f"{p.replace('_', '-').lower()} {usual(p)}" for p in sorted(places - {"root"}) if "POSIX" not in p]
    kinds = []
    for (place, kind), number in sorted(numbers.items()):
        if kind and kind != "standard" and kind != "digits-after":
            kinds.append(f"{ {'root': 'und'}.get(place, place.replace('_', '-').lower())}-{TYPES.get(kind, kind)} {number}")
    return lines, kinds


def literal(data):
    out = []
    for b in data:
        out.append("\\0" if b == 0 else "\\" + chr(b) if b in b'"\\' else chr(b) if 32 <= b < 127 and b != ord("$") else f"\\x{b:02x}")
    return "".join(out)


NOTICE = """// Made by scripts/collation_tables.py from CLDR {} and Unicode {}. Don't change it by hand.
// Data: Copyright (c) 2001-2026 Unicode, Inc., under the Unicode License V3, which is in licenses/unicode.txt.
namespace collate

"""


def spelled(text, find):
    """The rules with those they import."""
    text = re.sub(r"(?m)#.*$", "", text)
    return re.sub(r"\[import ([^\]]*)\]", lambda m: spelled(find(m[1].strip()), find), re.sub(r"\\u([0-9A-Fa-f]{4})|\\U([0-9A-Fa-f]{8})", lambda m: chr(int(m[1] or m[2], 16)), text))


def pick(tailoring):
    """Some of the texts that the language puts elsewhere, for scripts/collate_diff.py."""
    texts = [k for k in tailoring.maps] + [a + b for a, b in tailoring.after]
    texts = [t for t in texts if not {0xFDD0, 0xFDD1} & set(t)]
    step = max(len(texts) // 80, 1)
    return " ".join("+".join(f"{c:X}" for c in t) for t in texts[::step])


def main():
    options = argparse.ArgumentParser()
    options.add_argument("folder", type=pathlib.Path)
    options.add_argument("--tests", action="store_true")
    options.add_argument("--like-stock", action="store_true", help="the version that stock's ICU has, to compare with it")
    options.add_argument("--rules", type=pathlib.Path, help="write what each language's rules are, with no imports left")
    options = options.parse_args()
    version = STOCK if options.like_stock else OURS
    cldr, files = fetch(options.folder, version)
    if options.tests:
        for name in TESTS:
            (options.folder / name).write_bytes(cldr.read("common/uca/" + name))
        return
    chars = Characters(*files)
    root = Root(chars, cldr.read("common/uca/FractionalUCA.txt").decode())
    blob, counts, tails, group_names = make_root(root, chars)
    rules, defaults = read_rules(cldr)

    def find(name):
        place, _, kind = name.partition("-u-co-")
        place = {"und": "root"}.get(place, place.replace("-", "_"))
        kind = {v: k for k, v in TYPES.items()}.get(kind, kind) or "standard"
        return rules[(place, kind)]

    numbers, languages, records, pools = {}, Blob(), [[0] * 13], Pools()
    done, samples, plain = {}, [], {}
    for key, text in rules.items():
        place, kind = key
        if not kind or kind.startswith("private") or kind == "digits-after" or "POSIX" in place:
            continue
        read = Rules(find)
        read.read(text)
        plain[f"{place} {TYPES.get(kind, kind)}"] = spelled(text, find)
        same = repr((read.steps, sorted(read.settings.items())))
        if same not in done:
            done[same] = len(records)
            made = Tailoring(root, read)
            records.append(add_language(made, chars, tails, group_names, pools, languages, len(records)))
            samples.append(f"{ {'root': 'und'}.get(place, place.replace('_', '-').lower())} {TYPES.get(kind, kind)} {pick(made)}")
        numbers[key] = done[same]
    languages.put("FEW", "I", pools.few)
    languages.put("NODES", "I", pools.nodes)
    languages.put("FULL", "Q", pools.full)
    languages.put("RECORDS", "I", [x for r in records for x in r])
    places, kinds = names_of(cldr, rules, defaults, numbers)
    if options.rules:
        options.rules.write_text(json.dumps(plain), encoding="utf-8")
    out = NOTICE.format(version.cldr, version.unicode)
    out += "".join(f"const ROOT_{k}: u64 = {v}\n" for k, v in blob.at.items())
    out += "".join(f"const COUNT_{k}: u64 = {v}\n" for k, v in counts.items())
    out += f'const ROOT: [u8; {len(blob.data)}] = b"{literal(blob.data)}"\n'
    (PACKAGE / "tables.blood").write_text(out, encoding="utf-8", newline="\n")
    out = NOTICE.format(version.cldr, version.unicode)
    out += "".join(f"const LANGUAGE_{k}: u64 = {languages.at[k]}\n" for k in ("FEW", "NODES", "FULL", "RECORDS"))
    out += f"const LANGUAGE_COUNT: u64 = {len(records)}\n"
    out += f'const PLACES: str = "{";".join(places)};"\n'
    out += f'const KINDS: str = "{";".join(kinds)};"\n'
    out += f'const LANGUAGES: [u8; {len(languages.data)}] = b"{literal(languages.data)}"\n'
    (PACKAGE / "languages.blood").write_text(out, encoding="utf-8", newline="\n")
    (pathlib.Path(__file__).parent / "collate_samples.txt").write_text("\n".join(samples) + "\n", encoding="utf-8", newline="\n")
    print(f"root {len(blob.data)} bytes, {len(records) - 1} languages {len(languages.data)} bytes, {len(places)} places")
    for name, b in (("root", blob), ("languages", languages)):
        ends = sorted(b.at.items(), key=lambda x: x[1]) + [("", len(b.data))]
        sizes = sorted(((y - x, n) for (n, x), (_, y) in zip(ends, ends[1:])), reverse=True)
        print(name, sizes[:14])


if __name__ == "__main__":
    main()
