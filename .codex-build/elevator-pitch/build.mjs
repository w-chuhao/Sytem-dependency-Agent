import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const workspaceDir = "C:/Users/86159/Documents/HTX/system_dependency";
const skillDir = "C:/Users/86159/.codex/plugins/cache/openai-primary-runtime/presentations/26.909.12148/skills/presentations";
const buildDir = path.join(workspaceDir, ".codex-build/elevator-pitch");
const outputDir = path.join(workspaceDir, "slides/output");
const finalPath = path.join(outputDir, "system-dependency-elevator-pitch-revised-r3.pptx");
const sourcePath = path.join(workspaceDir, "slides/system-dependency-elevator-pitch.pptx");
const pythonExecutable = "C:/Users/86159/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe";

await fs.mkdir(buildDir, { recursive: true });
await fs.mkdir(outputDir, { recursive: true });
const introImage = new Uint8Array(await fs.readFile(path.join(workspaceDir, "slides/assets/dependency-network-intro.png")));

const W = 1280;
const H = 720;
const C = {
  navy: "#071421",
  panel: "#172538",
  panel2: "#1C2C42",
  white: "#F7F3EE",
  muted: "#AAAEB7",
  cyan: "#22D3EE",
  purple: "#8B5CF6",
  green: "#67DCA0",
  amber: "#FFB753",
  dark: "#08131F",
};
const FONT = "Aptos";

const deck = Presentation.create({ slideSize: { width: W, height: H } });

function addShape(slide, geometry, left, top, width, height, fill = "none", lineFill = "none", lineWidth = 0, radius = 0) {
  return slide.shapes.add({
    geometry,
    position: { left, top, width, height },
    fill,
    line: { style: "solid", fill: lineFill, width: lineWidth },
    ...(radius ? { borderRadius: radius } : {}),
  });
}

function addText(slide, text, left, top, width, height, size = 18, color = C.white, bold = false, align = "left", name) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    ...(name ? { name } : {}),
    position: { left, top, width, height },
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  shape.text = text;
  shape.text.style = {
    typeface: FONT,
    fontSize: size,
    bold,
    color,
    alignment: align,
    autoFit: "shrinkText",
  };
  return shape;
}

function addLine(slide, x1, y1, x2, y2, color = C.cyan, width = 2, head = false) {
  const left = Math.min(x1, x2);
  const top = Math.min(y1, y2);
  const lineWidth = Math.max(0.01, Math.abs(x2 - x1));
  const lineHeight = Math.max(0.01, Math.abs(y2 - y1));
  return slide.shapes.add({
    geometry: "line",
    position: {
      left,
      top,
      width: lineWidth,
      height: lineHeight,
      horizontalFlip: x2 < x1,
      verticalFlip: y2 < y1,
    },
    fill: "none",
    line: { style: "solid", fill: color, width },
    ...(head ? { head: { type: "arrow", width: "med", length: "med" } } : {}),
  });
}

function addLabel(slide, text, left, top, width, height, fill, color = C.white, size = 13, line = fill) {
  const box = addShape(slide, "roundRect", left, top, width, height, fill, line, 1.4, 12);
  addText(slide, text, left + 8, top + 8, width - 16, height - 16, size, color, true, "center");
  return box;
}

function baseSlide(title, kicker, number) {
  const slide = deck.slides.add();
  slide.background.fill = C.navy;
  addText(slide, kicker.toUpperCase(), 48, 23, 500, 22, 12, C.cyan, true);
  addText(slide, title, 48, 58, 1160, 55, 38, C.white, true, "left", `slide-${number}-title`);
  addLine(slide, 48, 116, 1234, 116, "#26364B", 1);
  addText(slide, `${String(number).padStart(2, "0")}/07`, 1182, 682, 52, 16, 10, C.muted, false, "right");
  return slide;
}

function addFootnote(slide, text) {
  addText(slide, text, 48, 665, 1085, 18, 9, C.muted, false);
}

// Slide 1 — introduction
{
  const s = deck.slides.add();
  s.background.fill = C.navy;
  s.images.add({
    blob: introImage,
    contentType: "image/png",
    alt: "Futuristic network of interconnected enterprise systems with a central intelligence node",
    fit: "cover",
    position: { left: 0, top: 0, width: W, height: H },
  });
  addText(s, "SYSTEM DEPENDENCY & INCIDENT RESOLUTION", 64, 54, 560, 24, 13, C.cyan, true);
  addText(s, "System Dependency\nIntelligence Platform", 64, 140, 610, 150, 47, C.white, true);
  addText(s, "AI-guided monitoring and root cause investigation", 66, 320, 540, 34, 20, C.muted, false);
  addLine(s, 66, 388, 430, 388, C.cyan, 3);
  addText(s, "TEAM MEMBERS", 66, 426, 180, 20, 11, C.cyan, true);
  addText(s, "[Add team member names]", 66, 456, 480, 34, 20, C.white, false);
  addText(s, "CS Innovation Challenge 2026", 66, 622, 420, 22, 13, C.muted, false);
}

// Slide 2 — problem
{
  const s = baseSlide("Why root cause analysis takes longer than the fix", "System dependency and incident resolution", 2);
  addText(s, "The visible failure may be several dependencies away from the trigger.", 52, 130, 980, 28, 17, C.muted, false);

  const cascade = [
    { icon: "⚡", title: "HIDDEN TRIGGER", sub: "A change upstream", color: C.purple },
    { icon: "◉", title: "DEPENDENCY CASCADE", sub: "Failure propagates", color: "#6F83FF" },
    { icon: "!", title: "VISIBLE SYMPTOMS", sub: "Users feel the impact", color: C.cyan },
    { icon: "🔔", title: "ALERT STORM", sub: "Noise multiplies", color: C.amber },
    { icon: "⏱", title: "OPS PRESSURE", sub: "Restore service fast", color: "#FF6079" },
  ];
  for (let i = 0; i < cascade.length; i++) {
    const item = cascade[i];
    const x = 48 + i * 246;
    addShape(s, "roundRect", x, 180, 205, 102, C.panel, item.color, 2, 12);
    addText(s, item.icon, x + 12, 196, 42, 34, 25, item.color, true, "center");
    addText(s, item.title, x + 53, 195, 140, 24, 13, item.color, true, "center");
    addText(s, item.sub, x + 20, 238, 165, 22, 12, C.white, false, "center");
    if (i < cascade.length - 1) addLine(s, x + 207, 231, x + 237, 231, "#506A84", 3, true);
  }

  addText(s, "WHAT SLOWS THE INVESTIGATION", 52, 325, 450, 24, 13, C.white, true);
  const barriers = [
    { icon: "🕸", title: "Dependency blind spots", sub: "No shared impact view", x: 52, color: C.purple },
    { icon: "◫", title: "Fragmented evidence", sub: "Signals live in different places", x: 440, color: C.cyan },
    { icon: "👥", title: "Ownership boundaries", sub: "Each team sees one layer", x: 828, color: C.amber },
  ];
  for (const b of barriers) {
    addText(s, b.icon, b.x, 374, 62, 48, 34, b.color, true, "center");
    addText(s, b.title, b.x + 76, 374, 260, 28, 20, C.white, true);
    addText(s, b.sub, b.x + 76, 410, 260, 24, 14, C.muted, false);
  }

  addShape(s, "roundRect", 52, 492, 1175, 126, C.panel2, C.cyan, 2, 14);
  addText(s, "4 TO 8 HOURS", 82, 521, 245, 44, 30, C.cyan, true, "center");
  addLine(s, 349, 513, 349, 595, "#45627D", 1.5);
  addText(s, "Most of the time goes into isolating and validating the true cause.", 390, 522, 760, 34, 23, C.white, true, "center");
  addText(s, "The fix may be quick. Finding the cause across the dependency chain is not.", 405, 568, 730, 24, 14, C.muted, false, "center");
}

// Slide 3
{
  const s = baseSlide("One controlled agentic workflow", "Technical solution", 3);
  addLabel(s, "BUILT IN THE NGINE CODER ENVIRONMENT", 58, 137, 1164, 34, C.panel2, C.cyan, 11, C.panel2);

  addText(s, "APPROVED EVIDENCE", 68, 195, 250, 22, 12, C.muted, true);
  const inputs = [
    ["DEPENDENCY GRAPH", 234, C.cyan],
    ["RAG KNOWLEDGE", 305, C.purple],
    ["LIVE MELT", 376, C.cyan],
  ];
  for (const [label, y, color] of inputs) {
    addLabel(s, label, 68, y, 220, 46, C.panel, C.white, 12, color);
    addLine(s, 288, y + 23, 348, 337, color, 1.4, true);
  }

  addShape(s, "roundRect", 350, 211, 336, 278, C.panel2, C.cyan, 2, 18);
  addText(s, "🤖", 473, 225, 90, 45, 30, C.cyan, true, "center");
  addText(s, "AI INVESTIGATION AGENT", 383, 273, 270, 30, 20, C.white, true, "center");
  addText(s, "LangGraph controls the workflow\nLangChain connects approved tools", 392, 312, 252, 54, 15, C.muted, false, "center");
  const loop = ["REASON", "USE TOOL", "INSPECT", "ADJUST"];
  for (let i = 0; i < loop.length; i++) {
    const x = 372 + (i % 2) * 148;
    const y = 389 + Math.floor(i / 2) * 48;
    addLabel(s, loop[i], x, y, 126, 35, i === 3 ? C.purple : C.panel, C.white, 10, i === 3 ? C.purple : C.cyan);
  }

  addLine(s, 686, 337, 745, 337, C.cyan, 2.2, true);
  addText(s, "SPECIALISED MODEL ROLES", 754, 195, 330, 22, 12, C.muted, true);
  const models = [
    ["KIMI", "Workflow coordination and tool routing", 232, C.cyan],
    ["DEEPSEEK V4 FLASH", "Investigation and reasoning", 308, C.purple],
    ["QWEN 3.5 122B", "Independent verification", 384, C.green],
  ];
  for (const [name, role, y, color] of models) {
    addShape(s, "roundRect", 752, y, 345, 60, C.panel, color, 1.5, 12);
    addText(s, name, 770, y + 10, 155, 22, 14, C.white, true);
    addText(s, role, 770, y + 33, 305, 18, 11, C.muted, false);
  }
  addLine(s, 1097, 337, 1133, 337, C.purple, 2.2, true);
  addLabel(s, "EVIDENCE-BACKED\nGUIDANCE", 1135, 292, 90, 90, C.cyan, C.dark, 11, C.cyan);
  addText(s, "The model chooses approved tools. Backend services control every query.", 350, 524, 747, 28, 16, C.muted, false, "center");
  addFootnote(s, "RAG: Retrieval-Augmented Generation    MELT: Metrics, Events, Logs, and Traces");
}

// Slide 4
{
  const s = baseSlide("The agent runs OODA plus Learn", "Agent-led operating loop", 4);

  addShape(s, "roundRect", 420, 144, 440, 142, "#10283D", C.cyan, 2.4, 22);
  addShape(s, "roundRect", 434, 157, 412, 116, C.panel2, C.purple, 1.2, 17);
  addText(s, "🤖", 456, 182, 70, 46, 34, C.cyan, true, "center");
  addText(s, "AI INVESTIGATION AGENT", 527, 176, 290, 32, 23, C.white, true, "center");
  addText(s, "Coordinates evidence, tools, and the next step", 526, 215, 292, 30, 14, C.muted, false, "center");
  addText(s, "CONTROLS THE WORKFLOW", 520, 251, 240, 18, 10, C.cyan, true, "center");

  addLine(s, 640, 286, 640, 315, C.cyan, 2);
  addLine(s, 138, 315, 1142, 315, "#35506A", 2);

  const stages = [
    { n: "01", title: "OBSERVE", sub: "Signals and\ndependencies", x: 48, color: C.cyan, icons: "🤖" },
    { n: "02", title: "ORIENT", sub: "Graph and\nknowledge", x: 294, color: C.purple, icons: "🤖" },
    { n: "03", title: "DECIDE", sub: "Evidence and\noptions", x: 540, color: C.cyan, icons: "🤖" },
    { n: "04", title: "ACT", sub: "Human authorises\nlive action", x: 786, color: C.amber, icons: "🤖  👤" },
    { n: "05", title: "LEARN", sub: "Outcomes improve\nfuture guidance", x: 1032, color: C.green, icons: "🤖" },
  ];
  for (const stage of stages) {
    addLine(s, stage.x + 100, 315, stage.x + 100, 348, stage.color, 2);
    addShape(s, "roundRect", stage.x, 348, 200, 205, C.panel, stage.color, 2, 16);
    addText(s, stage.n, stage.x + 14, 361, 36, 20, 12, stage.color, true);
    addText(s, stage.icons, stage.x + 50, 363, 100, 34, 24, stage.color, true, "center");
    addText(s, stage.title, stage.x + 18, 407, 164, 28, 19, C.white, true, "center");
    addText(s, stage.sub, stage.x + 18, 449, 164, 56, 14, C.muted, false, "center");
    if (stage.n !== "05") addLine(s, stage.x + 200, 450, stage.x + 238, 450, stage.color, 2, true);
  }
  addLabel(s, "AI-LED", 587, 580, 106, 34, C.cyan, C.dark, 11, C.cyan);
  addText(s, "Human judgement remains the boundary for operational action.", 358, 621, 564, 25, 16, C.white, true, "center");
  addFootnote(s, "OODA: Observe, Orient, Decide, and Act");
}

// Slide 5
{
  const s = baseSlide("More coverage without scaling manpower at the same rate", "Operational impact", 5);

  addText(s, "TODAY", 66, 155, 150, 22, 12, C.cyan, true);
  addText(s, "4 to 8", 66, 187, 270, 72, 58, C.white, true);
  addText(s, "hours to investigate a complex issue", 70, 261, 310, 52, 19, C.muted, false);
  addText(s, "Engineers search across dashboards, documents, and team boundaries before they can validate the cause.", 70, 336, 330, 92, 16, C.muted, false);

  addLine(s, 414, 172, 414, 536, "#26364B", 1.5);
  addText(s, "WITH THE AGENT", 468, 155, 260, 22, 12, C.purple, true);
  const benefits = [
    ["01", "Earlier shared context", "Affected systems, likely source, and supporting evidence in one view.", C.cyan],
    ["02", "Continuous monitoring", "Weak signals and recurring patterns can surface before escalation.", C.purple],
    ["03", "Preventive improvement", "Confirmed outcomes inform monitoring, design, and maintenance recommendations.", C.green],
  ];
  for (let i = 0; i < benefits.length; i++) {
    const [n, title, body, color] = benefits[i];
    const y = 199 + i * 112;
    addText(s, n, 468, y, 35, 22, 12, color, true);
    addText(s, title, 512, y - 2, 310, 26, 19, C.white, true);
    addText(s, body, 512, y + 31, 355, 48, 14, C.muted, false);
  }

  addShape(s, "roundRect", 915, 174, 300, 340, C.panel2, C.cyan, 2, 18);
  addText(s, "ROUTINE SYSTEM MONITORING", 944, 198, 242, 22, 11, C.cyan, true, "center");
  addText(s, "MORE", 947, 243, 236, 46, 34, C.white, true, "center");
  addText(s, "systems under monitoring", 947, 287, 236, 26, 17, C.muted, false, "center");
  addLine(s, 947, 321, 1183, 321, "#35506A", 1.2);
  addText(s, "LESS", 947, 347, 236, 46, 34, C.purple, true, "center");
  addText(s, "manpower needed to monitor them", 947, 391, 236, 46, 17, C.muted, false, "center");
  addText(s, "AI supports monitoring. People retain incident judgement and approval.", 947, 454, 236, 48, 14, C.white, true, "center");

  addLabel(s, "TARGET OUTCOME", 70, 548, 150, 38, C.cyan, C.dark, 11, C.cyan);
  addText(s, "Shorter investigations, earlier BCP activation, and fewer repeat incidents.", 240, 551, 900, 34, 21, C.white, true);
  addFootnote(s, "BCP: Business Continuity Plan");
}

// Slide 6
{
  const s = baseSlide("Capability expands only as trust is earned", "Product roadmap", 6);
  addText(s, "CURRENT MVP", 68, 143, 230, 24, 13, C.cyan, true, "center");
  addShape(s, "downArrow", 155, 170, 50, 44, C.cyan, C.cyan, 0);
  addLine(s, 118, 246, 1162, 246, "#26364B", 8);

  const stages = [
    { x: 58, n: "01", title: "FOUNDATION", color: C.cyan, items: ["Dependency graph", "RAG knowledge", "Evidence-backed Q&A", "Read-only verifier"] },
    { x: 366, n: "02", title: "LIVE INTELLIGENCE", color: C.purple, items: ["Live MELT", "Adaptive baselines", "Anomaly detection", "Teams alerts"] },
    { x: 674, n: "03", title: "LEARNING LOOP", color: C.purple, items: ["Confirmed outcomes", "Pattern recognition", "Preventive improvements", "Specialist agents"] },
    { x: 982, n: "04", title: "CONTROLLED ACTION", color: C.purple, items: ["Approved remediation", "Human authorisation", "Full audit trail", "Bounded autonomy"] },
  ];
  for (let i = 0; i < stages.length; i++) {
    const st = stages[i];
    addShape(s, "ellipse", st.x + 104, 225, 42, 42, st.color, C.navy, 2);
    addText(s, st.n, st.x + 111, 237, 28, 16, 10, C.dark, true, "center");
    addShape(s, "roundRect", st.x, 290, 266, 270, i === 0 ? C.panel2 : C.panel, st.color, 1.5, 14);
    addText(s, st.title, st.x + 18, 312, 230, 28, 16, st.color, true);
    for (let j = 0; j < st.items.length; j++) {
      addShape(s, "ellipse", st.x + 20, 362 + j * 40, 8, 8, st.color, st.color, 0);
      addText(s, st.items[j], st.x + 38, 351 + j * 40, 205, 25, 14, i === 0 ? C.white : C.muted, false);
    }
    if (i < stages.length - 1) addLine(s, st.x + 266, 425, stages[i + 1].x - 12, 425, st.color, 1.7, true);
  }
  addText(s, "Human control remains constant. Autonomy grows only after safety and reliability are proven.", 255, 591, 770, 30, 16, C.muted, false, "center");
  addFootnote(s, "MVP: Minimum Viable Product    RAG: Retrieval-Augmented Generation    MELT: Metrics, Events, Logs, and Traces");
}

// Slide 7 — closing
{
  const s = deck.slides.add();
  s.background.fill = C.navy;
  addShape(s, "ellipse", 514, 98, 252, 252, "#10283D", C.cyan, 2.5);
  addShape(s, "ellipse", 549, 133, 182, 182, C.panel2, C.purple, 1.8);
  addText(s, "🤖", 581, 174, 118, 76, 54, C.cyan, true, "center");
  addText(s, "THANK YOU", 310, 376, 660, 72, 52, C.white, true, "center");
  addLine(s, 470, 465, 810, 465, C.cyan, 3);
  addText(s, "Give engineers the right context earlier.", 250, 503, 780, 38, 27, C.white, true, "center");
  addText(s, "Let every confirmed outcome improve the next investigation.", 184, 551, 912, 42, 28, C.cyan, true, "center");
  addText(s, "System Dependency Intelligence Platform", 426, 636, 428, 22, 13, C.muted, false, "center");
}

const montage = await deck.export({ format: "png", montage: { format: "png", width: 1600, columns: 2, padding: 12, gap: 12, background: "#071421" } });
await fs.writeFile(path.join(buildDir, "montage.png"), new Uint8Array(await montage.arrayBuffer()));
for (let i = 0; i < 7; i++) {
  const slide = deck.slides.getItem(i);
  const preview = await slide.export({ format: "png", scale: 1.5 });
  await fs.writeFile(path.join(buildDir, `slide-${i + 1}.png`), new Uint8Array(await preview.arrayBuffer()));
}

const candidatePath = path.join(buildDir, "candidate.pptx");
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
  fontPolicy: {
    basis: "reference",
    families: ["Aptos"],
    referencePath: sourcePath,
    referenceSha256: "5f1844bd4bbf534fcf2bfd0de21a22298f4c637b61781c578770e74c22733ceb",
  },
  verifyArtifactToolImport: true,
  receiptPath: path.join(buildDir, "validation-r3.json"),
});

console.log(finalPath);
