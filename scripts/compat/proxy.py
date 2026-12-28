"""Stands between a program and a server, passes everything on and writes down each statement with its answer.

proxy.py LISTEN_PORT SERVER_PORT LOG STEP_FILE

LOG gets one line of JSON for each statement. STEP_FILE holds the name of the step that the program is on.
"""
import datetime as dt
import json
import socket
import struct
import sys
import threading

listen, server, log_name, step_name = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
log_lock = threading.Lock()
MOST_ROWS = 300


def step():
    try:
        with open(step_name, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def text(raw):
    return raw.decode("utf-8", "replace")


def value(raw, binary, oid):
    if raw is None:
        return None
    if not binary:
        return text(raw)
    numbers = {16: "?", 21: "!h", 23: "!i", 20: "!q", 26: "!I", 700: "!f", 701: "!d"}
    if oid in numbers and len(raw) == struct.calcsize(numbers[oid]):
        return str(struct.unpack(numbers[oid], raw)[0])
    if oid in (18, 19, 25, 1043, 1042, 114, 705):
        return text(raw)
    if oid in (22, 30, 1000, 1002, 1003, 1005, 1007, 1009, 1014, 1015, 1016, 1021, 1022, 1028):
        many, _, inner = struct.unpack("!iiI", raw[:12])
        r, parts = Reader(raw[12 + 8 * many :]), []
        while many and r.at < len(r.raw):
            parts.append("NULL" if (one := value(r.field(), True, inner)) is None else one)
        return "{" + ",".join(parts) + "}"
    if oid == 0:
        try:
            shown = raw.decode("utf-8")
            if shown.isprintable():
                return shown
        except UnicodeDecodeError:
            pass
    return "\\x" + raw.hex()


class Reader:
    def __init__(self, raw):
        self.raw, self.at = raw, 0

    def take(self, n):
        self.at += n
        return self.raw[self.at - n : self.at]

    def number(self, form):
        return struct.unpack("!" + form, self.take(struct.calcsize("!" + form)))[0]

    def word(self):
        end = self.raw.index(0, self.at)
        found = text(self.raw[self.at : end])
        self.at = end + 1
        return found

    def field(self):
        n = self.number("i")
        return None if n < 0 else self.take(n)


class Talk:
    """What one connection has asked and not yet been answered."""

    count = 0

    def __init__(self):
        with log_lock:
            Talk.count += 1
            self.number = Talk.count
        self.lock = threading.Lock()
        self.waiting = []
        self.statements = {}
        self.portals = {}
        self.columns = {}
        self.greeting = b""
        self.asked = b""
        self.answered = b""
        self.said_hello = False
        self.one_byte = 0

    # From the program.

    def ask(self, more):
        self.asked += more
        while True:
            if not self.said_hello:
                if len(self.asked) < 8:
                    return
                size, code = struct.unpack("!ii", self.asked[:8])
                if len(self.asked) < size:
                    return
                self.asked = self.asked[size:]
                if code in (80877103, 80877104):
                    self.one_byte += 1
                elif code == 80877102:
                    note(self.number, how="cancel")
                    self.said_hello = True
                else:
                    self.said_hello = True
                continue
            if len(self.asked) < 5:
                return
            size = struct.unpack("!i", self.asked[1:5])[0] + 1
            if len(self.asked) < size:
                return
            kind, body, self.asked = chr(self.asked[0]), self.asked[5:size], self.asked[size:]
            with self.lock:
                self.asks(kind, Reader(body))

    def asks(self, kind, r):
        if kind == "Q":
            self.waiting.append({"kind": "Q", "how": "simple", "sql": r.word(), "results": [], "at": dt.datetime.now()})
        elif kind == "P":
            name, sql = r.word(), r.word()
            types = [r.number("I") for _ in range(r.number("h"))]
            one = {"kind": "P", "how": "parse", "name": name, "sql": sql, "types": types}
            self.statements[name] = one
            self.waiting.append(one)
        elif kind == "B":
            portal, name = r.word(), r.word()
            forms = [r.number("h") for _ in range(r.number("h"))]
            raw = [r.field() for _ in range(r.number("h"))]
            back = [r.number("h") for _ in range(r.number("h"))]
            made = self.statements.get(name, {"sql": "?", "types": []})
            types = made["types"] + [0] * (len(raw) - len(made["types"]))
            form = lambda i: bool(forms and forms[i if len(forms) > 1 else 0])
            params = [value(v, form(i), types[i]) for i, v in enumerate(raw)]
            one = {"kind": "B", "how": "bind", "sql": made["sql"], "name": name, "params": params, "back": back}
            self.portals[portal] = one
            self.waiting.append(one)
        elif kind == "D":
            what, name = chr(r.take(1)[0]), r.word()
            made = (self.statements if what == "S" else self.portals).get(name, {})
            self.waiting.append({"kind": "D", "how": "describe", "sql": made.get("sql", "?"), "of": made})
        elif kind == "E":
            made = self.portals.get(r.word(), {"sql": "?"})
            self.waiting.append({"kind": "E", "how": "prepared", "sql": made["sql"], "params": made.get("params"), "of": made, "results": []})
        elif kind == "C":
            self.waiting.append({"kind": "C", "how": "close", "sql": ""})
        elif kind == "S":
            self.waiting.append({"kind": "S", "how": "sync", "sql": ""})
        elif kind == "F":
            self.waiting.append({"kind": "F", "how": "function call", "sql": ""})

    # From the server.

    def answer(self, more):
        self.answered += more
        while self.answered:
            if self.one_byte:
                self.one_byte -= 1
                if self.answered[0:1] not in (b"N", b"S", b"G"):
                    self.one_byte = 0
                    continue
                self.answered = self.answered[1:]
                continue
            if len(self.answered) < 5:
                return
            size = struct.unpack("!i", self.answered[1:5])[0] + 1
            if len(self.answered) < size:
                return
            kind, body, self.answered = chr(self.answered[0]), self.answered[5:size], self.answered[size:]
            with self.lock:
                self.answers(kind, Reader(body))

    def answers(self, kind, r):
        first = self.waiting[0] if self.waiting else None
        if kind == "E":
            error = {}
            while r.at < len(r.raw) and r.raw[r.at]:
                key = chr(r.take(1)[0])
                error[key] = r.word()
            short = {k: error[k] for k in "CMDHP" if k in error}
            if first is None:
                note(self.number, how="login", error=short)
                return
            self.write(first, short)
            if first["kind"] == "Q":
                first["written"] = True
                return
            while self.waiting and self.waiting[0]["kind"] != "S":
                self.waiting.pop(0)
        elif kind == "Z":
            if first and first["kind"] in "QS":
                self.waiting.pop(0)
                if first["kind"] == "Q" and not first.get("written"):
                    self.write(first, None)
        elif first is None:
            return
        elif kind == "1" and first["kind"] == "P" or kind == "2" and first["kind"] == "B" or kind == "3":
            self.waiting.pop(0)
        elif kind == "t" and first["kind"] == "D":
            first["of"]["types"] = [r.number("I") for _ in range(r.number("h"))]
        elif kind in "Tn":
            if kind == "T":
                columns = []
                for _ in range(r.number("h")):
                    name = r.word()
                    r.take(6)
                    oid = r.number("I")
                    r.take(6)
                    columns.append([name, oid, r.number("h")])
                if first["kind"] == "D":
                    self.columns[first["sql"]] = columns
                else:
                    first["now"] = {"columns": columns, "rows": [], "count": 0}
            if first["kind"] == "D":
                self.waiting.pop(0)
        elif kind == "D":
            now = first.setdefault("now", {"columns": self.columns.get(first["sql"], []), "rows": [], "count": 0})
            now["count"] += 1
            if len(now["rows"]) < MOST_ROWS:
                back = first.get("of", {}).get("back", [])
                row = []
                for i in range(r.number("h")):
                    column = now["columns"][i] if i < len(now["columns"]) else ["?", 0, 0]
                    binary = bool(back[i if len(back) > 1 else 0]) if back else first["kind"] == "Q" and column[2] == 1
                    row.append(value(r.field(), binary, column[1]))
                now["rows"].append(row)
        elif kind in "CIs":
            done = first.pop("now", None)
            if done is None:
                done = {"columns": self.columns.get(first["sql"], []) if first["kind"] == "E" else [], "rows": [], "count": 0}
            done["tag"] = r.word() if kind == "C" else ("" if kind == "I" else "PART")
            if "results" in first:
                first["results"].append(done)
            if first["kind"] == "E":
                self.waiting.pop(0)
                self.write(first, None)

    def write(self, one, error):
        found = {"how": one["how"], "sql": one["sql"]}
        if one.get("params") is not None:
            found["params"] = one["params"]
        if one.get("results"):
            found["results"] = [
                {"columns": [c[0] for c in x["columns"]], "rows": x["rows"], "count": x["count"], "tag": x["tag"]} for x in one["results"]
            ]
        if error:
            found["error"] = error
        note(self.number, **found)

    def gone(self):
        with self.lock:
            for one in self.waiting:
                if one["kind"] in "QPE":
                    note(self.number, how=one["how"], sql=one["sql"], error={"C": "-----", "M": "the connection ended without an answer"})
                    break


def note(number, **what):
    line = json.dumps({"step": step(), "conn": number, **what}, ensure_ascii=False)
    with log_lock, open(log_name, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def carry(source, target, look, last):
    try:
        while True:
            more = source.recv(65536)
            if not more:
                break
            try:
                look(more)
            except Exception as e:
                note(0, how="proxy", error={"C": "-----", "M": f"the proxy can't follow: {e!r}"})
            target.sendall(more)
    except OSError:
        pass
    try:
        target.shutdown(socket.SHUT_WR)
    except OSError:
        pass
    last()


def serve(client):
    try:
        up = socket.create_connection(("127.0.0.1", server))
    except OSError as e:
        note(0, how="login", error={"C": "-----", "M": f"no server: {e}"})
        client.close()
        return
    for s in (client, up):
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    talk = Talk()
    threading.Thread(target=carry, args=(client, up, talk.ask, lambda: None), daemon=True).start()

    def ended():
        talk.gone()

    carry(up, client, talk.answer, ended)


hall = socket.create_server(("127.0.0.1", listen), backlog=256)
while True:
    client, _ = hall.accept()
    threading.Thread(target=serve, args=(client,), daemon=True).start()
