const path = require("path");
const pptxgen = require("pptxgenjs");

const outputPath = path.resolve(__dirname, "..", "ai-agent-architecture-slide.pptx");
const imagePath = "C:\\Users\\86159\\.codex\\generated_images\\019e3de6-5ad2-77b2-8c84-227262775e02\\ig_0537d68d045a06c3016a0bd7c0f18c8191987ec0e5c12d447c.png";

const pptx = new pptxgen();
pptx.layout = "LAYOUT_WIDE";
pptx.author = "Codex";
pptx.subject = "AI agent architecture";
pptx.title = "AI Agent to Neo4j Architecture";
pptx.company = "HTX System Dependency Project";
pptx.lang = "en-US";
pptx.theme = {
  headFontFace: "Aptos Display",
  bodyFontFace: "Aptos",
  lang: "en-US"
};
pptx.defineLayout({ name: "CUSTOM_WIDE", width: 13.333, height: 7.5 });
pptx.layout = "CUSTOM_WIDE";

const slide = pptx.addSlide();
slide.background = { color: "F7F8FC" };

slide.addShape(pptx.ShapeType.rect, {
  x: 0,
  y: 0,
  w: 13.333,
  h: 0.18,
  fill: { color: "3418C9" },
  line: { color: "3418C9" }
});

slide.addText("AI Agent Architecture: Prompt to Grounded Graph Answer", {
  x: 0.45,
  y: 0.32,
  w: 9.9,
  h: 0.38,
  fontFace: "Aptos Display",
  fontSize: 22,
  bold: true,
  color: "15122D",
  margin: 0
});

slide.addText("High-level interaction between frontend chat, backend orchestration, Gemini, graph services, and Neo4j.", {
  x: 0.47,
  y: 0.76,
  w: 9.7,
  h: 0.24,
  fontFace: "Aptos",
  fontSize: 9.5,
  color: "73728B",
  margin: 0
});

slide.addShape(pptx.ShapeType.roundRect, {
  x: 10.65,
  y: 0.36,
  w: 2.22,
  h: 0.42,
  rectRadius: 0.08,
  fill: { color: "EAFBF7" },
  line: { color: "B9EFE2", transparency: 0 },
});

slide.addText("Read-only graph agent", {
  x: 10.83,
  y: 0.48,
  w: 1.84,
  h: 0.12,
  fontFace: "Aptos",
  fontSize: 8,
  bold: true,
  color: "137C60",
  align: "center",
  margin: 0
});

slide.addShape(pptx.ShapeType.roundRect, {
  x: 0.42,
  y: 1.12,
  w: 12.48,
  h: 5.72,
  rectRadius: 0.12,
  fill: { color: "FFFFFF" },
  line: { color: "DDE1F0" },
  shadow: { type: "outer", color: "32277E", opacity: 0.10, blur: 2, angle: 45, distance: 1 }
});

slide.addImage({
  path: imagePath,
  x: 0.64,
  y: 1.29,
  w: 12.04,
  h: 5.38,
  sizingCrop: false
});

slide.addText("Key control points: approved tools only -> Neo4j read path -> verifier checks unsupported claims before the frontend displays answer and graph highlights.", {
  x: 0.55,
  y: 7.05,
  w: 12.2,
  h: 0.22,
  fontFace: "Aptos",
  fontSize: 8.5,
  color: "4D4B63",
  margin: 0
});

slide.addNotes(`This slide explains the AI chatbot architecture at a high level.

Narration:
- The user prompt starts in the frontend chat UI and is sent to the backend API.
- The backend AI agent orchestrator builds prompts, lets Gemini choose approved read-only graph tools, and records a tool trace.
- Graph services are the only layer that talks to Neo4j, and the chatbot path does not perform direct database writes.
- The verifier model checks the draft answer against the tool trace and graph data before the answer is returned to the frontend.`);

pptx.writeFile({ fileName: outputPath });
