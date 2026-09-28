import fs from "node:fs/promises";
import path from "node:path";
import { PresentationFile, FileBlob } from "@oai/artifact-tool";
import { pathToFileURL } from "node:url";

const workspaceDir = "C:/Users/86159/Documents/HTX/system_dependency";
const skillDir = "C:/Users/86159/.codex/plugins/cache/openai-primary-runtime/presentations/26.909.12148/skills/presentations";
const buildDir = path.join(workspaceDir, ".codex-build/elevator-pitch/r4");
const outputDir = path.join(workspaceDir, "slides/output");
const sourcePath = path.join(outputDir, "system-dependency-elevator-pitch-revised-r3.pptx");
const finalPath = path.join(outputDir, "system-dependency-elevator-pitch-revised-r4.pptx");
const pythonExecutable = "C:/Users/86159/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe";
process.env.RUNTIME_NODE_MODULES = "C:/Users/86159/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules";

const networkPrompt = "Create a polished 16:9 presentation background image, 1280x720, for a cybersecurity/IT observability and AI-agent pitch deck. Deep midnight navy background matching #071421. Subtle futuristic system dependency network: luminous cyan, electric blue, and restrained violet nodes and circuit-like connections concentrated along the far right edge and lower-right quadrant, with a few soft data pulses and layered technical depth. Leave the entire left half and central upper area very dark and uncluttered for white presentation text and diagrams. No words, no letters, no numbers, no logos, no UI panels, no robot character, no people. Sophisticated enterprise aesthetic, realistic 3D light, restrained contrast, clean, not busy, suitable as a low-key background behind editable PowerPoint content.";
const roadmapPrompt = "Create a second polished 16:9 presentation background image, 1280x720, for a cybersecurity/AI operations roadmap and closing slide. Deep midnight navy background matching #071421. A subtle glowing pathway of connected cyan and violet nodes begins near the lower-left edge, moves across the bottom third, and rises gently toward the upper-right, suggesting learning, progress, trusted automation, and system resilience. Include faint abstract data trails and a soft circular intelligence halo near the right third. Keep the upper-left and center areas predominantly dark with strong negative space for large white text. No words, no letters, no numbers, no logos, no UI cards, no people. Premium enterprise technology aesthetic, cinematic but restrained, not busy, usable beneath editable PowerPoint content.";

await fs.mkdir(buildDir, { recursive: true });
await fs.mkdir(outputDir, { recursive: true });

const deck = await PresentationFile.importPptx(await FileBlob.load(sourcePath));
const before = await deck.inspect({ kind: "textbox", include: "slide,text", maxChars: 100000 });
const networkBytes = new Uint8Array(await fs.readFile(path.join(workspaceDir, "slides/assets/observability-network-background.png")));
const roadmapBytes = new Uint8Array(await fs.readFile(path.join(workspaceDir, "slides/assets/learning-roadmap-background.png")));

function addFullBackground(slide, bytes, alt, prompt, veilOpacity = 12) {
  const image = slide.images.add({
    blob: bytes,
    contentType: "image/png",
    alt,
    prompt,
    fit: "cover",
    position: { left: 0, top: 0, width: 1280, height: 720 },
  });
  slide.background.fill = { type: "image", imageReference: image.data.imageReference };
  image.delete();
  const veil = slide.shapes.add({
    geometry: "rect",
    name: "Background contrast veil",
    position: { left: 0, top: 0, width: 1280, height: 720 },
    fill: `#071421/${veilOpacity}`,
    line: { style: "solid", fill: "none", width: 0 },
  });
  veil.sendToBack();
  return veil;
}

// Preserve every existing object and add imagery only behind the current content.
addFullBackground(deck.slides.getItem(2), networkBytes, "Subtle dependency network background", networkPrompt, 12);
addFullBackground(deck.slides.getItem(4), networkBytes, "Subtle observability network background", networkPrompt, 24);
addFullBackground(deck.slides.getItem(5), roadmapBytes, "Subtle capability roadmap background", roadmapPrompt, 12);
addFullBackground(deck.slides.getItem(6), roadmapBytes, "Subtle learning path closing background", roadmapPrompt, 8);

const after = await deck.inspect({ kind: "textbox", include: "slide,text", maxChars: 100000 });
if (before.ndjson !== after.ndjson) {
  throw new Error("Existing slide text changed while adding backgrounds.");
}

for (let i = 0; i < deck.slides.items.length; i++) {
  const slide = deck.slides.getItem(i);
  const png = await slide.export({ format: "png", scale: 1.5 });
  await fs.writeFile(path.join(buildDir, `slide-${i + 1}.png`), new Uint8Array(await png.arrayBuffer()));
}
const montage = await deck.export({
  format: "png",
  montage: { format: "png", width: 1600, columns: 2, padding: 12, gap: 12, background: "#071421" },
});
await fs.writeFile(path.join(buildDir, "montage.png"), new Uint8Array(await montage.arrayBuffer()));

const candidatePath = path.join(buildDir, "candidate-r4.pptx");
await (await PresentationFile.exportPptx(deck)).save(candidatePath);

const { finalizePresentation } = await import(pathToFileURL(path.join(skillDir, "container_tools/artifact_tool_utils.mjs")).href);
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
  layoutArgs: [
    "--expected-slide-size-emu", "12192000,6858000",
    "--validate-heading-fit",
  ],
  verifyArtifactToolImport: true,
  receiptPath: path.join(buildDir, "validation-r4.json"),
});

console.log(finalPath);
