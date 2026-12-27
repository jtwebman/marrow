"""Unicode's root order and what it needs of the character database, read from Unicode's own files.

Text is a tuple of code points here. A collation element is (primary, secondary, tertiary): 32, 16 and 16 bits,
where the two top bits of the tertiary are the case and bits 7 and 6 the quaternary weight.
"""
import bisect
import re

COMMON = 0x0500
HAN_FIRST = 0x84000000  # 82 and 83 are left for the languages that put Han in an order of their own
LINEAR_THIRD = 254


def left(hexes, size):
    raw = bytes.fromhex(hexes)
    return int.from_bytes(raw.ljust(size, b"\0"), "big")


def number_to_primary(lead, n):
    """The nth weight of three bytes under a lead byte."""
    return lead << 24 | (n // LINEAR_THIRD) << 16 | (n % LINEAR_THIRD + 2) << 8


class Characters:
    def __init__(self, data, scripts, aliases):
        self.ccc, self.simple, self.digit_starts = {}, {}, []
        for line in open(data, encoding="utf-8"):
            f = line.split(";")
            c = int(f[0], 16)
            if f[3] != "0":
                self.ccc[c] = int(f[3])
            if f[5] and f[5][0] != "<":
                self.simple[c] = tuple(int(x, 16) for x in f[5].split())
            if f[2] == "Nd" and f[6] == "0":
                self.digit_starts.append(c)
        self.full = {c: self.nfd((c,)) for c in self.simple}
        self.script = {}
        names = {}
        for line in open(aliases, encoding="utf-8"):
            f = [x.strip() for x in line.split("#")[0].split(";")]
            if f[0] == "sc":
                names[f[2]] = f[1]
        for line in open(scripts, encoding="utf-8"):
            m = re.match(r"([0-9A-F]+)(?:\.\.([0-9A-F]+))?\s*;\s*(\w+)", line)
            if m:
                self.script[(int(m[1], 16), int(m[2] or m[1], 16))] = names[m[3]]

    def script_of(self, c):
        return next(s for (a, b), s in self.script.items() if a <= c <= b)

    def nfd(self, text):
        out = []

        def take(c):
            if 0xAC00 <= c < 0xD7A4:
                n = c - 0xAC00
                out.extend([0x1100 + n // 588, 0x1161 + n % 588 // 28] + ([0x11A7 + n % 28] if n % 28 else []))
            elif c in self.simple:
                for x in self.simple[c]:
                    take(x)
            else:
                out.append(c)

        for c in text:
            take(c)
        i = 0
        while i < len(out):
            j = i
            while j < len(out) and self.ccc.get(out[j], 0):
                j += 1
            out[i:j] = sorted(out[i:j], key=lambda c: self.ccc[c])
            i = j + 1
        return tuple(out)


class Table:
    """What a run of characters maps to: `maps` by text, `after` by (text before, text)."""

    def __init__(self, chars, below=None):
        self.chars, self.below = chars, below
        self.maps, self.after = {}, {}
        self.starts, self.after_starts = {}, {}
        self.dropped = set()  # characters whose longer runs in the table below don't count

    def set(self, text, ces, before=()):
        text = self.chars.nfd(text)
        if before:
            self.after[(self.chars.nfd(before), text)] = ces
            self.after_starts.setdefault(text[0], set()).add((self.chars.nfd(before), text))
        else:
            self.maps[text] = ces
            self.starts.setdefault(text[0], set()).add(text)

    def layers(self):
        return [self] + (self.below.layers() if self.below else [])

    def runs(self, c):
        """Every text of two characters or more that starts with c and maps to something of its own."""
        out = {}
        for i, layer in reversed(list(enumerate(self.layers()))):
            if any(c in above.dropped for above in self.layers()[:i]):
                continue
            for text in layer.starts.get(c, ()):
                if len(text) > 1:
                    out[text] = layer.maps[text]
        return out

    def one(self, c):
        for layer in self.layers():
            if (c,) in layer.maps:
                return layer.maps[(c,)]
        return self.layers()[-1].implicit(c)

    def after_runs(self, c):
        out = {}
        for i, layer in reversed(list(enumerate(self.layers()))):
            if any(c in above.dropped for above in self.layers()[:i]):
                continue
            for key in layer.after_starts.get(c, ()):
                out[key] = layer.after[key]
        return out

    def elements(self, text):
        text = list(self.chars.nfd(text))
        ccc = self.chars.ccc
        out, i, done = [], 0, []
        while i < len(text):
            c = text[i]
            hits = [k for k in self.after_runs(c) if tuple(done[-len(k[0]):]) == k[0] and tuple(text[i:i + len(k[1])]) == k[1]]
            if hits:
                best = max(hits, key=lambda k: (len(k[0]), len(k[1])))
                out += self.after_runs(c)[best]
                done += best[1]
                i += len(best[1])
                continue
            runs = self.runs(c)
            size = max((len(r) for r in runs if tuple(text[i:i + len(r)]) == r), default=1)
            found = tuple(text[i:i + size])
            i += size
            j, last = i, 0
            while j < len(text) and ccc.get(text[j], 0):
                k = ccc[text[j]]
                if last < k and found + (text[j],) in runs:
                    found += (text[j],)
                    del text[j]
                    continue
                last = k
                j += 1
            done += found
            out += runs[found] if len(found) > 1 else self.one(c)
        return [ce for ce in out if not isinstance(ce, tuple) or any(ce)]


class Root(Table):
    def __init__(self, chars, fractional):
        super().__init__(chars)
        lines = fractional.split("\n")
        self.han_ranges, self.han_order, self.groups, self.group_starts, self.markers = [], [], {}, [], {}
        for line in lines:
            if line.startswith("[Unified_Ideograph "):
                for part in line[len("[Unified_Ideograph "):-1].split():
                    a, _, b = part.partition("..")
                    self.han_ranges.append((int(a, 16), int(b or a, 16)))
            elif line.startswith("[radical ") and ":" in line:
                self.han_order += expand(line[line.index(":") + 1:line.rindex("]")])
            elif line.startswith("[UCA version"):
                self.version = line.split("=")[1].strip(" ]")
        han = {c for a, b in self.han_ranges for c in range(a, b + 1)}
        assert len(self.han_order) == len(set(self.han_order)) and set(self.han_order) == han
        self.han_rank = {c: i for i, c in enumerate(self.han_order)}
        for line in lines:
            if not line or line[0] in "#[":
                continue
            key, value = line.split("#")[0].split(";", 1)
            before, _, text = key.rpartition("|")
            text = tuple(int(x, 16) for x in text.split())
            before = tuple(int(x, 16) for x in before.split())
            ces = [self.read(x) for x in re.findall(r"\[([^\]]*)\]", value)]
            if text[0] == 0xFDD1:  # where each script starts
                self.group_starts.append((ces[0][0], text[1], line))
                self.markers[text] = ces
            elif text[0] != 0xFDD0:
                known = (self.after.get((before, chars.nfd(text))) if before else self.maps.get(chars.nfd(text)))
                assert known is None or known == ces or len(chars.nfd(text)) == 1 or text in chars.full, line
                if len(text) == 1:
                    self.singles = getattr(self, "singles", {})
                    self.singles[text[0]] = ces
                if text not in chars.full and not (len(text) == 1 and text[0] in chars.simple):
                    self.set(text, ces, before)
        self.primaries = sorted({ce[0] for ces in self.everything() for ce in ces if ce[0]} | {p for p, _, _ in self.group_starts})
        self.weights = {}
        for ces in self.everything():
            for p, s, t in ces:
                self.weights.setdefault(p, set()).add((s, t & 0x3F3F))
        for c, ces in self.singles.items():
            assert self.elements((c,)) == [ce for ce in ces if any(ce)], hex(c)

    def everything(self):
        yield from self.maps.values()
        yield from self.after.values()

    def read(self, text):
        parts = [x.strip() for x in text.split(",")]
        if parts[0].startswith("U+"):
            s = COMMON if len(parts) < 3 else left(parts[1], 2)
            t = COMMON if len(parts) < 2 else left(parts[-1], 2)
            return (self.han_primary(int(parts[0][2:], 16)), s, t)
        return (left(parts[0], 4), left(parts[1], 2), left(parts[2], 2))

    def han_primary(self, c):
        rank = self.han_rank[c]
        size = LINEAR_THIRD * 251
        return number_to_primary((HAN_FIRST >> 24) + rank // size, rank % size) + (4 << 16)

    def implicit(self, c):
        if c in self.han_rank:
            return [(self.han_primary(c), COMMON, COMMON)]
        return [(0xE4 << 24 | c // 62500 + 4 << 16 | c // 250 % 250 + 4 << 8 | c % 250 + 4, COMMON, COMMON)]

    def next_primary(self, p):
        if p in self.primaries_set() and p < 0x82000000 or p >= 0xE4000000:
            return self.primaries[bisect.bisect_right(self.primaries, p)]
        if p < HAN_FIRST:
            return HAN_FIRST + 0x40200
        return self.han_primary(self.han_order[self.rank_of(p) + 1])

    def previous_primary(self, p):
        assert p < 0x82000000
        return self.primaries[bisect.bisect_left(self.primaries, p) - 1]

    def primaries_set(self):
        self._set = getattr(self, "_set", None) or set(self.primaries)
        return self._set

    def rank_of(self, p):
        lead, b2, b3 = p >> 24, p >> 16 & 255, p >> 8 & 255
        return (lead - (HAN_FIRST >> 24)) * LINEAR_THIRD * 251 + (b2 - 4) * LINEAR_THIRD + b3 - 2


def expand(text):
    """Characters, and ranges of them such as a-z."""
    out, i, text = [], 0, [ord(c) for c in text]
    while i < len(text):
        if i + 2 < len(text) and text[i + 1] == 0x2D:
            out += range(text[i], text[i + 2] + 1)
            i += 3
        else:
            out.append(text[i])
            i += 1
    return out
