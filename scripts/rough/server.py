"""A server to be rough with, and a small client that can send it anything."""
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import time


class Gone(Exception):
    """The connection ended, or no answer came in time."""


def u16(n):
    return struct.pack(">H", n)


def u32(n):
    return struct.pack(">I", n & 0xFFFFFFFF)


def message(kind, body):
    return kind.encode() + u32(len(body) + 4) + body


def startup(params, version=196608, end=b"\0"):
    body = u32(version) + b"".join(name + b"\0" + value + b"\0" for name, value in params) + end
    return u32(len(body) + 4) + body


class Client:
    def __init__(self, port, wait=20):
        self.socket = socket.create_connection(("127.0.0.1", port))
        self.socket.settimeout(wait)
        self.held = b""

    def log_in(self, user=b"marrow"):
        self.socket.sendall(startup([(b"user", user), (b"database", b"db")]))
        return self.until_ready()

    def next(self):
        """The next message: its kind and its body."""
        self.need(5)
        size = 1 + struct.unpack(">I", self.held[1:5])[0]
        self.need(size)
        got = chr(self.held[0]), self.held[5:size]
        self.held = self.held[size:]
        return got

    def need(self, size):
        while len(self.held) < size:
            try:
                more = self.socket.recv(1 << 16)
            except OSError as e:
                raise Gone(repr(e)) from e
            if not more:
                raise Gone("closed")
            self.held += more

    def until_ready(self):
        """The errors that came, each as its SQLSTATE and its text."""
        errors = []
        while True:
            kind, body = self.next()
            if kind == "E":
                fields = {chr(f[0]): f[1:].decode("utf8", "replace") for f in body.split(b"\0") if f}
                errors.append((fields.get("C", ""), fields.get("M", "")))
                if fields.get("S") == "FATAL":
                    raise Gone(errors[-1][1])
            elif kind == "Z":
                return errors

    def query(self, text):
        self.socket.sendall(message("Q", text.encode() + b"\0"))
        return self.until_ready()

    def close(self):
        self.socket.close()


class Server:
    """Starts anew with an empty database after each death, of which it keeps what was said."""

    def __init__(self, program, port, memory, setup):
        self.program, self.port, self.memory, self.setup = program, port, memory, setup
        self.folder = tempfile.mkdtemp(prefix="marrow-rough-")
        self.process = None
        self.deaths = 0
        self.start()

    def start(self):
        shutil.rmtree(self.folder)
        os.mkdir(self.folder)
        with open(f"{self.folder}/said", "w") as said:
            self.process = subprocess.Popen([self.program, "serve", f"{self.folder}/db.db", "--port", str(self.port), "--loops", "1", "--memory", str(self.memory)], stdout=subprocess.DEVNULL, stderr=said)
        # If the port is taken, whoever has it would answer.
        for _ in range(200):
            if "marrow: serving" in self.said():
                break
            time.sleep(0.05)
        else:
            self.stop()
            raise SystemExit("the server doesn't start: " + self.said())
        c = Client(self.port)
        c.log_in()
        for statement in self.setup:
            if errors := c.query(statement):
                raise SystemExit(f"{statement}: {errors}")
        c.close()

    def said(self):
        with open(f"{self.folder}/said", encoding="utf8", errors="replace") as f:
            return f.read()

    def is_alive(self):
        return self.process.poll() is None

    def replace(self, what, details):
        """Tells of a death or a silence, and goes on with a new server."""
        self.deaths += 1
        trap = self.said().find("blood ")
        print(f"*** {what}, exit {self.process.poll()}\n{details}\n{self.said()[max(trap, 0):][:1500]}", flush=True)
        self.stop()
        self.start()

    def stop(self):
        self.process.kill()
        self.process.wait()

    def end(self):
        self.stop()
        shutil.rmtree(self.folder)
