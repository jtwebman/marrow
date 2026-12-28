"""Random questions about to_char, to_number, to_timestamp and to_date for scripts/expr_diff.py."""
from datetime import datetime, timedelta

TIME_WORDS = ["HH", "HH12", "HH24", "MI", "SS", "MS", "US", "FF1", "FF2", "FF3", "FF4", "FF5", "FF6", "SSSS", "SSSSS", "AM", "PM", "A.M.", "P.M.", "Y,YYY", "YYYY", "YYY", "YY", "Y", "IYYY", "IYY", "IY", "I", "BC", "AD", "B.C.", "A.D.",
              "MONTH", "Month", "month", "MON", "Mon", "mon", "MM", "DAY", "Day", "day", "DY", "Dy", "dy", "DDD", "IDDD", "DD", "D", "ID", "W", "WW", "IW", "CC", "J", "Q", "RM", "rm", "TZ", "tz", "TZH", "TZM", "OF"]
BETWEEN = ["", "", " ", " ", "-", "/", ":", ".", ",", "  ", "T", "\"T\"", "\" of \"", "\\", "\\\"", "x", "é", "日", "; ", "FX", "7", "\"", "_"]
NUMBER_WORDS = ["9", "9", "9", "9", "0", "0", ".", "D", ",", "G", "FM", "S", "MI", "PL", "SG", "PR", "L", "V", "TH", "th", "B", "RN", "rn", "EEEE", "eeee", "C", "SP", "x", " ", "\"a9\"", "é", "\\"]
USUAL_NUMBERS = ["999", "9999", "999.99", "FM999.99", "000", "FM0000", "9,999", "9G999D99", "999,999,999.99", "S999", "999S", "S999.9", "999.9S", "MI999", "999MI", "PL999", "SG99.9", "99.9SG", "999PR", "999.99PR", "FM999PR", "999th", "999TH", "FM99th",
                 "RN", "FMRN", "rn", "9.99EEEE", "9.9999eeee", "0EEEE", "99V99", "9V999", "L999.99", "0.9", ".99", "FM.99", "FM9.9", "FM9.0", "B999", "B99.99", "099.990", "FM990.099", "0999", "9990", "9,9,9", "FM9,999,999.99", "00000.00000", "FM999999999999999999999.999999999"]
USUAL_TIMES = ["YYYY-MM-DD", "YYYY-MM-DD HH24:MI:SS", "YYYY-MM-DD HH24:MI:SS.US", "YYYYMMDD", "YYYYMMDDHH24MISS", "DD Mon YYYY", "DD-MON-YY", "Dy, DD Mon YYYY HH24:MI:SS", "FMDay, FMDDth of FMMonth YYYY", "HH12:MI:SS AM", "HH:MI pm", "IYYY-IW-ID", "IYYY-IDDD", "YYYY-DDD", "YYYY-WW",
               "YYYY-MM-DD\"T\"HH24:MI:SSOF", "YYYY-MM-DD HH24:MI TZH:TZM", "YYYY-MM-DD HH24:MI:SS TZ", "J", "CC YY", "YYYY BC", "YYYY-MM-W", "MM/DD/YY", "FMMM/FMDD/YYYY", "FXYYYY-MM-DD", "FXYYYY MON DD", "SSSS", "Y,YYY MM", "RM YYYY", "HH24:MI:SS.MS", "SS.FF3", "Month DD, YYYY", "D DY DAY"]
INTEGERS = [0, 1, -1, 2, 3, 4, 5, 9, 10, 11, 12, 13, 21, 22, 23, 99, 100, 101, 111, 112, 113, 121, -4, -9, -12, -485, 485, 999, 1000, 1234, 3999, 4000, 12345, -12345, 999999, 1234567, 2147483647, -2147483648]
WIDE = [9223372036854775807, -9223372036854775808, 4294967296, 1000000000000, 999999999999999999]
DECIMALS = ["0", "0.0", "0.1", "-0.1", "0.01", "-0.01", "0.5", "1.5", "2.5", "-0.5", "0.05", "0.15", "0.25", "0.125", "12.34", "-12.34", "148.5", "485.8", "9.99", "99.99", "999.995", "0.999", "-0.999", "1234.5678", "3148.5", "1e10", "123456789.987654321", "0.00001234", "1.10", "100.00", "9.5", "0.0009995"]
FLOATS = DECIMALS + ["NaN", "Infinity", "-Infinity", "-0", "1e15", "1e16", "1e-5", "1e20", "123456.7", "1234567.891", "0.1234567890123456", "1e-300", "3.0000001"]
STAMPS = ["2020-02-29 13:04:05.123456", "2000-01-01 00:00:00", "1999-12-31 23:59:59.999999", "2024-12-30 12:00:00", "2021-01-03 00:30:00.5", "0001-01-01 00:00:00", "0044-03-15 11:59:00 BC", "0001-12-31 01:02:03 BC", "4713-01-01 00:00:00 BC", "0100-06-07 08:09:10", "12345-06-07 08:09:10",
          "2016-02-01 05:05:05.05", "1900-03-01 12:30:00", "2001-09-22 19:07:01.000009", "infinity", "-infinity", "0999-11-11 11:11:11", "2100-10-10 10:10:10.1"]
SPANS = ["0", "1 day", "-1 day", "1 year 2 mons 3 days 04:05:06.789", "-1 year -2 mons +3 days -04:05:06.789", "15 hours", "100 hours 7 minutes", "-0.000001 seconds", "25 months", "-13 months", "12 mons", "11 mons", "1000 years", "1 mon -1 day", "-15:30", "2147483647 days", "infinity", "-infinity", "12:00", "00:30"]
ZONES = ["UTC", "EST5EDT4,M3.2.0,M11.1.0", "<+0530>-5:30", "<-0330>3:30"]


def lit(s):
    return "'" + s.replace("'", "''") + "'"


def time_pattern(r):
    if r.random() < 0.3:
        return r.choice(USUAL_TIMES)
    out = r.choice(["", "", "", "", "", "FX", " ", "-"])
    for _ in range(r.choice([1, 1, 2, 3, 4, 6])):
        word = r.choice(TIME_WORDS)
        if r.random() < 0.15:
            word = r.choice([word.lower(), word.upper()])
        out += r.choice(["", "", "", "", "", "", "FM", "fm", "TM", "FMTM"]) + word + r.choice(["", "", "", "", "", "", "", "th", "TH", "SP"]) + r.choice(BETWEEN)
    return out


def number_pattern(r):
    if r.random() < 0.35:
        return r.choice(USUAL_NUMBERS)
    if r.random() < 0.3:
        return "".join(r.choice(NUMBER_WORDS) for _ in range(r.randint(1, 7)))
    # One that's likely to be right.
    before = "".join(r.choice("9990,") for _ in range(r.randint(0, 6)))
    after = r.choice(["", "", ".", "D"])
    if after:
        after += "".join(r.choice("9990") for _ in range(r.randint(0, 5)))
    elif r.random() < 0.15:
        after = "V" + "9" * r.randint(0, 4)
    sign = r.choice(["", "", "", "S", "MI", "PL", "SG", "PR"])
    body = before + after
    if sign:
        body = body + sign if sign == "PR" or r.random() < 0.5 else sign + body
    at = r.randint(0, len(body))
    return r.choice(["", "", "FM"]) + r.choice(["", "", "", "L", "B"]) + (body if r.random() < 0.8 else body[:at] + r.choice(["\"x\"", " ", "G", "L"]) + body[at:]) + r.choice(["", "", "", "", "th", "TH"])


def number(r):
    kind = r.choice(["int4", "int8", "numeric", "float8", "float4"])
    if kind == "int4":
        s = str(r.choice(INTEGERS) if r.random() < 0.7 else r.randint(-10 ** r.randint(1, 9), 10 ** r.randint(1, 9)))
    elif kind == "int8":
        s = str(r.choice(INTEGERS + WIDE) if r.random() < 0.7 else r.randint(-10 ** r.randint(1, 18), 10 ** r.randint(1, 18)))
    elif r.random() < 0.6:
        s = r.choice(FLOATS if kind != "numeric" else DECIMALS + ["NaN", "Infinity", "-Infinity", "1e30", "123456789012345678901234567890.123"])
        if kind == "float4" and s == "1e-300":
            s = "1e-30"
    else:
        s = "%.*f" % (r.randint(0, 6), r.uniform(-1, 1) * 10 ** r.randint(0, 9))
    return "%s::%s" % (lit(s), kind)


def stamp(r):
    if r.random() < 0.7:
        return r.choice(STAMPS)
    t = datetime(1, 1, 1) + timedelta(days=r.randrange(1000000), seconds=r.randrange(86400), microseconds=r.choice([0, r.randrange(1000000)]))
    return t.isoformat(" ")


def spoiled(r, s):
    """The text with something missing, doubled or changed, as people write it."""
    for _ in range(r.choice([0, 0, 0, 1, 1, 2, 3])):
        at = r.randint(0, len(s))
        s = r.choice([s[:at] + s[at + 1:], s[:at] + r.choice([" ", "-", "9", "0", ",", ".", "+", "x", ":", "é", "  "]) + s[at:], s[:at], s[at:], s.lower(), s.upper(), " " + s, s + " "])
    return s


def shown_time(r):
    """A text that a pattern may read."""
    if r.random() < 0.15:
        return r.choice(["", " ", "2020-13-01", "2021-02-29", "2020-02-30", "24:00:00", "12:60", "January", "Jan", "MARCH 5", "monday", "20200229", "2020 366", "2021 366", "2020-W53-7", "2,020", "44 BC", "13 am", "0 pm", "12:30 a.m.", "2459000", "EST", "+05:30", "-0330", "+16", "XII", "iv", "99999999999", "20", "-1", "-44-03-15",
                         "5874898-01-01", "294277-01-01", "4714-11-23 BC", "21 20"])
    t = datetime(1, 1, 1) + timedelta(days=r.choice([r.randrange(3000000), 737000 + r.randrange(4000)]), seconds=r.randrange(86400), microseconds=r.randrange(1000000))
    iso = t.isocalendar()
    pieces = {"YYYY": "%04d" % t.year, "MM": "%02d" % t.month, "DD": "%02d" % t.day, "HH24": "%02d" % t.hour, "HH12": "%02d" % (t.hour % 12 or 12), "MI": "%02d" % t.minute, "SS": "%02d" % t.second, "US": "%06d" % t.microsecond, "MS": "%03d" % (t.microsecond // 1000),
              "Mon": t.strftime("%b"), "Month": t.strftime("%B"), "Day": t.strftime("%A"), "Dy": t.strftime("%a"), "DDD": "%03d" % t.timetuple().tm_yday, "IYYY": "%04d" % iso[0], "IW": "%02d" % iso[1], "ID": str(iso[2]), "AM": "AM" if t.hour < 12 else "PM",
              "TZ": r.choice(["UTC", "EST", "cest", "MSK", "Z", "+02", "-03:30", "foo"]), "TZH": r.choice(["+05", "-11", "7"]), "TZM": "30", "OF": r.choice(["+01", "-03:30", "+15:59"]), "YY": "%02d" % (t.year % 100), "Y": str(t.year % 10), "YYY": "%03d" % (t.year % 1000),
              "WW": "%02d" % ((t.timetuple().tm_yday - 1) // 7 + 1), "W": str((t.day - 1) // 7 + 1), "CC": "%02d" % ((t.year - 1) // 100 + 1), "BC": r.choice(["BC", "AD"]), "J": str(t.toordinal() + 1721425), "SSSS": str(t.hour * 3600 + t.minute * 60 + t.second),
              "FF1": str(t.microsecond // 100000), "FF3": "%03d" % (t.microsecond // 1000), "FF6": "%06d" % t.microsecond, "RM": r.choice(["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]), "D": str(iso[2] % 7 + 1), "Q": str((t.month + 2) // 3), "Y,YYY": "%d,%03d" % divmod(t.year, 1000)}
    return pieces


def read_time(r):
    pieces = shown_time(r)
    if isinstance(pieces, str):
        return pieces, time_pattern(r)
    if r.random() < 0.6:
        words = r.choice([["YYYY", "MM", "DD"], ["YYYY", "Mon", "DD", "HH24", "MI", "SS"], ["YYYY", "MM", "DD", "HH12", "MI", "AM"], ["IYYY", "IW", "ID"], ["YYYY", "DDD"], ["YYYY", "WW"], ["DD", "Month", "YYYY"], ["YYYY", "MM", "DD", "HH24", "TZ"], ["YYYY", "MM", "DD", "TZH", "TZM"],
                          ["CC", "YY"], ["CC", "YYYY"], ["YYYY", "BC", "MM"], ["J"], ["YY", "MM", "DD"], ["SSSS"], ["YYYY", "MM", "W"], ["DD", "RM", "YYYY"], ["HH24", "MI", "SS", "MS"], ["SS", "FF3"], ["Dy", "DD", "Mon", "YYYY"], ["YYYY", "MM", "DD", "HH24", "MI", "OF"]])
    else:
        words = [r.choice(sorted(pieces)) for _ in range(r.randint(1, 5))]
    text, pattern = "", r.choice(["", "", "", "", "FX"])
    for i, word in enumerate(words):
        if i:
            apart = r.choice(["-", " ", "/", ":", "", ", ", "T"])
            text += apart
            pattern += apart if r.random() < 0.8 else r.choice(["", " ", "-", "  ", "\"T\"", "xx"])
        bare = r.random() < 0.15
        text += pieces[word].lstrip("0") or "0" if bare and pieces[word].isdigit() else pieces[word]
        ending = r.choice(["", "", "", "", "", "", "", "", "th"]) if pieces[word].isdigit() else ""
        text += ending
        pattern += ("FM" if bare else "") + (word if r.random() < 0.9 else word.lower()) + ending.upper()
    return spoiled(r, text), pattern


def read_number(r):
    pattern = number_pattern(r)
    k = r.random()
    if k < 0.4:
        # What to_char makes of it, in the same question: it's what people read back.
        return "to_char(%s, %s)" % (number(r), lit(pattern)), pattern
    s = "%.*f" % (r.randint(0, 4), r.uniform(-1, 1) * 10 ** r.randint(0, 7))
    s = r.choice([s, s, "%+.2f" % float(s), "{:,}".format(float(s)), "<%s>" % s.lstrip("-"), s.lstrip("-") + "-", "$" + s, " " + s, "XIV", "mcmxc", "IIII", " vii", "12th", "", "-", ".", "$1,234.56", "1 2 3", "-.5", "5.", "+7"])
    return lit(spoiled(r, s)), pattern


UNITS = ["microseconds", "microsecond", "usec", "us", "milliseconds", "msec", "ms", "second", "sec", "s", "minute", "min", "m", "hour", "hr", "h", "day", "d", "week", "w", "month", "mon", "quarter", "qtr", "year", "yr", "y", "decade", "dec", "century", "cent", "c", "millennium", "mil",
         "millennia", "epoch", "dow", "isodow", "doy", "isoyear", "julian", "jd", "j", "timezone", "timezone_h", "timezone_hour", "timezone_m", "timezone_minute", "z", "YEAR", "Days", "weeks", "now", "today", "infinity", "am", "bc", "", " day", "nonsense"]
WHOLE = [("timestamp", STAMPS), ("timestamptz", STAMPS), ("date", STAMPS), ("interval", SPANS), ("time", ["00:00", "23:59:59.999999", "24:00", "12:34:56.789"])]


def parts():
    """Every unit of times of every kind."""
    out = []
    for kind, values in WHOLE:
        for v in values:
            for unit in UNITS:
                value = "%s::%s" % (lit(v), kind)
                out.append("select extract(%s from %s) from t" % (lit(unit), value))
                out.append("select date_part(%s, %s) from t" % (lit(unit), value))
                out.append("select date_trunc(%s, %s) from t" % (lit(unit), value))
                if kind == "timestamptz":
                    out.append("select date_trunc(%s, %s, 'EST5EDT4,M3.2.0,M11.1.0') from t" % (lit(unit), value))
    return out


def questions(r, count):
    """A time zone, and a query to ask with it."""
    out = [("<-0330>3:30", q) for q in parts()]
    for i in range(count):
        k = r.random()
        if k < 0.25:
            of = r.choice(["timestamp", "timestamp", "timestamptz", "interval", "date"])
            call = "to_char(%s::%s, %s)" % (lit(r.choice(SPANS) if of == "interval" else stamp(r)), of, lit(time_pattern(r)))
        elif k < 0.55:
            call = "to_char(%s, %s)" % (number(r), lit(number_pattern(r)))
        elif k < 0.7:
            call = "to_number(%s, %s)" % (lambda a: (a[0], lit(a[1])))(read_number(r))
        else:
            text, pattern = read_time(r)
            call = "%s(%s, %s)" % (r.choice(["to_timestamp", "to_timestamp", "to_date"]), lit(text), lit(pattern))
        out.append((ZONES[i * len(ZONES) // count], "select %s from t" % call))
    return out
