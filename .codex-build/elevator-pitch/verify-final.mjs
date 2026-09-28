import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, PresentationFile } from "@oai/artifact-tool";

const finalPath = "C:/Users/86159/Documents/HTX/system_dependency/slides/output/system-dependency-elevator-pitch-revised-r3.pptx";
const outDir = "C:/Users/86159/Documents/HTX/system_dependency/.codex-build/elevator-pitch/final-render-r3";
await fs.mkdir(outDir, { recursive: true });
const deck = await PresentationFile.importPptx(await FileBlob.load(finalPath));
for (let i = 0; i < 7; i++) {
  const slide = deck.slides.getItem(i);
  const png = await slide.export({ format: "png", scale: 1.5 });
  await fs.writeFile(path.join(outDir, `slide-${i + 1}.png`), new Uint8Array(await png.arrayBuffer()));
}
const montage = await deck.export({ format: "png", montage: { format: "png", width: 1600, columns: 2, padding: 12, gap: 12, background: "#071421" } });
await fs.writeFile(path.join(outDir, "montage.png"), new Uint8Array(await montage.arrayBuffer()));
const snapshot = await deck.inspect({ kind: "deck,slide,textbox,shape", maxChars: 12000 });
await fs.writeFile(path.join(outDir, "inspect.ndjson"), snapshot.ndjson, "utf8");
console.log(outDir);
