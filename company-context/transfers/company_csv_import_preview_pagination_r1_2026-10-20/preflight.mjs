// Read-only integrity and baseline check. Run from staging, never from inside the target checkout.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";

const transfer = path.dirname(fileURLToPath(import.meta.url));
const target = process.argv[2] && path.resolve(process.argv[2]);
if (!target) throw new Error("Usage: node preflight.mjs /absolute/path/to/target-repo");
const sha = value => crypto.createHash("sha256").update(value).digest("hex");
const normalizedHash = file => sha(fs.readFileSync(file, "utf8").replace(/\r\n/g, "\n"));
const records = name => fs.readFileSync(path.join(transfer, name), "utf8").trim().split(/\r?\n/).map(line => line.split(/  (.*)/s).slice(0, 2));
let failures = 0;
const fail = message => { console.error(message); failures++; };
for (const [expected, relative] of records("MANIFEST.sha256")) {
  const file = path.join(transfer, relative);
  if (!fs.existsSync(file) || sha(fs.readFileSync(file)) !== expected) fail(`Transfer integrity mismatch: ${relative}`);
}
for (const [expected, relative] of records("BASELINE.sha256")) {
  const live = path.join(target, relative);
  const incoming = path.join(transfer, relative);
  if (fs.existsSync(live) && normalizedHash(live) === normalizedHash(incoming)) continue;
  if (expected === "-" ? fs.existsSync(live) : !fs.existsSync(live) || normalizedHash(live) !== expected) {
    fail(`Live file differs from the reviewed baseline; merge manually: ${relative}`);
  }
}
for (const relative of ["frontend/src/components/import/ImportRowCard.tsx", "frontend/src/hooks/useCsvImport.ts", "frontend/src/graph/types.ts"]) {
  if (!fs.existsSync(path.join(target, relative))) fail(`Missing CSV import prerequisite: ${relative}`);
}
if (fs.existsSync(path.join(target, "frontend/src/components/import/ImportRowCard.tsx"))) {
  const card = fs.readFileSync(path.join(target, "frontend/src/components/import/ImportRowCard.tsx"), "utf8");
  for (const name of ["onUpdateImportRow", "onSelectSourceSystem", "sourceSystems"]) {
    if (!card.includes(name)) fail(`ImportRowCard is missing ${name}; review the live component contract.`);
  }
}
// Scan active application source and dependency declarations only; never inspect private env files.
const forbidden = /GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai/;
function scan(directory) {
  if (!fs.existsSync(directory)) return;
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    if (["node_modules", "__pycache__", ".git", ".venv", "dist"].includes(entry.name)) continue;
    const file = path.join(directory, entry.name);
    if (entry.isDirectory()) scan(file);
    else if (/\.(py|tsx?|jsx?)$/.test(entry.name) && forbidden.test(fs.readFileSync(file, "utf8"))) fail(`Company provider invariant requires review: ${path.relative(target, file)}`);
  }
}
scan(path.join(target, "backend/app"));
scan(path.join(target, "frontend/src"));
for (const relative of ["backend/requirements.txt", "backend/requirements-docling.txt", "frontend/package.json"]) {
  const file = path.join(target, relative);
  if (fs.existsSync(file) && forbidden.test(fs.readFileSync(file, "utf8"))) fail(`Company provider invariant requires review: ${relative}`);
}
if (failures) process.exitCode = 1;
else console.log("Integrity and baseline checks passed. Compare the listed files before copying.");
