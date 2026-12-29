"""Checks pkg/collate against Unicode's conformance tests and stock Postgres. Run it through scripts/collate-diff.sh.

collate_diff.py conformance FOLDER PROGRAM      every line of Unicode's files must sort after the one before it
collate_diff.py sample FOLDER                   some of those lines, for apps/collate_diff/unicode.txt
collate_diff.py stock SEED COUNT PROGRAM RULES  random texts in every language sort as in stock with ICU
collate_diff.py save SEED COUNT PROGRAM RULES   prints the orders that agree, for apps/collate_diff/stock.txt
"""
import json
import pathlib
import random
import subprocess
import sys
import unicodedata

FILES = {"CollationTest_CLDR_NON_IGNORABLE_SHORT.txt": "und", "CollationTest_CLDR_SHIFTED_SHORT.txt": "und-u-ka-shifted-ks-level4"}


def run(program, questions):
    done = subprocess.run([str(pathlib.Path(program).resolve())], input="\n".join(questions).encode() + b"\n", capture_output=True, check=True)
    return done.stdout.decode().splitlines()


def lines_of(folder, name):
    out = []
    for line in open(pathlib.Path(folder) / name, encoding="utf-8"):
        points = [int(x, 16) for x in line.split("#")[0].split(";")[0].split()]
        # Half of a pair of UTF-16 isn't text in UTF-8.
        if points and not any(0xD800 <= c < 0xE000 for c in points):
            out.append("".join(map(chr, points)))
    return out


def sample(folder):
    rng = random.Random(1)
    for name, order in FILES.items():
        texts = lines_of(folder, name)
        print("order", order)
        for i in sorted(rng.sample(range(len(texts)), 2500)):
            print(texts[i].encode().hex())


def conformance(folder, program):
    bad = 0
    for name, order in FILES.items():
        texts = lines_of(folder, name)
        answers = run(program, ["order " + order] + [t.encode().hex() for t in texts])[1:]
        assert len(answers) == len(texts)
        keys = [bytes.fromhex(a.split()[0]) for a in answers]
        for i in range(1, len(texts)):
            said = answers[i].split()[1]
            keyed = "<" if keys[i - 1] < keys[i] else "=" if keys[i - 1] == keys[i] else ">"
            if keyed == ">" or said != keyed:
                bad += 1
                if bad < 20:
                    print(name, [f"{ord(c):04X}" for c in texts[i - 1]], [f"{ord(c):04X}" for c in texts[i]], "compare", said, "keys", keyed, keys[i - 1].hex(), keys[i].hex())
        print(f"{name}: {len(texts)} texts, {bad} wrong")
    return bad


def samples():
    for line in open(pathlib.Path(__file__).parent / "collate_samples.txt", encoding="utf-8"):
        place, kind, *texts = line.split()
        yield place, kind, ["".join(chr(int(c, 16)) for c in t.split("+")) for t in texts]


# Letters of many scripts, signs, digits, marks, characters that weigh nothing, and some made of others.
COMMON = [chr(c) for a, b in [(0x20, 0x7F), (0x20, 0x7F), (0x41, 0x7B), (0xA0, 0x250), (0x300, 0x346), (0x370, 0x400), (0x400, 0x530), (0x5D0, 0x5EB), (0x620, 0x660), (0x905, 0x94E),
          (0xE01, 0xE4F), (0xF40, 0xF6D), (0x1100, 0x1200), (0x1E00, 0x1F00), (0x2000, 0x2070), (0x2460, 0x24F0), (0x3041, 0x30FF), (0x3400, 0x3420), (0x4E00, 0x4E40), (0x9F00, 0x9F40),
          (0xAC00, 0xAC80), (0xF900, 0xF920), (0xFF01, 0xFF60), (0x1D400, 0x1D440), (0x20000, 0x20010)] for c in range(a, b)]
COMMON += ["\u0f71\u0f72", "\u0fb2\u0f71\u0f80", "l\u00b7", "\u00ad", "\u200d", "\ufb01", "\u3300", "\ufdfa", "\u0e40\u0e01", "10", "2", "007", "\u0661", "\U0001F600", "\u0001"]


def old(text):
    """Only characters that the older Unicode of stock's ICU knows too."""
    return all(unicodedata.category(c) != "Cn" for c in text)


def texts_for(rng, own, count):
    pool = [t for t in COMMON if old(t)]
    own = [t for t in own if old(t)] or ["a"]
    out = {""}

    def unit():
        k = rng.random()
        t = rng.choice(own) if k < 0.4 else rng.choice("abcdehlnosuz") if k < 0.6 else rng.choice(pool)
        return rng.choice([t, t, t, t.upper(), t.lower(), t.title(), unicodedata.normalize("NFC", t), unicodedata.normalize("NFD", t)])

    while len(out) < count:
        text = [unit() for _ in range(rng.choice([1, 1, 2, 2, 3, 4, 6]))]
        out.add("".join(text))
        for _ in range(3):
            near = list(text)
            near[rng.randrange(len(near))] = unit()
            if rng.random() < 0.3:
                near.insert(rng.randrange(len(near) + 1), unit())
            out.add("".join(near))
    out = [t for t in out if "\0" not in t]
    rng.shuffle(out)
    return out


def options(rng):
    """Settings for a language, many of them the usual ones."""
    out = []
    if rng.random() < 0.5:
        return ""
    for key, values in [("ks", ["level1", "level2", "level3", "level4", "identic"]), ("ka", ["shifted", "noignore"]), ("kv", ["space", "punct", "symbol", "currency"]), ("kf", ["upper", "lower", "false"]),
                        ("kc", ["true", "false"]), ("kb", ["true", "false"]), ("kn", ["true"]), ("kr", ["grek-latn", "digit-punct", "zzzz-latn", "hani-cyrl", "deva-space-copt-kana", "symbol-arab-zzzz"])]:
        if rng.random() < 0.3:
            out.append(key + "-" + rng.choice(values))
    return "-".join(sorted(out))


MISSING = {'aa', 'af', 'bal', 'bal-latn', 'cu', 'dz', 'kk-arab', 'sgs', 'ssy', 'vo', 'wae', 'blo', 'br'}


def place_of(name):
    parts = name.split('-')
    return '_'.join([parts[0]] + [p.title() if len(p) == 4 else p.upper() for p in parts[1:]])


def stock(seed, count, program, rules, save, same):
    rng = random.Random(seed)
    bad = 0
    for place, kind, own in samples():
        # Stock's ICU leaves some languages out, but takes their rules.
        given = rules[f"{'root' if place == 'und' else place_of(place)} {kind}"] if (place in MISSING or kind in ("eor", "gb2312", "big5han")) else None
        for turn in range(3):
            more = options(rng) if turn and not given else ""
            name = place + "-u-" + ("" if kind == "standard" else f"co-{kind}-") + "kk-true"
            name += "".join("-" + x for x in more.split("-") if x)
            texts = texts_for(rng, own, count)
            # A search takes l and a middle dot for two since CLDR-19476, which stock's ICU is too old for.
            if kind.startswith("search") and not same:
                texts = [t for t in texts if not set(t) & set("\u00b7\u0387\u013f\u0140")]
            rule = ", rules='[normalization on]" + given.replace("'", "''") + "'" if given else ""
            script = f"set client_min_messages=error; set icu_validation_level=disabled; drop collation if exists x; create collation x (provider=icu, locale='{'und-u-kk-true' if given else name}'{rule}, deterministic=false);\n"
            script += "create temp table t (i int, c text collate x);\ncopy t from stdin;\n"
            script += "".join(f"{i}\t" + t.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t") + "\n" for i, t in enumerate(texts)) + "\\.\n"
            script += "select i, dense_rank() over (order by c) from t order by 2, 1;\n"
            done = subprocess.run(["psql", "-h", "/tmp", "-U", "postgres", "-XqAt", "-F", " ", "-v", "ON_ERROR_STOP=1"], input=script.encode(), capture_output=True)
            if done.returncode:
                print(name, done.stderr.decode()[:300], file=sys.stderr if save else sys.stdout)
                bad += 1
                continue
            ranks = [tuple(map(int, x.split())) for x in done.stdout.decode().split("\n") if x]
            answers = run(program, ["order " + name] + [t.encode().hex() for t in texts])
            if answers[0] != "ok":
                print(name, "isn't known to us")
                bad += 1
                continue
            keys = [bytes.fromhex(a.split()[0]) for a in answers[1:]]
            wrong = []
            for (i, r), (j, q) in zip(ranks, ranks[1:]):
                want = "=" if r == q else "<"
                got = "=" if keys[i] == keys[j] else "<" if keys[i] < keys[j] else ">"
                if want != got:
                    wrong.append((texts[i], want, got, texts[j]))
            if save:
                if not wrong:
                    print("order", name)
                    for i, r in ranks:
                        print(texts[i].encode().hex(), r)
            elif wrong:
                bad += 1
                print(name, len(wrong), "of", len(texts), "  ".join(f"{show(a)} {w} not {g} {show(b)}" for a, w, g, b in sorted(wrong, key=lambda x: len(x[0]) + len(x[3]))[:3]))
    if save:
        return 0
    print(f"{bad} orders differ")
    return bad


def show(text):
    return text + "(" + " ".join(f"{ord(c):04X}" for c in text) + ")" if text.isprintable() else "(" + " ".join(f"{ord(c):04X}" for c in text) + ")"


if __name__ == "__main__":
    if sys.argv[1] == "conformance":
        sys.exit(conformance(sys.argv[2], sys.argv[3]) > 0)
    if sys.argv[1] == "sample":
        sys.exit(sample(sys.argv[2]))
    known = json.load(open(sys.argv[5], encoding="utf-8"))
    sys.exit(stock(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], known, sys.argv[1] == "save", sys.argv[1] == "same") > 0)
