#!/bin/bash
# Run in the Linux box: docker run --rm -v .../spikes/tls:/src:ro --entrypoint bash marrow-dev /src/run.sh
# Handshakes and data in memory for four kinds of keys, then what OpenSSL's client gets from a real socket.
set -uo pipefail
mkdir -p /w && cd /w && cp /src/*.blood . && blood pkg lock >/dev/null && blood pkg fetch >/dev/null && blood build tls_spike.main --release -o tls || exit 1
openssl version
ca() { openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -keyout ca.key -out ca.crt -days 30 -subj "/CN=test root" -addext basicConstraints=critical,CA:TRUE -addext keyUsage=critical,keyCertSign 2>/dev/null; }
leaf() { # NAME, how to make its key
  local n=$1; shift
  openssl genpkey "$@" -out $n.key 2>/dev/null
  openssl req -new -key $n.key -subj "/CN=db.test" -out $n.csr
  printf 'subjectAltName=DNS:db.test,IP:127.0.0.1\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\n' > ext
  openssl x509 -req -in $n.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 30 -extfile ext -out $n.crt 2>/dev/null
}
ca
leaf p256 -algorithm EC -pkeyopt ec_paramgen_curve:P-256
leaf p384 -algorithm EC -pkeyopt ec_paramgen_curve:P-384
leaf ed25519 -algorithm ED25519
leaf rsa2048 -algorithm RSA -pkeyopt rsa_keygen_bits:2048
leaf rsa4096 -algorithm RSA -pkeyopt rsa_keygen_bits:4096
for n in p256 p384 ed25519 rsa2048 rsa4096; do echo "== $n"; ./tls bench $n.crt $n.key ca.crt db.test; done
echo "== OpenSSL on the same machine"; openssl speed -seconds 1 ecdsap256 rsa2048 2>/dev/null | grep -E "^ *(256|rsa|256 bits ecdsa)|nistp256" ; openssl speed -seconds 1 -bytes 16384 -evp aes-128-gcm 2>/dev/null | tail -1
probe() { # CERT, PORT, args
  local n=$1 p=$2; shift 2
  printf 'hello\n' | timeout 5 openssl s_client -connect 127.0.0.1:$p -servername db.test -verify_hostname db.test -CAfile ca.crt -verify_return_error -brief "$@" 2>&1 | grep -E "Protocol|Cipher|Verif|error|alert|hello" | tr '\n' ';'; echo
}
port=7000
for n in p256 rsa2048 ed25519; do
  port=$((port + 1)); ./tls serve $port $n.crt $n.key > serve.$n & sleep 0.5
  echo "== $n, TLS 1.3"; probe $n $port -tls1_3
  echo "== $n, TLS 1.2"; probe $n $port -tls1_2
  for g in X25519 P-256 P-384 P-521:P-256 X25519MLKEM768:X25519; do echo "group $g: $(probe $n $port -tls1_3 -groups $g)"; done
  echo "== new connections in 5 seconds, one core"; timeout 20 openssl s_time -connect 127.0.0.1:$port -tls1_3 -new -time 5 2>&1 | grep -E "connections in"
done
echo "== what people's own certificates look like"
own() { # what it is, arguments
  local what=$1; shift; port=$((port + 1))
  openssl req -new -x509 -days 365 -nodes -out self.crt -keyout self.key -subj "/CN=db.test" "$@" 2>/dev/null
  ./tls serve $port self.crt self.key > self.txt & sleep 0.5
  echo "$what: $(head -1 self.txt) $(printf 'hello\n' | timeout 5 openssl s_client -connect 127.0.0.1:$port -CAfile self.crt -verify_return_error -brief 2>&1 | grep -E "Verif|error|hello" | tr '\n' ';')"
}
own "as in Postgres's manual" -text
own "the same without -text"
own "not a CA" -addext basicConstraints=critical,CA:FALSE -addext subjectAltName=DNS:db.test
kill $(jobs -p)
