// What node-postgres gets from a server with TLS. Run by scripts/tls-check.sh.
//
// node client.js far|near CERTS PORT, where db.test and wrong.test lead to the server.
const fs = require('fs');
const { Client } = require('pg');

const [where, certs, port] = process.argv.slice(2);
const ca = fs.readFileSync(`${certs}/ca.crt`, 'utf8');
let bad = 0;

async function what(more) {
  const c = new Client({ host: 'db.test', port: Number(port), user: 'ann', password: 'secret', database: 'app', connectionTimeoutMillis: 10000, ...more });
  c.on('error', () => {});
  try {
    await c.connect();
    const r = await c.query('select current_user as me');
    const big = 'abcdefghij'.repeat(500000);
    const back = await c.query('select $1::text as big', [big]);
    const tls = c.connection.stream.getProtocol ? c.connection.stream.getProtocol() : 'no TLS';
    return `in, ${tls}, ${r.rows[0].me}, ${back.rows[0].big === big ? '5 MB came back' : 'WRONG'}`;
  } catch (e) {
    return `${e.code}: ${e.message}`;
  } finally {
    await c.end().catch(() => {});
  }
}

function told(name, got, want) {
  const fine = got.includes(want);
  if (!fine) bad += 1;
  console.log(fine ? 'ok  ' : 'BAD ', name, '->', got, fine ? '' : `(wanted ${want})`);
}

async function main() {
  const inside = 'in, TLSv1.3, ann, 5 MB came back';
  told('node-postgres, verified', await what({ ssl: { ca } }), inside);
  told('node-postgres, verify-full in the URL', await what({ connectionString: `postgres://ann:secret@db.test:${port}/app?sslmode=verify-full&sslrootcert=${certs}/ca.crt` }), inside);
  told('node-postgres, sslnegotiation direct', await what({ ssl: { ca }, sslnegotiation: 'direct' }), inside);
  told('node-postgres, login bound to the connection', await what({ ssl: { ca }, enableChannelBinding: true }), inside);
  told('node-postgres, an authority it does not know', await what({ ssl: true }), 'certificate');
  told('node-postgres, another name', await what({ ssl: { ca }, host: 'wrong.test' }), 'ERR_TLS_CERT_ALTNAME_INVALID');
  told('node-postgres, only TLS 1.2', await what({ ssl: { ca, maxVersion: 'TLSv1.2' } }), 'protocol version');
  told('node-postgres, no TLS', await what({}), where === 'near' ? 'in, no TLS, ann' : '28000: connections from other computers must use TLS');
}

main().then(() => process.exit(bad ? 1 : 0));
