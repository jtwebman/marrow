#!/bin/bash
# Makes the certificates for scripts/tls-check.sh in the folder given: an authority (ca.crt), one that signed nothing
# (other.crt), and the server's by an authority in between, once with each kind of key (p256, rsa).
set -euo pipefail
mkdir -p "$1"; cd "$1"
quiet() { "$@" 2>> openssl.log || { cat openssl.log; exit 1; }; }

authority() { # NAME SUBJECT
  quiet openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -keyout "$1.key" -out "$1.crt" -days 30 -subj "/CN=$2" \
    -addext basicConstraints=critical,CA:true -addext keyUsage=critical,keyCertSign
}
authority ca "Marrow tests"
authority other "Someone else"

quiet openssl req -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -keyout between.key -out between.csr -subj "/CN=Marrow tests in between"
printf 'basicConstraints=critical,CA:true,pathlen:0\nkeyUsage=critical,keyCertSign\n' > between.ext
quiet openssl x509 -req -in between.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 30 -extfile between.ext -out between.crt

printf 'basicConstraints=critical,CA:false\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:db.test\n' > server.ext
server() { # NAME HASH-OF-THE-SIGNATURE, then what openssl needs to make the key
  local name=$1 hash=$2; shift 2
  quiet openssl req "$@" -nodes -keyout "$name.key" -out "$name.csr" -subj "/CN=db.test"
  quiet openssl x509 -req "-$hash" -in "$name.csr" -CA between.crt -CAkey between.key -CAcreateserial -days 30 -extfile server.ext -out "$name.leaf"
  cat "$name.leaf" between.crt > "$name.crt"
}
server p256 sha256 -newkey ec -pkeyopt ec_paramgen_curve:P-256
server rsa sha384 -newkey rsa:2048
# For whoever sits in between.
server fake sha256 -newkey ec -pkeyopt ec_paramgen_curve:P-256
