#!/bin/bash
# Run in the Linux box, as run.sh: damaged bytes for the server, with two kinds of keys. Usage: fuzz.sh ROUNDS
set -uo pipefail
mkdir -p /w && cd /w && cp /src/*.blood . && blood pkg lock >/dev/null && blood pkg fetch >/dev/null && blood build tls_spike.main --release -o tls || exit 1
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -keyout ca.key -out ca.crt -days 30 -subj "/CN=test root" -addext basicConstraints=critical,CA:TRUE -addext keyUsage=critical,keyCertSign 2>/dev/null
printf 'subjectAltName=DNS:db.test\nbasicConstraints=critical,CA:FALSE\n' > ext
for a in "-algorithm EC -pkeyopt ec_paramgen_curve:P-256" "-algorithm ED25519"; do
  openssl genpkey $a -out k.key 2>/dev/null && openssl req -new -key k.key -subj "/CN=db.test" -out k.csr && openssl x509 -req -in k.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 30 -extfile ext -out k.crt 2>/dev/null
  python3 /src/most.py ./tls fuzz k.crt k.key ca.crt db.test "$1"
done
