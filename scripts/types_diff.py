"""Compares pkg/types with stock Postgres. Run it through scripts/types-diff.sh.

types_diff.py ask CASES ANSWERS        answer the questions in CASES with stock
types_diff.py make SEED COUNT CASES    write random and edge-case questions
types_diff.py zones SEED COUNT CASES    write questions about COUNT times in every time zone, most of them near a change
types_diff.py compare CASES STOCK OURS report every difference
types_diff.py sample COUNT CASES STOCK OURS
                                       print at most COUNT questions of each sort with stock's answers, for the repo
"""
import ipaddress
import random
import re
import struct
import sys
from collections import Counter
from datetime import datetime, timedelta

TYPES = "bool int2 int4 int8 float8 numeric text varchar bpchar timestamp timestamptz uuid float4 oid name char xid date time interval bytea inet cidr macaddr macaddr8".split()
NETS = ("inet", "cidr")
MACS = ("macaddr", "macaddr8")
NUMBERS = "int2 int4 int8 numeric float8 float4".split()
TEXTS = ("text", "varchar", "bpchar")
OID = dict(bool=16, int2=21, int4=23, int8=20, float8=701, numeric=1700, text=25, varchar=1043, bpchar=1042,
           timestamp=1114, timestamptz=1184, uuid=2950, float4=700, oid=26, name=19, char=18, xid=28,
           date=1082, time=1083, interval=1186, bytea=17, json=114, jsonb=3802, inet=869, cidr=650, macaddr=829, macaddr8=774)
ARRAY_OID = dict(_bool=1000, _int2=1005, _int4=1007, _int8=1016, _float8=1022, _numeric=1231, _text=1009, _varchar=1015, _bpchar=1014,
                 _timestamp=1115, _timestamptz=1185, _uuid=2951, _float4=1021, _oid=1028, _name=1003, _char=1002, _xid=1011,
                 _date=1182, _time=1183, _interval=1187, _bytea=1001, _json=199, _jsonb=3807, _inet=1041, _cidr=651, _macaddr=1040, _macaddr8=775)
# Arithmetic with the others is compared by expr_diff.py.
PLAIN = [t for t in TYPES if t[:4] not in ("date", "time", "inte") and t not in NETS + MACS]
TIMES = {("date", "timestamp"), ("date", "timestamptz"), ("timestamp", "date"), ("timestamptz", "date"), ("timestamp", "time"), ("timestamptz", "time"), ("time", "interval"), ("interval", "time"),
         ("time", "time"), ("interval", "interval")}
ZONES = ["UTC", "EST5EDT4,M3.2.0,M11.1.0", "<+0530>-5:30", "-3", "AAA-10BBB,M10.1.0,M4.1.0/3", "XXX3YYY2,J60/0,300",
         "QQQ-1RRR", "7.25"]


def named(t):
    return '"char"' if t == "char" else t


def esc(s):
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")


def unesc(s):
    out, i = [], 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            out.append({"t": "\t", "n": "\n", "r": "\r"}.get(s[i + 1], "\\"))
            i += 2
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


# ---- questions ----

SPACES = ["", "", "", "", " ", "  ", "\t", "\n", " \v\f\r"]
EDGES = {
    "bool": "t f true false TRUE yes no y n on off of o 1 0 tr tru truee fal nope 2 01 10 onn offf T F".split() + ["", " ", " t ", "t f"],
    "int2": "0 1 -1 32767 32768 -32768 -32769 +5 007 -0".split(),
    "int4": "0 1 -1 2147483647 2147483648 -2147483648 -2147483649 21474836480x 2147483650x".split(),
    "int8": "0 9223372036854775807 9223372036854775808 -9223372036854775808 -9223372036854775809 99999999999999999999x".split(),
    "float8": ("0 -0 1 0.1 0.5 1e15 1e14 123456789012345 1234567890123456 1e-4 1e-5 1e23 9007199254740993 5e-324 2.4703282292062327e-324 "
               "2.4703282292062328e-324 1.7976931348623157e308 1.7976931348623159e308 1e309 1e-400 inf -inf infinity +Infinity nan NaN(1) nan() "
               "nan(x-) -nan .5 5. . 1e 1e+ 1.5e3x 0x10 0x1.8p3 0x1p-1074 0x1p-1075 0x1.8p-1075 0x1p1024 0x1.fffffffffffff8p1023 0x.8 0x 0x. 0xp1 "
               "1_000 --1 +-1 2.2250738585072014e-308 2.2250738585072011e-308 8.41e21 2e22 100000000000000.5 1e999999999999").split(),
    "numeric": ("0 -0 0.00 1 1.0 -1.50 .5 5. . 1e3 1e-3 1.5e-3 1E+3 1_000 1__0 _1 1_ 1_000.000_1 1._5 1e1_0 1e_1 1e 1e+ 0x1F 0xfg 0x_1 0x 0o17 0o8 "
                "0b101 0b2 -0x10 0x1.5 nan NaN +nan -nan inf -inf +infinity Infinity infi 1e131071 1e131072 1e200000 1e-16383 1e-16384 0e-20000 "
                "1e1073741823 1e1073741824 1e-1073741824 1e99999999999x 99999.995 9999.9999 0.00005 0.0000499 12345678901234567890.123456789 "
                "9999999999999999.99999999999999999999").split(),
    "uuid": ["a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", "A0EEBC99-9C0B-4EF8-BB6D-6BB9BD380A11", "{a0eebc99-9c0b4ef8-bb6d6bb9-bd380a11}",
             "a0eebc999c0b4ef8bb6d6bb9bd380a11", "a0ee-bc99-9c0b-4ef8-bb6d-6bb9-bd38-0a11", "{a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11",
             "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a1", "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11-", " a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11",
             "a0eebc9-99c0b-4ef8-bb6d-6bb9bd380a11", "", "{}"],
    "text": ["", " ", "a", "abc", "abc   ", "héllo", "日本語", "😀😀", "a'b\\c", "tab\there", "\x01\x02", "Zz", "a\nb", "true", "42", "1.5"],
}
EDGES["float4"] = EDGES["float8"] + (
    "1e38 3.4028235e38 3.4028235677973366e38 3.4028235677973365e38 3.4028236e38 1e39 1e-45 1.4e-45 7.006492321624085e-46 7.0064923216240854e-46 7.1e-46 "
    "1.17549435e-38 1.1754943e-38 1e5 1e6 999999 9999999 1234567 16777216 16777217 16777219 33554433 0.1 1e-4 1e-5 0x1p-149 0x1p-150 0x1.8p-150 0x1p128 "
    "0x1.fffffep127 0x1.ffffffp127 0x1.000001p0 0x1.0000011p0 0x1.000003p0 8388608.5 8388609.5 1.00000005960464477539 1.00000005960464477540").split()
EDGES["oid"] = ("0 1 42 010 08 0x1F 0X1f 0x 0xg 0b11 0b2 0b 0o17 -1 -0 +7 -2147483648 -2147483649 -4294967295 4294967295 4294967296 1_000 7x 7.0 "
                "18446744073709551615 18446744073709551616 -18446744073709551615 99999999999999999999999 - + --1 x 0xffffffff 0x100000000 037777777777 040000000000 "
                "00 0x0x1 0b0b1 -010 -0x1 ").split() + ["", " ", " 7 ", "7 8", "- 1", "\v7\f"]
EDGES["xid"] = EDGES["oid"]
EDGES["name"] = EDGES["text"] + ["x" * n for n in (62, 63, 64, 100)] + ["x" * 62 + "é", "x" * 61 + "é", "日" * 21, "日" * 22, "x" + "😀" * 16, "a ", " a"]
EDGES["char"] = EDGES["text"] + ["ab", "\\", "\\1", "\\10", "\\101", "\\303", "\\377", "\\400", "\\777", "\\000", "\\008", "\\1012", "\\\\", "é", "\x7f", "0", "~"]
EDGES["varchar"] = EDGES["text"]
EDGES["bpchar"] = EDGES["text"] + ["a ", "a  ", "   ", "a \t", "a\t ", "a\u00a0", "日本 ", "1 ", " 1.5  ", "true ", "2020-01-31  ", "a" + " " * 300]
EDGES["timestamp"] = [
    "epoch", "infinity", "-infinity", "+infinity", "today", "tomorrow", "yesterday", "today 10:00", "yesterday allballs",
    "2020-01-31", "2020-02-30", "2020-13-01", "13/13/2020", "2020-01-31 24:00", "2020-01-31 24:00:01", "2020-01-31 23:59:60",
    "2020-01-31 23:59:60.5", "2020-01-31 12:60", "04:05 2020-01-01", "2020-01-31 04:05:06.7891234", "2020-01-31 04:05:06.9999995",
    "2020-01-31T04:05:06Z", "2020-01-31t04:05", "20200131T040506", "20200131 040506.789", "20200131 0405", "200131", "Jan 31 2020",
    "31 Jan 2020", "January 31, 2020 AD", "2020-Jan-31", "31-Jan-2020", "Jan-31-2020", "31-Jan-99", "99-Jan-31", "2020.031", "2020 031",
    "2020-031", "J2451187", "J2451187.5", "julian 2451187", "J2451187-08", "jd 0", "J99999999999", "4714-11-24 BC", "4714-11-23 BC",
    "0001-01-01 BC", "0000-01-01", "0001-01-01", "0099-01-01", "294276-12-31 23:59:59.999999", "294277-01-01", "5874897-12-31", "5874898-01-01",
    "2020-01-31 10:00 am", "2020-01-31 12:00 am", "2020-01-31 12:00 pm", "2020-01-31 13:00 pm", "2020-01-31 10 pm", "2020-01-31 10:00 AM PM",
    "Fri 2020-01-31", "2020-01-31 Friday", "Fri Jan 31 04:05:06 2020", "Fri Jan 31 04:05:06 2020 PST", "1/2/2020", "31/1/2020", "1/2/03", "1-2-3",
    "2020-01-31 04:05 dst", "2020-01-31 04:05 EST dst", "2020-01-31 04:05 dst EST", "2020-01-31 04:05 bogus", "2020-01-31 04:05 foo/bar",
    "2020-01-31 04:05 foo5", "2020-01-31 04:05 foo5bar", "2020-01-31 04:05 +15:59:59", "2020-01-31 04:05 +16", "2020-01-31 04:05-1530", "2020-01-31 04:05 +5:60",
    "2020-01-31 04:05 - 8", "2020-01-31 04:05 +", "2020-01-31 040506-08", "2020-01-31 04:05:06 America/New_York", "2020-01-31 America/Nowhere",
    "2020-01-31 04:05 MSK", "2020-01-31 UTC+3", "2020-01-31 utc", "2020-01-31 zulu", "2020-01-31 Etc/GMT+5", "2020-01-31 Etc/GMT-15",
    "", " ", "x", "é", "2020-01-31 é", "2020-01-31\x01", "(2020-01-31)", "2020-01-31,04:05", "1" * 160, "2020-01-31 " + " " * 200 + "04:05",
    "1 " * 30, "9999999999-01-01", "99999999990101", "2147483647 001", "2147483647-001", "1999 366", "2000 366", "2000 000", "20.5", "123.456",
    "2020-01-31 04:05:06.789.1", "2020-01-31 4:5:6", "2020-01-31 04:", "2020-01-31 04::06", "2020-01-31 04:05.5", "2020-01-31 04:05:06.", "2020-01-31 y 5",
    "2020-01-31 at 04:05", "on 2020-01-31", "2020-01-31 t 040506", "2020-01-31 t04:05", "2020-at-31", "sept 5 2020", "5 sep 20", "5 sept 1920 BC",
    "2020-01-31 now", "now epoch", "2020-01-31 04:05 99999999999:00", "2020-03-08 02:30", "2020-11-01 01:30", "2020-03-08 02:30 EDT", "2020-11-01 01:30 EST"]
EDGES["timestamptz"] = EDGES["timestamp"]
EDGES["date"] = EDGES["timestamp"] + ["5874897-12-31", "5881580-07-11", "5881580-07-12", "4714-11-24 BC", "4714-11-23 BC", "J0", "J2147483647", "J2147483648", "294277-01-01 BC"]
EDGES["time"] = EDGES["timestamp"] + [
    "04:05", "24:00", "24:00:00.000001", "23:59:60", "23:59:59.9999999", "040506", "0405", "04", "4", "04:05:06.789", "04:05 PM", "4 pm", "12 am", "13 pm", "04:05:06 PST", "04:05:06-08",
    "04:05:06 America/New_York", "04:05:06 EST5EDT4,M3.2.0,M11.1.0", "2020-01-31 04:05:06 EST5EDT4,M3.2.0,M11.1.0", "allballs", "T040506", "t 04:05", "T04:05:06.5Z", "040506.789",
    "0405-08", "040506+05:30", "04:05 dst", "04:05 utc+3", "J2451187 04:05", "04:05 J2451187", "-04:05", "04:05:06 2020-01-31", "1.5", "04.5", "0405.5", "040506.5 am", "04:05 BC", "25:00", "04:60"]
EDGES["interval"] = [
    "", " ", "0", "1", "-1", "1.5", "-1.5", ".5", "-.5", "5.", "1 day", "1 days", "1.5 days", "-1.5 days", "1 day -1 hour", "1 mon", "1.5 mon", "-1.5 months", "1 year", "1.5 years", "1.04 years", "1.05 years",
    "1 week", "1.5 weeks", "1 decade", "1.55 decades", "1 century", "1 millennium", "1.5 millennia", "1 us", "1.5 us", "2.5 us", "1.4 us", "1 ms", "1.0005 ms", "1.0005001 ms", "1 microsecond", "1 microseconds",
    "1 microsecondxyz", "1 millisecon", "1 msecs", "1 sec", "59.9999999 secs", "1 s", "1 m", "1 h", "1 d", "1 w", "1 y", "1 c", "1 mil", "1 dec", "1 q", "1 qtr", "1 quarter", "1 month 2 months", "1 day 2 days",
    "1 day ago", "ago", "ago 1 day", "1 day ago ago", "1 day 2 hours ago", "-1 day ago", "1 day 02:03", "1 day 02:03:04.5", "1 day -02:03", "-1 day 02:03", "+1 day", "02:03", "2:3", "02:03:04", "02:03:04.123456789", "02:03.5",
    "02:03:", "02:", ":03", "-02:03", "+02:03", "- 02:03", "02:60", "02:59:60", "02:59:61", "999999:00", "2562047788:00:54.775807", "2562047788:00:54.775808", "-2562047788:00:54.775808", "-2562047788:00:54.775807",
    "2562047789:00", "1 2:03", "1 2:03:04", "1 day 2", "1 2 hours", "1 2 3", "1-2", "-1-2", "+1-2", "1-12", "1-11", "1--2", "1-2 3 4:05:06", "-1-2 +3 -4:05:06", "1-2 year", "1-2 mon", "1-2 day", "1.2-3", "@ 1 day", "@1 day",
    "@ 1 minute ago", "1day", "1day2hours", "1hour30min", "1h30m", "1y2mon3d4h5m6s", "1 at 2 hours", "1 day on", "infinity", "-infinity", "+infinity", "inf", "infinity ago", "-infinity ago", "infinity 1 day", "1 day infinity",
    "infinity infinity", "P1Y", "P1Y2M3DT4H5M6S", "P1.5Y", "P1.5M", "P1.5D", "P1W", "P1W2D", "PT1.5H", "PT1.5S", "PT0.0000015S", "P-1Y-2M3DT-4H-5M-6S", "P0001-02-03T04:05:06", "P0001-02-03", "P00010203T040506", "P00010203", "PT040506",
    "PT040506.7", "PT04:05:06.7", "PT04:05", "PT04", "P1", "P", "PT", "P1YT", "P1T", "PY", "P1Y1", "P1H", "PT1D", "PT1Y", "P1Y2M3DT4H5M6S ago", "p1y", "P 1Y", " P1Y", "P1Y ", "P.5Y", "P1.Y", "P-.5D", "P1e1Y", "P1e-1D", "PT1e3S", "P+1Y", "P1-2",
    "P1-2-3-4", "P1-2-3T", "PT1:2:3:4", "PT1:2:3", "P2147483647Y", "P2147483648M", "P2147483647M", "PT9223372036854.775807S", "P1e15Y", "P1e16D",
    "178956970 years 7 mons", "178956970 years 8 mons", "-178956970 years -8 mons", "-178956970 years -9 mons", "178956971 years", "2147483647 days", "2147483648 days", "-2147483648 days", "-2147483649 days",
    "2147483647 mons 2147483647 days 9223372036854775807 us", "-2147483648 mons -2147483648 days -9223372036854775808 us", "2147483647 mons 2147483647 days 9223372036854775806 us", "9223372036854775807 us", "9223372036854775808 us",
    "-9223372036854775808 us", "-9223372036854775808 us ago", "2147483647 mons 1 mon", "2147483647 years", "2147483648 years", "99999999999999999999 us", "2147483647.5 days", "0.1 us 0.1 ms", "1.0 s 1 ms", "1.5 s 1 ms", "1 s 1 us", "1 ms 1 us", "1 ms 1 sec",
    "1 decade 1 century 1 year 1 millennium", "1 week 1 day", "0 days", "-0 days", "-0.5 mons", "1 day 25:00", "3000000 months", "1/2 day", "1,2 days", "1 day, 2 hours", "one day", "1 dayz", "jan", "2020-01-01", "1 year 2020-01-01", "12:00 am", "1 pm",
    "monday", "1 utc", "1 day 02:03+01", "02:03:04-05", "1 +2:03", "1 +2", "-2:03 days", "02:03 hours", "1.5:03", "02:03.5:06", "1e3 us", "0x10 days", "1" * 60, "1 day " * 13, "9" * 30 + " days", "1.999999999 s", "0.9999995 s", "0.99999949 s", "-0.9999995 s",
    "1.3 years 1.3 mons", "0.7 weeks", "0.123456789 days", "0.33 mon", "6.4 weeks", "1 day 0.5", "1 mon 0.5", "\u00e9", "1 \u00e9", "1 day\x01"]
EDGES["bytea"] = ["", " ", "abc", "\\x", "\\x0", "\\x00", "\\x0aFf", "\\X0a", "\\x0g", "\\xg0", "\\x 0a 0b ", "\\x0 a", "\\x0a\n0b\t", "\\x0a\v0b", "\\x\u00e9", "\\x0\u00e9", "\\", "\\\\", "\\\\\\", "\\0", "\\00", "\\000", "\\001", "\\377", "\\400", "\\378", "\\387",
                  "a\\101b", "\\1234", "\u00e9", "a\\", "a\\b", "\\x" + "ab" * 40, " \\x00", "x00", "\x01\x7f", "'\"", "\\xx"]
EDGES["inet"] = EDGES["cidr"] = (
    "1.2.3.4 1.2.3.4/24 1.2.3.0/24 1.2.3 1.2.3/24 1.2 1 10 10/8 10/7 10/15 10/16 10/24 10.1/16 192.168 192.168.1 128 223 224 224/8 224.0 224.1 225 239 240 255 127 1.2.3.4/32 1.2.3.4/33 1.2.3.4/0 0/0 0.0.0.0/0 0 "
    "1.2.3.4/ 01.02.03.04 1.2.3.256 1.2.3.4.5 1..2 .1.2 1.2.3. 1.2.3.4/024 1.2.3.4/a 1.2.3.4/24a 0x0a 0x0a01 0x0a0b0c0d 0x0a0b0c0d0e 0xa 0x 0xg 0x0a/8 0X0a0b 0x0a0b.1 0x0a0b0c0 0x/8 1.2.3.4/255.255.255.0 a 1.2.3.4/+8 1.2.3.4/-1 "
    "0000001.2.3.4 1.0000002.3.4 300 1.2.3.4x 1.2.3.4/32/8 255.255.255.255/31 255.255.255.254/31 :: ::1 ::/0 ::1/128 ::1/129 ::1/64 1:2:3:4:5:6:7:8 1:2:3:4:5:6:7:8:9 1:2:3:4:5:6:7 1::8 1:2:: ::1:2 1::2::3 :1 1: : ::: :::: 1::2:/64 1:2:/64 "
    "ABCD:ef01:: 12345:: 00001:: 0001:: ::1.2.3.4 ::ffff:1.2.3.4 ::ffff:1.2.3.4/96 ::ffff:1.2.3 ::ffff:1.2.3.4.5 ::ffff:1.2.3.256 ::ffff:01.2.3.4 1:2:3:4:5:6:1.2.3.4 1:2:3:4:5:6:7:1.2.3.4 1:2:3:4:5:6:7:8.1 ::1.2.3.4:5 g:: ::1%eth0 [::1] ::1/ ::1/a "
    "::1/064 2001:db8::/32 2001:db8::1/32 2001:db8:0:0:1:0:0:1 2001:0:0:1:0:0:0:1 1:0:2:3:4:5:6:7 0:0:0:0:0:0:1:2 ::5:0:0 ::ffff:0:0 ::ffff:0:1.2.3.4 1:2:3:4:5:6:7:: ::2:3:4:5:6:7:8 1:2:3:4:5:6:7:8:: ::1:2:3:4:5:6:7:8 1:2:3:4::5:6:7:8 fe80::1/10 fe80::/10 "
    "::0.0.0.1 ::0.1.0.0 ::1.0 0::0/00 ::/+1 ::ffff:1.2.3.4/33 ::0.0.1.2 1.2.3.4\u00e9 ::1.2.3.4/ ::1.2.3./8 ::1.2..4 ::1. ::1.2.3.4/0 ::1.2.3.0/120 1::1.2.3.4 1:2:3:4:5::1.2.3.4 1:2:3:4:5:6::1.2.3.4 1:0:0:0:0:0:0:0 0:0:0:1:0:0:0:0 0:0:1:0:0:0:0:0").split() + ["", " "]
EDGES["macaddr"] = EDGES["macaddr8"] = (
    "08:00:2b:01:02:03 08-00-2b-01-02-03 08002b:010203 08002b-010203 0800.2b01.0203 0800-2b01-0203 08002b010203 8:0:2b:1:2:3 8-0-2b-1-2-3 08:00:2B:01:02:03 08:00:2b:01:02 08:00:2b:01:02:03:04 08:00:2b:01:02:03:04:05 08002b0102030405 "
    "0800.2b01.0203.0405 08002b:0102030405 08002b01:02030405 08:00:2b-01:02:03 a gg:00:2b:01:02:03 108:00:2b:01:02:03 fff:0:0:0:0:0 fffffffff:0:0:0:0:0 08:002b:010203 08.00.2b.01.02.03 08.00.2b.01.02.03.04.05 08:00:2b:ff:fe:01:02:03 "
    "0:0:0:0:0:0 00:00:00:00:00:00 08002b01020304 0800:2b01:0203 0800:2b01:0203:0405 0800-2b0102:03 ffffffffffff ffffffffffffffff 08_00_2b_01_02_03 08-002b010203 \u00e9 : ::::: ------ 08002b.010203 0800:2b01.0203").split() + ["", " ", "08 : 00:2b:01:02:03", "08:00:2b:01:02:03 04"]
LETTERS = {"macaddr": "0123456789abcdefABF:-. ", "macaddr8": "0123456789abcdefABF:-. ", "inet": "0123456789abcdef.:/x ", "cidr": "0123456789abcdef.:/x ", "bool": "truefalsyno10 ", "uuid": "0123456789abcdefABCDEF-{} g", "text": "ab é'\\\t", "varchar": "ab é日", "bpchar": "ab é日 ",
           "timestamp": "0123456789-/.: +TZapmbcjJdBC", "timestamptz": "0123456789-/.: +TZapmbcjJdBC",
           "date": "0123456789-/.: +TZapmbcjJdBC", "time": "0123456789-.: +TZapmst", "interval": "0123456789-.: +PTYMDHSWdayshmonw@", "bytea": "\\x0123789abfg "}


def digits(r, n):
    return "".join(r.choice("0123456789") for _ in range(n))


def number_text(r, t):
    if t.startswith("int"):
        bits = {"int2": 16, "int4": 32, "int8": 64}[t]
        v = r.choice([r.randint(-9, 9), r.randint(-1000, 1000), r.randint(-(2 ** bits), 2 ** bits), r.randint(-(2 ** (bits // 2)), 2 ** (bits // 2))])
        if r.random() < 0.1:
            return r.choice(["", "-", "+"]) + r.choice(["0x%x", "0X%X", "0o%o"]) % abs(v)
        return str(v)
    if t in ("oid", "xid"):
        v = r.choice([r.randint(0, 9), r.randint(0, 20000), r.randint(0, 2 ** 32), r.randint(0, 2 ** 33), r.randint(-(2 ** 32), 0)])
        return r.choice(["%d", "%d", "%d", "%#x", "0%o"]) % v
    if t == "float4" and r.random() < 0.5:
        bits = r.randint(0, 0x7F7FFFFE)
        low, high = (struct.unpack(">f", struct.pack(">I", bits + i))[0] for i in (0, 1))
        if r.random() < 0.4:
            # Exactly between two floats, or so near that a double can't tell.
            s = "%.60e" % ((low + high) / 2)
            head, tail = s.split("e")
            return r.choice(["", "-"]) + head + r.choice(["", "1", "0" * 30 + "1"]) + "e" + tail
        v = r.choice([low, low, r.randint(0, 2 ** 30) * 0.5 ** r.randint(0, 30), 2.0 ** r.randint(-150, 128), 10.0 ** r.randint(-46, 39), r.randint(0, 10 ** 8) / 10 ** r.randint(0, 10)])
        return r.choice([repr, repr, lambda x: "%.*e" % (r.randint(0, 12), x), float.hex])(v)
    if t == "float8" and r.random() < 0.5:
        v = struct.unpack(">d", r.randbytes(8))[0]
        if r.random() < 0.3:
            v = r.choice([r.randint(0, 2 ** 60) * 0.5 ** r.randint(0, 60), 2.0 ** r.randint(-1074, 1023), 10.0 ** r.randint(-300, 300),
                          r.randint(0, 10 ** 16) / 10 ** r.randint(0, 20)])
        return r.choice([repr, repr, lambda x: "%.*e" % (r.randint(0, 25), x), float.hex])(v)
    if t == "numeric" and r.random() < 0.3:
        # Digits that make long division guess wrong and carries run far.
        s = "".join(r.choice(["0000", "9999", "9999", "0001", "5000", "4999", "9998", digits(r, 4)]) for _ in range(r.randint(1, 30)))
        i = r.randint(0, len(s))
        return r.choice(["", "-"]) + r.choice([s, s[:i] + "." + s[i:]])
    size = r.choice([1, 3, 8, 16, 20, 40] + ([300] if t == "numeric" else []))
    s = r.choice(["", "", "-", "+"]) + digits(r, r.randint(1, size))
    if r.random() < 0.6:
        s += "." + digits(r, r.randint(0, size))
    if r.random() < 0.2:
        s += r.choice("eE") + r.choice(["", "-", "+"]) + str(r.randint(0, r.choice([5, 30, 330] if t == "float8" else [5, 30, 50] if t == "float4" else [5, 30, 300])))
    return s


def time_text(r):
    y = r.choice([r.randint(1900, 2100), r.randint(1, 9999), r.randint(0, 99), r.randint(1, 300000)])
    m, d = r.randint(1, 13 if r.random() < 0.1 else 12), r.randint(1, 31)
    name = "jan feb mar apr may jun jul aug sep oct nov dec x".split()[m - 1]
    date = r.choice(["%04d-%02d-%02d" % (y, m, d)] * 4 + ["%d/%d/%d" % (m, d, y), "%d/%d/%d" % (d, m, y), "%d %s %d" % (d, name, y), "%s %d %d" % (name, d, y),
                    "%s %d, %d" % (name.title(), d, y), "%d-%s-%d" % (d, name, y), "%d-%s-%d" % (y, name, d), "%04d%02d%02d" % (y, m, d),
                    "%d.%d.%d" % (d, m, y), "%d %03d" % (y, r.randint(0, 370)), "%d.%03d" % (y, r.randint(0, 370)), "J%d" % r.randint(0, 3000000),
                    "%02d%02d%02d" % (y % 100, m, d), "%d %s" % (d, name), "%04d-%02d" % (y, m)])
    h, mi, s = r.randint(0, 24), r.randint(0, 61 if r.random() < 0.05 else 59), r.randint(0, 60)
    frac = r.choice(["", "." + digits(r, r.randint(0, 9))])
    clock = r.choice(["", "%02d:%02d" % (h, mi), "%02d:%02d:%02d%s" % (h, mi, s, frac), "%d:%d:%d" % (h, mi, s), "%02d%02d%02d%s" % (h, mi, s, frac),
                      "%02d%02d" % (h, mi), "%02d:%02d.%d" % (h, mi, s), "%d:%02d %s" % (r.randint(0, 13), mi, r.choice(["am", "pm", "AM", "PM"]))])
    zone = r.choice(["", "", "", "Z", "+%02d" % r.randint(0, 16), "-%02d:%02d" % (r.randint(0, 15), r.randint(0, 60)), "+%02d%02d" % (r.randint(0, 15), r.randint(0, 59)),
                     "-%d:%02d:%02d" % (r.randint(0, 15), r.randint(0, 59), r.randint(0, 60)), " EST", " pdt", " GMT", " utc+%d" % r.randint(0, 9), " EST5EDT4,M3.2.0,M11.1.0",
                     " abc%ddef" % r.randint(0, 12), " AAA", " BBB", " YYY"])
    parts = [date, r.choice([" ", " ", " ", "T", "  ", ","]), clock, zone]
    text = "".join(parts)
    if r.random() < 0.1:
        text = clock + " " + date + zone
    if r.random() < 0.15:
        text += r.choice([" BC", " AD", " bc"])
    if r.random() < 0.05:
        text = r.choice(["Mon ", "friday ", "on ", "at "]) + text
    return text


UNITS = ("us usec microsecond microseconds ms msecs millisecond milliseconds s sec secs second seconds m min mins minute minutes h hr hrs hour hours d day days w week weeks mon mons month "
         "months y yr yrs year years dec decs decade decades c cent century centuries mil mils millennium millennia").split()


def interval_text(r):
    def num():
        s = str(r.choice([r.randint(0, 9), r.randint(0, 100), r.randint(0, 40000), r.randint(0, 2 ** 31), r.randint(0, 2 ** 63)] if r.random() < 0.2 else [r.randint(0, 9), r.randint(0, 100)]))
        return r.choice(["", "", "", "-", "+"]) + s + (r.choice(["", "." + digits(r, r.randint(0, 10))]) if r.random() < 0.4 else "")
    kind = r.random()
    if kind < 0.15:
        some = lambda units: "".join(num().replace("+", "") + u for u in units if r.random() < 0.6)
        clock = some("HMS")
        return "P" + some("YMWD") + ("T" + clock if clock else "")
    if kind < 0.2:
        return "P%04d-%02d-%02d" % (r.randint(0, 99), r.randint(0, 14), r.randint(0, 40)) + r.choice(["", "T%02d:%02d:%02d" % (r.randint(0, 99), r.randint(0, 99), r.randint(0, 99)), "T%06d" % r.randint(0, 999999)])
    parts = [num() + r.choice(["", " ", " "]) + r.choice(UNITS) for _ in range(r.choice([0, 1, 1, 2, 3, 4]))]
    if r.random() < 0.1:
        parts.insert(0, "%s%d-%d" % (r.choice(["", "-"]), r.randint(0, 200), r.randint(0, 13)))
    if r.random() < 0.4:
        s = r.randint(0, 60)
        parts.append(r.choice(["", "", "-", "+"]) + r.choice(["%d:%02d" % (r.randint(0, 30), r.randint(0, 60)), "%d:%02d:%02d" % (r.randint(0, 3000), r.randint(0, 60), s),
                                                             "%d:%02d:%02d.%s" % (r.randint(0, 30), r.randint(0, 59), s, digits(r, r.randint(0, 9))), "%d:%02d.%s" % (r.randint(0, 59), s, digits(r, 3)), num()]))
    if r.random() < 0.1:
        parts.append("ago")
    if r.random() < 0.05:
        parts.append(r.choice(UNITS + ["infinity", "at", "on"]))
    return " ".join(parts)


def net_text(r, t):
    """Few different bytes, so that two of them are often in each other's network."""
    v6 = r.random() < 0.5
    size = 16 if v6 else 4
    b = bytes(r.choice([0, 0, 0, 1, 1, 255, r.randint(0, 255)]) for _ in range(size))
    bits = r.choice([8 * size, 8 * size, r.randint(0, 8 * size), 8 * r.randint(0, size)])
    if t == "cidr" and r.random() < 0.95:
        b = (int.from_bytes(b, "big") >> (8 * size - bits) << (8 * size - bits)).to_bytes(size, "big")
    if not v6:
        s = ".".join(map(str, b))
        if r.random() < 0.15:
            s = ".".join(s.split(".")[:r.randint(1, 4)])
        elif t == "cidr" and r.random() < 0.05:
            s = "0x" + b.hex()[:r.randint(1, 8)]
    else:
        s = r.choice([lambda: str(ipaddress.ip_address(b)), lambda: ":".join(b[i:i + 2].hex() for i in range(0, 16, 2)), lambda: ":".join("%x" % (b[i] * 256 + b[i + 1]) for i in range(0, 12, 2)) + ":" + ".".join(map(str, b[12:]))])()
    return s + ("/%d" % bits if bits != 8 * size or r.random() < 0.2 else "")


def odd_mac(s):
    """Whether it isn't in one of the forms that Postgres's docs name."""
    s = unesc(s).strip().lower()
    x = "[0-9a-f]"
    return not (len(set(re.findall("[:.-]", s))) <= 1 and re.fullmatch("(%s{2}[:.-]?){5}(%s{2}[:.-]?%s{2}[:.-]?)?%s{2}" % (x, x, x, x), s) or re.fullmatch("%s{1,2}([:-])%s{1,2}(\\1%s{1,2}){4}" % (x, x, x), s))


def mac_text(r, t):
    b = bytes(r.choice([0, 0, 1, 255, r.randint(0, 255)]) for _ in range(8 if t == "macaddr8" and r.random() < 0.7 else 6))
    if len(b) == 8 and r.random() < 0.5:
        b = b[:3] + b"\xff\xfe" + b[5:]
    h = b.hex()
    if len(b) == 6 and t == "macaddr" and r.random() < 0.2:
        return r.choice(":-").join("%x" % x for x in b)
    size = r.choice([2, 2, 2, 4, 6, 8, 16])
    return r.choice(":-" if size == 2 and t == "macaddr" else ":-." if t == "macaddr8" else ":-" if size == 6 else ".-").join(h[i:i + size] for i in range(0, len(h), size))


def value_text(r, t, clean=False):
    """A text for the type; `clean` ones are mostly valid."""
    if r.random() < (0.05 if clean else 0.2):
        s = r.choice(EDGES[t]) if t in EDGES else ""
    elif t in NUMBERS or t in ("oid", "xid"):
        s = number_text(r, t)
        if t == "numeric" and r.random() < 0.01:
            s = digits(r, r.randint(1, 3000)) + "." + digits(r, r.randint(0, 3000))
    elif t in ("timestamp", "timestamptz"):
        s = time_text(r)
    elif t == "date":
        s = time_text(r) if r.random() < 0.4 else r.choice(["%04d-%02d-%02d" % (r.choice([r.randint(1900, 2100), r.randint(1, 5881580)]), r.randint(1, 12), r.randint(1, 28)), "J%d" % r.randint(0, 2 ** 31)]) + r.choice(["", "", " BC"])
    elif t == "time":
        s = time_text(r) if r.random() < 0.3 else r.choice(["%02d:%02d:%02d.%s" % (r.randint(0, 23), r.randint(0, 59), r.randint(0, 60), digits(r, r.randint(0, 8))), time_text(r).split(" ")[-1]])
    elif t == "interval":
        s = interval_text(r)
    elif t in NETS:
        s = net_text(r, t)
    elif t in MACS:
        s = mac_text(r, t)
    elif t == "bytea" and r.random() < 0.7:
        b = r.randbytes(r.randint(0, 9))
        s = "\\x" + b.hex() if r.random() < 0.6 else "".join(r.choice(["\\%03o" % x, "\\%03o" % x, "\\\\", "a", "\u00e9"]) for x in b)
    elif t == "uuid":
        s = "%032x" % r.getrandbits(128)
        s = "-".join([s[:8], s[8:12], s[12:16], s[16:20], s[20:]])
    elif t == "bool":
        s = r.choice(["true", "false"])
    elif t == "char" and r.random() < 0.6:
        s = r.choice(["\\%03o" % r.randint(0, 511), chr(r.randint(1, 127)), ""])
    elif t == "name" and r.random() < 0.3:
        s = "".join(r.choice("aé日😀") for _ in range(r.randint(15, 70)))
    elif t == "bpchar" and r.random() < 0.6:
        # Few letters, so that many differ only in their spaces.
        s = "".join(r.choice("ab \t") for _ in range(r.randint(0, 2))) + " " * r.choice([0, 0, 1, 2, 5])
    else:
        s = "".join(r.choice("aAbB z0é日😀\x01~") for _ in range(r.randint(0, 12)))
    if not clean and r.random() < 0.25:
        letters = LETTERS.get(t, "0123456789.-+eExXob_ naif")
        for _ in range(r.randint(1, 3)):
            i = r.randint(0, len(s))
            s = r.choice([s[:i] + r.choice(letters) + s[i:], s[:i] + s[i + 1:], s[:i] + r.choice(letters) + s[i + 1:]])
    if not clean and (t not in NETS or r.random() < 0.1):
        s = r.choice(SPACES) + s + r.choice(SPACES)
    return s


# Postgres's bits for what an interval keeps, as in `interval day to second`.
PARTS = {4: "year", 2: "month", 8: "day", 1024: "hour", 2048: "minute", 4096: "second", 6: "year to month", 1032: "day to hour", 3080: "day to minute", 7176: "day to second",
         3072: "hour to minute", 7168: "hour to second", 6144: "minute to second", 0x7FFF: ""}
FIELDS = list(PARTS)


def typmod(r, t):
    if r.random() < 0.5:
        return -1
    if t == "numeric":
        p = r.choice([1, 2, 5, 10, 38, 1000])
        return ((p << 16) | (r.choice([0, 1, 2, p, -2, min(p + 3, 1000), -5]) & 0x7FF)) + 4
    if t in ("varchar", "bpchar"):
        return r.choice([1, 2, 5, 10]) + 4
    if t in ("timestamp", "timestamptz", "time"):
        return r.randint(0, 6)
    if t == "interval":
        fields, precision = r.choice(FIELDS), r.choice([0xFFFF, 0xFFFF, r.randint(0, 6)])
        if fields != 0x7FFF and not fields & 4096:
            precision = 0xFFFF
        return -1 if (fields, precision) == (0x7FFF, 0xFFFF) else fields << 16 | precision
    return -1


def binary(r, t):
    size = dict(bool=1, int2=2, int4=4, int8=8, float8=8, timestamp=8, timestamptz=8, uuid=16, float4=4, oid=4, xid=4, char=1, date=4, time=8, interval=16).get(t)
    if size:
        if t == "date" and r.random() < 0.7:
            b = struct.pack(">i", r.choice([r.randint(-2451545 - 3, -2451545 + 3), r.randint(2145031949 - 3, 2145031949 + 3), 2 ** 31 - 1, -(2 ** 31), r.randint(-10 ** 6, 10 ** 6)]))
        elif t == "time" and r.random() < 0.7:
            b = struct.pack(">q", r.choice([r.randint(-3, 3), 86400000000 + r.randint(-3, 3), r.randint(0, 86400000000)]))
        elif t == "interval" and r.random() < 0.7:
            b = struct.pack(">qii", r.choice([2 ** 63 - 1, -(2 ** 63), r.randint(-10 ** 13, 10 ** 13), 0]), r.choice([2 ** 31 - 1, -(2 ** 31), r.randint(-99, 99), 0]), r.choice([2 ** 31 - 1, -(2 ** 31), r.randint(-99, 99), 0]))
        elif t.startswith("timestamp") and r.random() < 0.7:
            b = struct.pack(">q", r.choice([r.randint(-211813488000000000 - 5, -211813488000000000 + 5), r.randint(9223371331200000000 - 5, 9223371331200000000 + 5),
                                            2 ** 63 - 1, -(2 ** 63), r.randint(-(10 ** 17), 10 ** 17)]))
        else:
            b = r.randbytes(size)
        return b if r.random() < 0.9 else r.randbytes(r.randint(0, 20))
    if t in NETS:
        v6 = r.random() < 0.5
        b = bytes([r.choice([2, 3, 3, 0, 4]) if r.random() < 0.1 else 2 + v6, r.randint(0, 255) if r.random() < 0.1 else r.randint(0, 128 if v6 else 32), r.choice([0, 1, 1, 7]), r.randint(0, 20) if r.random() < 0.1 else 16 if v6 else 4])
        b += bytes(r.choice([0, 0, 0, 1, 255]) for _ in range(16 if v6 else 4)) if t == "inet" or r.random() < 0.5 else bytes(16 if v6 else 4)
        return b if r.random() < 0.9 else b[:r.randint(0, len(b))] + r.randbytes(r.randint(0, 2))
    if t in MACS:
        return r.randbytes(r.choice([5, 6, 6, 6, 7, 8, 8, 8, 9, 0]))
    if t == "numeric":
        n = r.randint(0, 6)
        sign = r.choice([0, 0, 0, 0x4000, 0x4000, 0xC000, 0xD000, 0xF000, 0x1000])
        b = struct.pack(">HhHH", n, r.choice([0, 1, -1, 3, -5, 32767, -32768, r.randint(-4100, 4100)]), sign, r.choice([0, 2, 8, 16383, 16384, r.randint(0, 40)]))
        b += b"".join(struct.pack(">H", r.choice([0, 0, 1, 9999, 1200, r.randint(0, 9999), r.randint(0, 9999)] + ([10000] if r.random() < 0.1 else []))) for _ in range(n))
        return b if r.random() < 0.9 else b[:r.randint(0, len(b))] + r.randbytes(r.randint(0, 3))
    if r.random() < 0.5:
        return value_text(r, "name" if t == "name" else "text", True).encode()
    return bytes(r.choice(b"a\x00\x7f\x80\xbf\xc0\xc3\xa9\xe2\x82\xac\xed\xa0\xf0\x9f\x98\x80\xf4\x90\xff") for _ in range(r.randint(0, 6)))


def make(seed, count):
    r = random.Random(seed)
    out = []
    # Stock makes text of half a character, or of a zero byte, when it casts "char" to bpchar. We never do.
    broken = lambda a: a[:3] == ("cast", "char", "bpchar") and (not a[5] or a[5][0] == "\\" or not "\x01" <= a[5][0] < "\x80")
    ask = lambda *a: broken(a) or out.append("\t".join([a[0]] + [esc(str(x)) for x in a[1:]]))
    for z in ZONES + ["LMT0:53:28", "GMT", "utc", "zulu-1", "foo", "", " UTC", "foo5", "FOO200", "168", "-168", "167.9", "1e1", "0x10", " 7", "nan", "inf", "-13:30", "<+03>-3", "<abc", "<a>3<b>",
                      "a3b,M13.1.1,M1.1.1", "a3b,M3.1.1", "a3b,J366,1", "a3b;1,2", "a3b2,1/3:30,2/-5", "a3b,0,0", "A" * 256, "Etc/GMT+12", "etc/gmt-14", "Etc/GMT+13", "Etc/UTC", "é5", "UTC0", "x-3:20:10"]:
        ask("zone", z)
    for t in TYPES:
        ask("zone", "UTC")
        for e in EDGES.get(t, []):
            ask("in", t, -1, e)
            for to in TYPES:
                if to != t and r.random() < 0.3:
                    ask("cast", t, to, typmod(r, to), 1, e)
    for t in ("timestamp", "timestamptz", "date", "time"):
        for order in ("DMY", "YMD", "MDY"):
            ask("order", order)
            for z in ZONES[1:5]:
                ask("zone", z)
                for e in EDGES[t]:
                    ask("in", t, -1, e)
    for a in NUMBERS:
        for b in NUMBERS:
            for x in EDGES[a] if len(EDGES[a]) < 20 else r.sample(EDGES[a], 20):
                y = r.choice(EDGES[b])
                for op in "+-*/%":
                    ask("op", op, a, b, x, y)
                ask("cmp", a, b, x, y)
    for t in TYPES:
        for to in TYPES:
            ask("context", t, to)
        if t == "interval":
            for fields in FIELDS:
                for precision in [0xFFFF, 0, 3, 6, 7] if fields & 4096 else [0xFFFF]:
                    ask("mod", t, fields, precision)
            continue
        for args in [(3,), (0,), (-1,), (5, 2), (5, -2), (1001,), (1000, 1001), (6,), (7,), (1, 2, 3), (10485760,), (10485761,), (5, 5000)]:
            ask("mod", t, *args)
    for _ in range(count):
        if r.random() < 0.002:
            ask("zone", r.choice(ZONES))
            ask("order", r.choice(["MDY", "MDY", "DMY", "YMD"]))
        t = r.choice(TYPES + ["numeric", "float8", "timestamp", "timestamptz"])
        kind = r.random()
        if kind < 0.45:
            ask("in", t, typmod(r, t), value_text(r, t))
        elif kind < 0.55:
            ask("bin", t, -1, binary(r, t).hex())
        elif kind < 0.68:
            to = r.choice(TYPES)
            stores = (to in TEXTS + ("name",) or t in NUMBERS and to in NUMBERS or (t, to) in TIMES or t[:9] == to[:9] == "timestamp" or t in ("int2", "int4", "int8") and to == "oid"
                      or t == "oid" and to in ("int4", "int8") or t in TEXTS and to == "char" or t in NETS and to in NETS or t in MACS and to in MACS)
            ask("cast", t, to, typmod(r, to), 0 if stores and r.random() < 0.5 else 1, value_text(r, t if r.random() < 0.7 or t not in TEXTS else to, True))
        elif kind < 0.85:
            a, b = (r.choice(NUMBERS), r.choice(NUMBERS)) if r.random() < 0.95 else (r.choice(PLAIN), r.choice(PLAIN))
            ask("op", r.choice("+-*/%"), a, b, value_text(r, a, True), value_text(r, b, True))
        elif kind < 0.87:
            t = "int4" if t in ("interval", "time") else t
            ask("neg", t, value_text(r, t, True))
        elif kind < 0.95:
            a = t
            if a == "xid":
                a = "oid"
            b = r.choice(NUMBERS) if a in NUMBERS else r.choice(["name", "text"]) if a in ("name", "text") else r.choice(NETS) if a in NETS else a
            x = value_text(r, a, True)
            ask("cmp", a, b, x, x if r.random() < 0.2 else value_text(r, b, True))
        else:
            how = r.choice(["count", "sum", "avg", "min", "max", "bool_and", "bool_or", "bit_and", "bit_or", "bit_xor", "any_value"] + ["var_pop", "var_samp", "stddev_pop", "stddev_samp"] * 2)
            if how in ("bool_and", "bool_or") and r.random() < 0.8:
                t = "bool"
            if how.startswith("bit") and r.random() < 0.8:
                t = r.choice(["int2", "int4", "int8"])
            if how.startswith(("var", "std")) and r.random() < 0.8:
                t = r.choice(["int2", "int4", "int8", "numeric", "numeric", "numeric", "float4", "float8"])
            if t in ("name", "char") and how in ("min", "max"):
                t = "text"  # as the binder casts it
            if t == "cidr" and how in ("min", "max"):
                t = "inet"
            if t in MACS and how in ("min", "max"):
                how = "any_value"
            if t == "time" and how in ("sum", "avg"):
                t = "interval"
            values = [value_text(r, t, True) if r.random() < 0.9 else "<null>" for _ in range(r.randint(0, 6))]
            ask("agg", how, t, *values)
    return out


def spelled(seconds, zone=""):
    """A time since 1970 as text, also far from the years Python knows."""
    turns, rest = divmod(seconds, 146097 * 86400)
    t = datetime(1970, 1, 1) + timedelta(seconds=rest)
    return "%04d%s%s" % (t.year + 400 * turns, t.strftime("-%m-%d %H:%M:%S"), zone)


def zones(seed, count):
    import pathlib
    import re
    from zone_tables import read as history
    r = random.Random(seed)
    root = pathlib.Path("/usr/share/zoneinfo")
    files = {p.relative_to(root).as_posix(): p for p in root.rglob("*") if p.is_file()}
    names = sorted(n for n, p in files.items() if p.read_bytes()[:4] == b"TZif" and n not in ("localtime", "posixrules"))
    known = [w.split()[0] for w in pathlib.Path("/usr/share/postgresql/19/timezonesets/Default").read_text(encoding="utf-8").splitlines() if re.match(r"\s*[A-Z]", w)]
    out = []
    ask = lambda *a: out.append("\t".join(str(x) for x in a))
    for name in names:
        when, _, _, words, _ = history(files[name])
        words = [w.decode() for w in words.split(b"\0") if w and w.isalpha()]
        ask("zone", r.choice([name, name, name.lower(), name.upper()]))
        near = [r.choice(when) for _ in range(count // 2)] if when else []
        near += [r.randint(-(10**10), 10**10) for _ in range(count - len(near))]
        for t in near:
            if r.random() < 0.3:
                # Near one of the changes that the rule for later years makes.
                t = r.randint(2027, 2600) * 31556952 - 1970 * 31556952 + r.randint(0, 31556952)
            for u in (t - 1, t, t + r.randint(-9000, 9000)):
                ask("in", "timestamptz", -1, spelled(u, "+00"))
            local = t + r.choice([-18000, -14400, 3600, 7200, r.randint(-50400, 50400)])
            for u in (local - r.randint(0, 7200), local, local + r.randint(0, 7200)):
                ask("in", "timestamptz", -1, spelled(u))
            word = r.choice(words) if words and r.random() < 0.6 else r.choice(known)
            other = r.choice(names)
            ask("in", "timestamptz", -1, spelled(local, " " + r.choice([word, word.lower()])))
            ask("in", "timestamptz", -1, spelled(local, " " + r.choice([other, other.lower(), other + "x"])))
            kind = r.random()
            if kind < 0.1:
                ask("in", "time", -1, spelled(local)[-8:] + " " + r.choice([word, other]))
            elif kind < 0.2:
                ask("in", r.choice(["date", "timestamp", "time"]), -1, spelled(local, " " + r.choice([word, other])))
            elif kind < 0.3:
                ask("cast", *r.choice([("timestamp", "timestamptz"), ("date", "timestamptz")]), -1, 1, spelled(local))
            elif kind < 0.4:
                ask("cast", "timestamptz", r.choice(["timestamp", "date", "time"]), -1, 1, spelled(t, "+00"))
    return out


# ---- stock's answers ----

INPUT = dict(bool="boolin(%s)", int2="int2in(%s)", int4="int4in(%s)", int8="int8in(%s)", float8="float8in(%s)", numeric="numeric_in(%s,0,%d)",
             text="textin(%s)", varchar="varcharin(%s,0,%d)", bpchar="bpcharin(%s,0,%d)", timestamp="timestamp_in(%s,0,%d)", timestamptz="timestamptz_in(%s,0,%d)", uuid="uuid_in(%s)",
             float4="float4in(%s)", oid="oidin(%s)", name="namein(%s)", char="charin(%s)", xid="xidin(%s)", date="date_in(%s)", time="time_in(%s,0,%d)",
             interval="interval_in(%s,0,%d)", bytea="byteain(%s)", inet="inet_in(%s)", cidr="cidr_in(%s)", macaddr="macaddr_in(%s)", macaddr8="macaddr8_in(%s)")
SEND = dict(bool="boolsend", int2="int2send", int4="int4send", int8="int8send", float8="float8send", numeric="numeric_send", text="textsend",
            varchar="varcharsend", bpchar="bpcharsend", timestamp="timestamp_send", timestamptz="timestamptz_send", uuid="uuid_send", float4="float4send", oid="oidsend", name="namesend",
            char="charsend", xid="xidsend", date="date_send", time="time_send", interval="interval_send", bytea="byteasend", inet="inet_send", cidr="cidr_send", macaddr="macaddr_send", macaddr8="macaddr8_send")


def lit(s):
    return "'" + s.replace("'", "''") + "'"


def with_mod(t, mod):
    if mod < 0:
        return named(t)
    if t == "numeric":
        s = ((mod - 4 & 0x7FF) ^ 1024) - 1024
        return "numeric(%d,%d)" % (mod - 4 >> 16, s)
    if t == "interval":
        precision = "" if mod & 0xFFFF == 0xFFFF else "(%d)" % (mod & 0xFFFF)
        return ("interval " + PARTS[mod >> 16]).strip() + precision
    return "%s(%d)" % (t, mod - 4 if t in TEXTS else mod)


class Stock:
    def __init__(self):
        import psycopg
        self.pq = psycopg.pq
        self.conn = self.pq.PGconn.connect(b"host=127.0.0.1 user=postgres dbname=postgres client_encoding=UTF8")
        assert self.conn.status == self.pq.ConnStatus.OK, self.conn.error_message
        self.conn.notice_handler = None

    def run(self, sql, params=None, oids=None):
        r = self.conn.exec_params(sql.encode(), params or [], oids, [1] * len(params or []))
        if r.status in (self.pq.ExecStatus.TUPLES_OK, self.pq.ExecStatus.COMMAND_OK):
            return [r.get_value(0, i) for i in range(r.nfields)] if r.ntuples else []
        D = self.pq.DiagnosticField
        get = lambda f: (r.error_field(f) or b"").decode("utf8", "replace")
        if get(D.SQLSTATE) in ("42P01", "42601") and "type modifier" not in get(D.MESSAGE_PRIMARY):
            raise SystemExit("bad query %r: %s" % (sql, get(D.MESSAGE_PRIMARY)))
        msg = get(D.MESSAGE_PRIMARY).replace(" in bind parameter 1", "")
        return "err\t" + "\t".join(esc(x) for x in (get(D.SQLSTATE), msg, get(D.MESSAGE_DETAIL), get(D.MESSAGE_HINT)))

    def shown(self, expr, params=None, oids=None):
        """The value's type name, text and binary form."""
        r = self.run("select t.typname, x, x is null from (select %s) s(x), pg_type t where t.oid = pg_typeof(x)" % expr, params, oids)
        if isinstance(r, str):
            return r
        if r[2] == b"t":
            return "ok\tnull"
        t = r[0].decode()
        if t not in SEND:
            return "ok\t%s\t%s" % (t, esc(r[1].decode()))
        hexed = self.run("select encode(%s(x),'hex') from (select %s) s(x)" % (SEND[t], expr), params, oids)
        return "ok\t%s\t%s\t%s" % ("text" if t == "varchar" else t, esc(r[1].decode()), hexed[0].decode())

    def answer(self, q):
        f = [unesc(x) for x in q.split("\t")]
        k = f[0]
        if k == "now":
            return "ok"
        if k == "zone":
            r = self.run("set timezone = " + lit(f[1]))
            return r if isinstance(r, str) else "ok\t" + esc(self.run("show timezone")[0].decode())
        if k == "order":
            self.run("set datestyle = 'ISO, %s'" % f[1])
            return "ok"
        if k == "in":
            e = INPUT[f[1]]
            return self.shown(e % ((lit(f[3]), int(f[2])) if "%d" in e else lit(f[3])))
        if k == "bin":
            return self.shown("$1::" + named(f[1]), [bytes.fromhex(f[3])], [OID[f[1]]])
        if k == "context":
            r = self.run("""select case when a.oid = b.oid then 'i' else coalesce((select castcontext::text from pg_cast where castsource = a.oid and casttarget = b.oid),
                case when b.typcategory = 'S' then 'a' when a.typcategory = 'S' then 'e' end) end
                from pg_type a, pg_type b where a.oid = '%s'::regtype and b.oid = '%s'::regtype""" % (named(f[1]), named(f[2])))
            return "ok\t" + (r[0] or b"none").decode()
        if k == "cast" and f[4] == "0":
            self.run("begin")
            self.run("create temp table t (v %s)" % with_mod(f[2], int(f[3])))
            r = self.run("insert into t select %s::%s returning v, encode(%s(v),'hex')" % (lit(f[5]), named(f[1]), SEND[f[2]]))
            self.run("rollback")
            if not isinstance(r, str) and r[0] is None:
                return "ok\tnull"
            return r if isinstance(r, str) else "ok\t%s\t%s\t%s" % ("text" if f[2] == "varchar" else f[2], esc(r[0].decode()), r[1].decode())
        if k == "cast":
            return self.shown("(%s::%s)::%s" % (lit(f[5]), named(f[1]), with_mod(f[2], int(f[3]))))
        if k == "op":
            return self.shown("(%s::%s) %s (%s::%s)" % (lit(f[4]), named(f[2]), f[1], lit(f[5]), named(f[3])))
        if k == "neg":
            return self.shown("- (%s::%s)" % (lit(f[2]), named(f[1])))
        if k == "cmp":
            r = self.run("select case when a < b then -1 when a = b then 0 when a > b then 1 end from (select %s::%s, %s::%s) s(a,b)"
                         % (lit(f[3]), named(f[1]) + (' collate "C"' if f[1] == "text" else ""), lit(f[4]), named(f[2])))
            return r if isinstance(r, str) else "ok\t" + r[0].decode()
        if k == "agg":
            rows = ",".join("(%s)" % ("null" if v == "<null>" else lit(v)) for v in f[3:])
            rows = "values " + rows if rows else "select null::text where false"
            collate = ' collate "C"' if f[2] in TEXTS else ""
            return self.shown("(select %s(v::%s%s) from (%s) t(v))" % (f[1], named(f[2]), collate, rows))
        if k == "mod":
            t = f[1]
            if t in ("numeric", "varchar", "bpchar", "timestamp", "timestamptz", "time", "interval"):
                r = self.run("select %stypmodin('{%s}'::cstring[])" % (t, ",".join(x for x in f[2:] if x != "65535")))
                if isinstance(r, str):
                    return r
                return "ok\t%s\t%s" % (r[0].decode(), self.run("select format_type(%d, %s)" % (OID[t], r[0].decode()))[0].decode())
            return self.run("select null::%s(%s)" % (named(t), ",".join(f[2:]).replace("-", "")))
        raise SystemExit("bad question " + q)


def read(path):
    with open(path, encoding="utf8", newline="\n") as f:
        return f.read().split("\n")[:-1]


def write(path, lines):
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.writelines(line + "\n" for line in lines)


def compare(cases, stock, ours):
    assert len(cases) == len(stock) == len(ours), (len(cases), len(stock), len(ours))
    asked, refused, bad, reasons = Counter(), Counter(), [], set()
    zone = order = ""
    for q, s, o in zip(cases, stock, ours):
        f = q.split("\t")
        if f[0] == "zone":
            zone = f[1]
        if f[0] == "order":
            order = f[1]
        name = " ".join(f[:2]) if f[0] in ("in", "bin", "neg", "cmp") else f[0] if f[0] != "cast" else "cast " + f[1]
        asked[name] += 1
        if o.startswith("err\t0A000\t") and "not supported yet" in o:
            refused[name] += 1
            reasons.add(o.split("\t")[2][:80])
        elif s != o and not any(s.startswith(x) and o.startswith(x) for x in ("ok\tfloat8\tNaN\t", "ok\tfloat4\tNaN\t")):
            # Which of several mistakes in a `time` is told first.
            if s.startswith("err\t220") and o.startswith("err\t220") and "\ttime\t" in q:
                continue
            # Stock can't read the abbreviation of Guam, because it isn't all in upper case.
            if q.lower().endswith(" chst") and s.startswith("err\t22007") and o.startswith("ok"):
                continue
            # Stock lets an `inet` that leaves out bytes end in a dot: 10./8.
            if f[1] in NETS and "./" in q and s.startswith("ok") and o.startswith("err\t22P02"):
                continue
            # Stock reads `macaddr` with C's sscanf, which takes signs, 0x, spaces and missing digits, and doesn't look at what's
            # behind the last byte of a `macaddr8`.
            if not s.startswith("err\t22P02") and o.startswith("err\t22P02") and any(odd_mac(x) for x in f[2:] if x and x not in TYPES) and any(x in MACS for x in f[1:4]):
                continue
            # A long value is cut short in our messages.
            if s.startswith("err\t22") and '..." ' in o and len(s) > len(o) > 200 and s.startswith(o[:o.index('..." ')]) and s.endswith(o[o.index('..." ') + 3:]):
                continue
            # Where long answers part.
            at = max(0, next((i for i, (x, y) in enumerate(zip(s, o)) if x != y), min(len(s), len(o))) - 200)
            bad.append("%s\n  zone  %s %s\n  stock %s\n  ours  %s" % (q[:300], zone, order, s[at:at + 400], o[at:at + 400]))
    for b in bad[:60]:
        print(b)
    print("compared %d: %s" % (len(cases), ", ".join("%s %d" % x for x in sorted(asked.items()))))
    print("refused as unsupported: %s" % (dict(refused) or "none"))
    print("  such as: %s" % "; ".join(sorted(reasons)[:20]))
    print("differences: %d" % len(bad))
    return len(bad)


def sample(count, cases, stock, ours):
    taken, session, told = Counter(), {}, {}
    out = []
    for q, s, o in zip(cases, stock, ours):
        f = q.split("\t")
        if f[0] in ("now", "zone", "order") and s.startswith("ok"):
            session[f[0]] = (q, s)
        a = s.split("\t")
        types = f[1:3] if f[0] in ("cast", "cmp", "agg", "context") else f[1:4] if f[0] == "op" else f[1:2] if f[0] not in ("zone", "order") else []
        sort = (f[0], *types, a[1] if a[0] == "err" else "")
        # Leaves out what Marrow refuses on purpose, and NaNs, whose spare bits differ.
        if f[0] == "now" or s != o or len(q) + len(s) > 400 or taken[sort] >= count:
            continue
        taken[sort] += 1
        for k in session:
            if told.get(k) != session[k] and f[0] != k:
                out += session[k]
                told[k] = session[k]
        if f[0] in session:
            told[f[0]] = session[f[0]]
        out += (q, s)
    sys.stdout.reconfigure(encoding="utf8", newline="\n")
    sys.stdout.writelines(line + "\n" for line in out)


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "make":
        write(args[2], make(int(args[0]), int(args[1])))
    elif cmd == "zones":
        write(args[2], zones(int(args[0]), int(args[1])))
    elif cmd == "ask":
        stock = Stock()
        now = stock.run("select (extract(epoch from now()) * 1000000)::int8 - 946684800000000")[0].decode()
        cases = ["now\t" + now] + [c for c in read(args[0]) if not c.startswith("now\t")]
        write(args[0], cases)
        write(args[1], [stock.answer(c) for c in cases])
    elif cmd == "compare":
        sys.exit(1 if compare(*map(read, args)) else 0)
    elif cmd == "sample":
        sample(int(args[0]), *map(read, args[1:]))


if __name__ == "__main__":
    main()
