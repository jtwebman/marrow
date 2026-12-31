"""What psql gets from a server behind stunnel. Run by scripts/tls-check.sh.

proxy.py CERTS PORT, where db.test leads to the proxy. Prints a line for each case, exits 1 if one isn't as it should be.
"""
import subprocess
import sys

certs, port = sys.argv[1:3]
bad = 0
FULL = f"sslmode=verify-full sslrootcert={certs}/ca.crt"


def told(name, more, *wants):
    global bad
    base = f"host=db.test port={port} dbname=app user=ann password=secret connect_timeout=10"
    r = subprocess.run(["psql", "-X", "-At", f"{base} {more}", "-c", "select 'in as ' || current_user", "-c", "\\conninfo"], capture_output=True, text=True, timeout=60)
    got = r.stdout + r.stderr
    fine = all(want in got for want in wants)
    bad += not fine
    print("ok  " if fine else "BAD ", "through the proxy,", name, "->", got.replace("\n", " ")[:230], "" if fine else f"(wanted {wants})")


told("verify-full", FULL, "in as ann", "TLSv1.3")
told("only TLS 1.2", FULL + " ssl_max_protocol_version=TLSv1.2", "in as ann", "TLSv1.2")
told("another authority", f"sslmode=verify-full sslrootcert={certs}/other.crt", "certificate verify failed")
told("no TLS", "sslmode=disable", "closed the connection")
told("login bound to the connection", FULL + " channel_binding=require", "channel binding")
told("TLS without asking first", FULL + " sslnegotiation=direct", "error")
sys.exit(bad > 0)
