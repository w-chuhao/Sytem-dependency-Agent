import crypto from "node:crypto";
import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { FileBlob, PresentationFile } from "@oai/artifact-tool";

const workspaceDir = "C:/Users/86159/Documents/HTX/system_dependency";
const skillDir = "C:/Users/86159/.codex/plugins/cache/openai-primary-runtime/presentations/26.909.12148/skills/presentations";
const buildDir = path.join(workspaceDir, ".codex-build/elevator-pitch/r3-closing");
const sourcePath = path.join(workspaceDir, "slides/output/system-dependency-elevator-pitch-revised-r3.pptx");
const finalPath = path.join(workspaceDir, "slides/output/system-dependency-elevator-pitch-r3-closing-redesign.pptx");
const backgroundPath = path.join(workspaceDir, "slides/assets/dependency-network-intro.png");
const pythonExecutable = "C:/Users/86159/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe";
process.env.RUNTIME_NODE_MODULES = "C:/Users/86159/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules";

await fs.mkdir(buildDir, { recursive: true });
const deck = await PresentationFile.importPptx(await FileBlob.load(sourcePath));
const sourceSnapshot = await deck.inspect({ kind: "textbox", include: "slide,text", maxChars: 100000 });
const closing = deck.slides.getItem(6);

closing.shapes.deleteAll();
for (const image of [...closing.images.items]) image.delete();

const backgroundBytes = new Uint8Array(await fs.readFile(backgroundPath));
const temporaryImage = closing.images.add({
  blob: backgroundBytes,
  contentType: "image/png",
  alt: "Futuristic connected systems network",
  fit: "cover",
  position: { left: 0, top: 0, width: 1280, height: 720 },
});
closing.background.fill = { type: "image", imageReference: temporaryImage.data.imageReference };
temporaryImage.delete();

function addClosingWord(text, top, fontSize, color) {
  const box = closing.shapes.add({
    geometry: "textbox",
    position: { left: 88, top, width: 500, height: fontSize + 30 },
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  box.text = text;
  box.text.style = {
    typeface: "Aptos",
    fontSize,
    bold: true,
    color,
    alignment: "left",
    autoFit: "none",
  };
  return box;
}

addClosingWord("THANK", 250, 64, "#F7F3EE");
addClosingWord("YOU", 323, 92, "#22D3EE");

const updatedSnapshot = await deck.inspect({ kind: "textbox", include: "slide,text", maxChars: 100000 });
const rows = (ndjson) => ndjson.trim().split(/\r?\n/).filter(Boolean).map(JSON.parse);
const unchangedSource = rows(sourceSnapshot.ndjson).filter((item) => item.slide < 7);
const unchangedUpdated = rows(updatedSnapshot.ndjson).filter((item) => item.slide < 7);
if (JSON.stringify(unchangedSource) !== JSON.stringify(unchangedUpdated)) {
  throw new Error("Slides 1–6 changed unexpectedly.");
}
const closingText = rows(updatedSnapshot.ndjson).filter((item) => item.slide === 7).map((item) => item.text).filter(Boolean).join(" ");
if (closingText !== "THANK YOU") throw new Error(`Unexpected closing text: ${closingText}`);

const candidatePath = path.join(buildDir, "candidate.pptx");
await (await PresentationFile.exportPptx(deck)).save(candidatePath);

const { finalizePresentation } = await import(pathToFileURL(path.join(skillDir, "container_tools/artifact_tool_utils.mjs")).href);
const sourceBytes = await fs.readFile(sourcePath);
const sourceSha256 = crypto.createHash("sha256").update(sourceBytes).digest("hex");
await finalizePresentation({
  explicitTotalSlideCount: 7,
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [],
  workspaceDir,
  candidatePath,
  finalPath,
  pythonExecutable,
  integrityValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--expected-slide-size-emu", "12192000,6858000", "--validate-heading-fit"],
  fontPolicy: {
    basis: "reference",
    families: ["Aptos"],
    referencePath: sourcePath,
    referenceSha256: sourceSha256,
  },
  verifyArtifactToolImport: true,
  receiptPath: path.join(buildDir, "validation.json"),
});

console.log(finalPath);
