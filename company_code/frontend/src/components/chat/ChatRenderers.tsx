import type { GraphChatResult, LongTermMemoryJobReference, MemoryWriteResult } from "../../graph/types.js";

/**
 * Renders primitive values in a readable chat-data format.
 */
function renderPrimitive(value) {
  if (typeof value === "boolean") {
    return value ? "true" : "false";
  }

  if (value === null || value === undefined || value === "") {
    return "-";
  }

  return String(value);
}

/**
 * Recursively renders arrays, objects, and primitives returned by graph chat.
 */
export function renderValue(value, keyPrefix = "value") {
  if (Array.isArray(value)) {
    if (value.length === 0) {
      return <div className="status">No items returned.</div>;
    }

    if (value.every(item => typeof item !== "object" || item === null)) {
      return (
        <ol className="chat-list">
          {value.map((item, index) => (
            <li key={`${keyPrefix}-${index}`}>{renderPrimitive(item)}</li>
          ))}
        </ol>
      );
    }

    return (
      <div className="chat-card-grid">
        {value.map((item, index) => (
          <div className="chat-data-card" key={`${keyPrefix}-${index}`}>
            {renderValue(item, `${keyPrefix}-${index}`)}
          </div>
        ))}
      </div>
    );
  }

  if (value && typeof value === "object") {
    const entries = Object.entries(value);
    if (entries.length === 0) {
      return <div className="status">No fields returned.</div>;
    }

    return (
      <dl className="chat-detail-list">
        {entries.map(([key, entryValue]) => (
          <div className="chat-detail-row" key={`${keyPrefix}-${key}`}>
            <dt>{key}</dt>
            <dd>{renderValue(entryValue, `${keyPrefix}-${key}`)}</dd>
          </div>
        ))}
      </dl>
    );
  }

  return <span>{renderPrimitive(value)}</span>;
}

/**
 * Renders inline code and bold markdown in chat answers.
 */
function renderInlineMarkdown(text) {
  return String(text || "")
    .split(/(`[^`\n]+`|\*\*[^*\n]+\*\*)/g)
    .filter(Boolean)
    .map((part, index) => {
      if (part.startsWith("**") && part.endsWith("**")) {
        return <strong key={index}>{part.slice(2, -2)}</strong>;
      }

      if (part.startsWith("`") && part.endsWith("`")) {
        return <code key={index}>{part.slice(1, -1)}</code>;
      }

      return <span key={index}>{part}</span>;
    });
}

/**
 * Builds markdown blocks.
 */
function buildMarkdownBlocks(markdown) {
  const normalizedMarkdown = String(markdown || "")
    .replace(/\r/g, "")
    .replace(/\s+(\*\*[^*]+\*\*)\s+\*\s+/g, "\n$1\n- ")
    .replace(/\s+\*\s+(?=\S)/g, "\n- ");
  const lines = normalizedMarkdown.split("\n");
  const blocks = [];
  let paragraph = [];
  let list = null;

  function flushParagraph() {
    if (paragraph.length === 0) return;
    blocks.push({ type: "paragraph", text: paragraph.join(" ") });
    paragraph = [];
  }

  function flushList() {
    if (!list) return;
    blocks.push(list);
    list = null;
  }

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) {
      flushParagraph();
      flushList();
      continue;
    }

    const heading = line.match(/^(#{1,4})\s+(.+)$/);
    if (heading) {
      flushParagraph();
      flushList();
      blocks.push({ type: "heading", text: heading[2] });
      continue;
    }

    const unordered = line.match(/^[-*]\s+(.+)$/);
    const ordered = line.match(/^\d+\.\s+(.+)$/);
    if (unordered || ordered) {
      flushParagraph();
      const type = ordered ? "ordered-list" : "unordered-list";
      const item = ordered ? ordered[1] : unordered[1];

      if (!list || list.type !== type) {
        flushList();
        list = { type, items: [] };
      }

      list.items.push(item);
      continue;
    }

    flushList();
    paragraph.push(line);
  }

  flushParagraph();
  flushList();
  return blocks;
}

/**
 * Renders parsed markdown blocks as chat-safe React elements.
 */
export function renderMarkdown(markdown) {
  return buildMarkdownBlocks(markdown).map((block, index) => {
    if (block.type === "heading") {
      return <h4 key={index}>{renderInlineMarkdown(block.text)}</h4>;
    }

    if (block.type === "unordered-list") {
      return (
        <ul key={index}>
          {block.items.map((item, itemIndex) => (
            <li key={itemIndex}>{renderInlineMarkdown(item)}</li>
          ))}
        </ul>
      );
    }

    if (block.type === "ordered-list") {
      return (
        <ol key={index}>
          {block.items.map((item, itemIndex) => (
            <li key={itemIndex}>{renderInlineMarkdown(item)}</li>
          ))}
        </ol>
      );
    }

    return <p key={index}>{renderInlineMarkdown(block.text)}</p>;
  });
}

function memoryTitles(items: Array<MemoryWriteResult | LongTermMemoryJobReference>) {
  const titles = items
    .map(item => String(item?.title || item?.memoryType || "long-term memory").trim())
    .filter(Boolean);
  return titles.length ? titles.map(title => `\`${title}\``).join(", ") : "`long-term memory`";
}

/**
 * Builds the same memory write status text used by the Telegram reply formatter.
 */
export function getMemoryWriteStatusText(result?: GraphChatResult | null) {
  const writeResults = Array.isArray(result?.memoryWriteResults) ? result.memoryWriteResults : [];
  if (writeResults.length > 0) {
    const accepted = writeResults.filter(item => item?.accepted);
    if (accepted.length > 0) {
      return `Memory queued for indexing: ${memoryTitles(accepted)}.`;
    }

    const rejected = writeResults.find(item => item && item.accepted === false);
    if (rejected) {
      const reason = String(rejected.reason || "backend validation rejected the proposal").trim();
      return `Memory was proposed but not stored: ${reason}`;
    }
  }

  const queuedJobs = (Array.isArray(result?.memoryReferences) ? result.memoryReferences : []).filter(
    item => item?.type === "long_term_memory_job"
  );
  if (queuedJobs.length > 0) {
    return `Memory queued for indexing: ${memoryTitles(queuedJobs)}.`;
  }

  return "";
}
