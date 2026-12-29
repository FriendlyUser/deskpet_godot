#!/usr/bin/env node
// Uploads a signed Android App Bundle (.aab) to Google Play through the Google Play
// Developer API v3. Needs no npm packages: RS256 service-account JWT signing, OAuth2
// token exchange and the edits/bundles/tracks/commit calls all use Node's built-in
// node:crypto, node:fs and global fetch (Node 18+). Nothing here runs inside the app.
//
// Usage:
//   PLAY_SERVICE_ACCOUNT_JSON='{...}' node tools/android/publish_play.mjs \
//     dist/PocketBuddies-1.5.1-26122914.aab 26122914 production [--rollout 0.1]
//
// Options:
//   --package <id>                Android package name (default: com.friendlyuser.pocketbuddies)
//   --service-account-file <path> Service-account JSON key file (or PLAY_SERVICE_ACCOUNT_FILE /
//                                 GOOGLE_APPLICATION_CREDENTIALS; PLAY_SERVICE_ACCOUNT_JSON may
//                                 be raw JSON or base64-encoded JSON)
//   --rollout <0..1>              Staged rollout share (default: 1 = everyone)
//   --notes <text>                "What's new" release notes ( capped at 500 characters )
//   --notes-file <path>           Read "What's new" release notes from a UTF-8 file
//   --notes-lang <bcp47>          Language tag for --notes (default: en-US)
//   --draft                       Create the release as a draft (required on unreviewed draft apps)
//   --dry-run                     Validate inputs, bundle header and RSA key signing offline

import { createSign } from 'node:crypto';
import { readFileSync } from 'node:fs';

const DEFAULT_PACKAGE = 'com.friendlyuser.pocketbuddies';
const TOKEN_URL = 'https://oauth2.googleapis.com/token';
const SCOPE = 'https://www.googleapis.com/auth/androidpublisher';
const TRACKS = new Set(['internal', 'alpha', 'beta', 'production']);
const MAX_NOTES_LENGTH = 500;

function usage() {
  console.error(
    'Usage: publish_play.mjs <signed.aab> <versionCode> [track] ' +
    '[--package <id>] [--service-account-file <json>] [--rollout <0..1>] ' +
    '[--notes <text> | --notes-file <path>] [--notes-lang <bcp47>] [--draft] [--dry-run]'
  );
  process.exit(2);
}

function failInput(message) {
  console.error(message);
  process.exit(2);
}

const argv = process.argv.slice(2);
if (argv.includes('--help') || argv.includes('-h')) usage();

let dryRun = false;
let draft = false;
let packageName = process.env.PLAY_PACKAGE_NAME || DEFAULT_PACKAGE;
let serviceFile = process.env.PLAY_SERVICE_ACCOUNT_FILE || process.env.GOOGLE_APPLICATION_CREDENTIALS || '';
let rollout = 1;
let notes = '';
let notesLang = 'en-US';
const positional = [];

for (let i = 0; i < argv.length; i++) {
  const arg = argv[i];
  if (arg === '--dry-run') dryRun = true;
  else if (arg === '--draft') draft = true;
  else if (arg === '--package') packageName = argv[++i] || usage();
  else if (arg === '--service-account-file') serviceFile = argv[++i] || usage();
  else if (arg === '--rollout') {
    const raw = argv[++i];
    if (raw === undefined) usage();
    rollout = Number(raw);
  } else if (arg === '--notes') {
    const raw = argv[++i];
    if (raw === undefined) usage();
    notes = raw;
  } else if (arg === '--notes-file') {
    const file = argv[++i];
    if (!file) usage();
    notes = readFileSync(file, 'utf8');
  } else if (arg === '--notes-lang') {
    notesLang = argv[++i] || usage();
  } else if (arg.startsWith('-')) {
    failInput(`Unknown option "${arg}".`);
  } else {
    positional.push(arg);
  }
}

const [aabPath, codeText, track = 'internal'] = positional;
if (!aabPath || !codeText || positional.length > 3) usage();
if (!/^[1-9]\d*$/.test(codeText)) failInput(`versionCode must be a positive whole number, got "${codeText}".`);
const versionCode = Number(codeText);
if (!Number.isSafeInteger(versionCode) || versionCode > 2100000000) {
  failInput(`versionCode must be at most 2100000000, got "${codeText}".`);
}
if (!/^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$/.test(packageName)) {
  failInput(`Invalid Android package name "${packageName}".`);
}
if (!TRACKS.has(track)) {
  failInput(`Unknown track "${track}". Use one of ${[...TRACKS].join(', ')}.`);
}
if (!Number.isFinite(rollout) || rollout <= 0 || rollout > 1) {
  failInput('--rollout must be greater than 0 and at most 1.');
}

function parseServiceAccount(raw) {
  const trimmed = raw.trim();
  const jsonText = trimmed.startsWith('{')
    ? trimmed
    : Buffer.from(trimmed, 'base64').toString('utf8');
  return JSON.parse(jsonText);
}

let key;
try {
  if (serviceFile) {
    key = JSON.parse(readFileSync(serviceFile, 'utf8'));
  } else if (process.env.PLAY_SERVICE_ACCOUNT_JSON) {
    key = parseServiceAccount(process.env.PLAY_SERVICE_ACCOUNT_JSON);
  } else {
    failInput('Set PLAY_SERVICE_ACCOUNT_JSON, --service-account-file <json>, or GOOGLE_APPLICATION_CREDENTIALS.');
  }
} catch (err) {
  failInput(`Could not parse the service account JSON: ${err?.message || err}`);
}

if (!key || typeof key.client_email !== 'string' || !key.client_email || typeof key.private_key !== 'string' || !key.private_key) {
  failInput('The service account JSON needs client_email and private_key.');
}

let aab;
try {
  aab = readFileSync(aabPath);
} catch (err) {
  console.error(`Could not read bundle "${aabPath}": ${err?.message || err}`);
  process.exit(1);
}
if (aab.length < 1024 || aab[0] !== 0x50 || aab[1] !== 0x4b) {
  console.error(`"${aabPath}" is not a valid Android App Bundle (expected a non-empty ZIP archive).`);
  process.exit(1);
}

const b64url = (value) => Buffer.from(value).toString('base64url');

function makeJwt() {
  const now = Math.floor(Date.now() / 1000);
  const header = b64url(JSON.stringify({ alg: 'RS256', typ: 'JWT' }));
  const claims = b64url(JSON.stringify({
    iss: key.client_email,
    scope: SCOPE,
    aud: key.token_uri || TOKEN_URL,
    iat: now,
    exp: now + 3600,
  }));
  const signature = createSign('RSA-SHA256').update(`${header}.${claims}`).sign(key.private_key);
  return `${header}.${claims}.${b64url(signature)}`;
}

let signedAssertion;
try {
  signedAssertion = makeJwt();
} catch (err) {
  failInput(`Could not sign JWT with service account private_key: ${err?.message || err}`);
}

function trimmedNotes(text) {
  const clean = text.trim();
  if (!clean) return '';
  const chars = [...clean];
  return chars.length <= MAX_NOTES_LENGTH ? clean : `${chars.slice(0, MAX_NOTES_LENGTH - 1).join('')}…`;
}

const releaseStatus = draft ? 'draft' : (rollout < 1 ? 'inProgress' : 'completed');
const noteText = trimmedNotes(notes);

if (dryRun) {
  const share = !draft && rollout < 1 ? ` at ${Math.round(rollout * 100)}% rollout` : '';
  const mode = draft ? ' as draft' : '';
  console.log(
    `Dry run: would upload ${aabPath} (${aab.length} bytes, versionCode ${versionCode}) ` +
    `to ${packageName} on "${track}"${share}${mode} as ${key.client_email} ` +
    `(JWT ${signedAssertion.length} chars${noteText ? `, notes ${[...noteText].length} chars` : ''}).`
  );
  process.exit(0);
}

const apiBase = `https://androidpublisher.googleapis.com/androidpublisher/v3/applications/${packageName}`;
const uploadBase = `https://androidpublisher.googleapis.com/upload/androidpublisher/v3/applications/${packageName}`;

async function request(url, init, token) {
  const res = await fetch(url, {
    ...init,
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init.headers || {}),
    },
  });
  const body = await res.text();
  if (!res.ok) {
    throw new Error(`${res.status} ${res.statusText}: ${body.slice(0, 800)}`);
  }
  return body ? JSON.parse(body) : {};
}

async function main() {
  const tokenRes = await request(key.token_uri || TOKEN_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      grant_type: 'urn:ietf:params:oauth:grant-type:jwt-bearer',
      assertion: makeJwt(),
    }),
  });
  const token = tokenRes.access_token;
  if (!token) {
    throw new Error('Google did not return an access token. Check the service account key and Play Console API access.');
  }

  const edit = await request(`${apiBase}/edits`, { method: 'POST' }, token);
  const editId = edit.id;
  if (!editId) {
    throw new Error('Google Play did not return an edit id.');
  }

  try {
    // Simple media upload uses the /upload/... endpoint with raw AAB bytes.
    const bundle = await request(`${uploadBase}/edits/${editId}/bundles`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/octet-stream' },
      body: new Uint8Array(aab),
    }, token);
    const uploadedCode = Number(bundle.versionCode || versionCode);
    const release = {
      versionCodes: [String(uploadedCode)],
      status: releaseStatus,
    };
    if (!draft && rollout < 1) {
      release.userFraction = rollout;
    }
    if (noteText) {
      release.releaseNotes = [{ language: notesLang, text: noteText }];
    }
    await request(`${apiBase}/edits/${editId}/tracks/${track}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ releases: [release] }),
    }, token);
    await request(`${apiBase}/edits/${editId}:commit`, { method: 'POST' }, token);
    const share = !draft && rollout < 1 ? ` at ${Math.round(rollout * 100)}% rollout` : '';
    const mode = draft ? ' (draft)' : '';
    console.log(`Published ${aabPath} (versionCode ${uploadedCode}) to ${packageName} on "${track}"${share}${mode}.`);
    console.log(`Play Console: https://play.google.com/console/u/0/developers/app/${packageName}/app-bundles`);
  } catch (err) {
    // Abandon the open edit so no half-finished state is left in Play Console.
    await request(`${apiBase}/edits/${editId}`, { method: 'DELETE' }, token).catch(() => {});
    throw err;
  }
}

main().catch((err) => {
  console.error(`Google Play upload failed: ${err?.message || err}`);
  process.exit(1);
});
