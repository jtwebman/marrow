"""Writes pkg/types/zone_data.blood: every time zone's history, and the abbreviations Postgres knows.

Usage: scripts/zone-tables.sh, which runs this in the Linux box and moves the result into place.
The zones are the IANA time zone database (public domain) as Debian ships it, with the older history that
`backzone` holds. The abbreviations are from Postgres's `timezonesets/Default`; see licenses/postgresql.txt.
"""
import pathlib
import re
import struct
import subprocess
import tempfile

SOURCE = pathlib.Path("/usr/share/zoneinfo/tzdata.zi")
ABBREVIATIONS = pathlib.Path("/usr/share/postgresql/19/timezonesets/Default")
# Times are kept in five bytes, counted from here.
START = -(1 << 39)


def read(path):
    """A compiled file's transitions, its kinds of time, and the rule for everything after."""
    b = path.read_bytes()
    assert b[:4] == b"TZif" and b[4:5] >= b"2", path
    counts = lambda b: struct.unpack(">6I", b[20:44])
    universal, standard, leaps, times, kinds, chars = counts(b)
    b = b[44 + times * 5 + kinds * 6 + chars + leaps * 8 + standard + universal :]
    universal, standard, leaps, times, kinds, chars = counts(b)
    assert leaps == 0
    at = 44
    when = struct.unpack(">%dq" % times, b[at : at + 8 * times])
    at += 8 * times
    which = b[at : at + times]
    at += times
    kind = [struct.unpack(">iBB", b[at + 6 * i : at + 6 * i + 6]) for i in range(kinds)]
    at += 6 * kinds
    names = b[at : at + chars]
    rule = b[at + chars + standard + universal :].split(b"\n")[1]
    # A zone that starts in summer time would need more care before its first change.
    assert not kind[0][1], path
    return when, which, kind, names, rule


def packed(zone):
    when, which, kind, names, rule = zone
    # The first time is only there to say that a rule begins with a kind that's in force already.
    out = struct.pack("<HBBB", len(when), len(kind), len(names), len(rule))
    for east, summer, name in kind:
        out += struct.pack("<iBB", east, summer, name)
    out += names + rule
    for t, k in zip(when, which):
        assert 0 <= t - START < 1 << 40
        out += (t - START).to_bytes(5, "little") + bytes([k])
    return out


def literal(data):
    out = []
    for i, b in enumerate(data):
        out.append("\\0" if b == 0 else "\\" + chr(b) if b in b'"\\' else chr(b) if 32 <= b < 127 and b != ord("$") else "\\x%02x" % b)
    return "".join(out)


def wrapped(items):
    lines, line = [], "   "
    for x in items:
        if len(line) + len(x) + 2 > 140:
            lines.append(line)
            line = "   "
        line += " " + x + ","
    return "\n".join(lines + [line])


def main():
    version = re.search(r"# version (\S+)", SOURCE.read_text())[1]
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(["zic", "-b", "slim", "-d", folder, SOURCE], check=True)
        files = [p for p in pathlib.Path(folder).rglob("*") if p.is_file()]
        zones = {p.relative_to(folder).as_posix(): packed(read(p)) for p in files}
    data, places = b"", {}
    for zone in sorted(set(zones.values())):
        places[zone] = len(data)
        data += zone
    index, names = b"", b""
    for name in sorted(zones, key=str.lower):
        index += struct.pack("<HI", len(names), places[zones[name]])
        names += bytes([len(name)]) + name.encode()
    fixed, moving = {}, {}
    for line in ABBREVIATIONS.read_text(encoding="utf-8").splitlines():
        words = line.split("#")[0].split()
        if not words:
            continue
        word = words[0].lower()
        if re.fullmatch(r"-?\d+", words[1]):
            fixed[word] = (int(words[1]), len(words) > 2 and words[2] == "D")
        else:
            assert words[1] in zones, words
            moving[word] = words[1]
    out = "// Made by scripts/zone-tables.sh from version %s of the IANA time zone database (public domain) and\n" % version
    out += "// Postgres 19's `timezonesets/Default` (see licenses/postgresql.txt). Don't change it by hand.\nnamespace types\n\n"
    out += 'pub const ZONES_VERSION: str = "%s"\n\n' % version
    out += "/// Abbreviation, seconds east of UTC, and whether it's summer time.\n"
    out += "priv const ABBREVIATIONS: [(str, i32, bool); %d] = [\n%s\n]\n\n" % (len(fixed), wrapped('("%s", %d, %s)' % (k, v[0], str(v[1]).lower()) for k, v in sorted(fixed.items())))
    out += "/// Abbreviations whose meaning changed over the years, and the zone whose history says what they meant.\n"
    out += "priv const MOVING_ABBREVIATIONS: [(str, str); %d] = [\n%s\n]\n\n" % (len(moving), wrapped('("%s", "%s")' % x for x in sorted(moving.items())))
    out += "priv const ZONE_COUNT: u64 = %d\npriv const ZONE_NAMES_AT: u64 = %d\npriv const ZONES_AT: u64 = %d\npriv const ZONE_TIME_START: i64 = %d\n\n" % (len(zones), len(index), len(index) + len(names), START)
    blob = index + names + data
    out += "/// For each zone, sorted by name in lower case: where its name is, as a u16, and where its history is, as a u32. Then the names, each\n"
    out += "/// after its length. Then the histories: how many changes as a u16; how many kinds of time, bytes of abbreviations and bytes of the\n"
    out += "/// rule; the kinds (seconds east as an i32, summer or not, where the abbreviation starts); the abbreviations; the rule for all\n"
    out += "/// later times; and the changes, each five bytes of time and one for the kind.\n"
    out += 'priv const ZONES: [u8; %d] = b"%s"\n' % (len(blob), literal(blob))
    print(out, end="")


if __name__ == "__main__":
    main()
