// The steps of a program in Node. A step that fails doesn't stop the others.
import { writeFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';

let lines = [];

const plain = (_, v) => (typeof v === 'bigint' ? `${v}n` : Buffer.isBuffer(v) || v?.type === 'Buffer' ? `\\x${Buffer.from(v).toString('hex')}` : v);

/** What the step found, printed after its name. */
export const show = (...found) => lines.push('  ' + found.map((x) => (typeof x === 'string' ? x : JSON.stringify(x, plain))).join(' '));

/** The SQLSTATE of an error, however deep the library hides it. */
export function code(e) {
  for (let at = e, i = 0; at && i < 8; i++) {
    for (const c of [at.code, at.originalCode, at.meta?.code]) if (typeof c === 'string' && /^[0-9A-Z]{5}$/.test(c) && !/^P\d{4}$/.test(c)) return c;
    at = at.cause ?? at.meta?.driverAdapterError ?? at.originalError;
  }
  return e?.code ?? e?.constructor?.name ?? 'Error';
}

export async function step(name, work) {
  writeFileSync(process.env.STEP_FILE, name);
  lines = [];
  let timer;
  try {
    const late = new Promise((_, no) => (timer = setTimeout(() => no(Object.assign(new Error('no answer in 30 s'), { code: 'TIMEOUT' })), 30_000)));
    await Promise.race([Promise.resolve().then(work), late]);
    console.log(`step ${name}: ok`);
    for (const line of lines) console.log(line);
  } catch (e) {
    console.error(`step ${name}:`, e);
    const deepest = (x) => (x?.cause ? deepest(x.cause) : x);
    console.log(`step ${name}: ${code(e)} ${String(deepest(e)?.message ?? e).replace(/\s+/g, ' ').slice(0, 300)}`);
  } finally {
    clearTimeout(timer);
  }
}

/** Expects an error and shows its SQLSTATE. */
export async function refused(work) {
  try {
    await work();
  } catch (e) {
    show('refused', code(e));
    return;
  }
  show('not refused');
}

/** Runs a command-line tool. Its own words go to stderr, because they hold times and versions. */
export function tool(command, ...args) {
  const done = spawnSync(command, args, { encoding: 'utf8', timeout: 60_000, input: '' });
  console.error(`$ ${command} ${args.join(' ')}\n${done.stdout}\n${done.stderr}`);
  if (done.status === 0) return done.stdout;
  const said = `${done.stdout}\n${done.stderr}`;
  const state = said.match(/code: '([0-9A-Z]{5})'|SqlState\(E?([0-9A-Z]{5})\)|Database error code: ([0-9A-Z]{5})/);
  const message = said.match(/(?:\b[eE]rror|ERROR): (.+)/)?.[1] ?? said.trim().split('\n').at(-1);
  throw Object.assign(new Error(message ?? 'failed'), { code: state?.slice(1).find(Boolean) ?? `exit ${done.status ?? done.signal}` });
}

export const main = async (does) => {
  await does[process.argv[2]]();
  process.exit(0);
};
