import { expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { ChatSessionSelect } from "./ChatSessionSelect.js";

const sessions = [
  { sessionId: "aps", title: "What happens if APS is down?" },
  { sessionId: "blank", title: "   " },
];

function render(overrides = {}) {
  return renderToStaticMarkup(<ChatSessionSelect sessions={sessions} activeSessionId="aps"
    loading={false} busy={false} onNewChat={() => {}} onSelectSession={() => {}} {...overrides} />);
}

it("renders visible-text choices with the current chat label and a blank-title fallback", () => {
  const html = render();
  expect(html).toContain("What happens if APS is down?");
  expect(html).toContain("Untitled chat");
  expect(html).toContain('aria-current="true"');
  expect(html).toContain('aria-label="Saved conversations"');
  expect(html).not.toContain("<select");
});

it("keeps a current-session label when the session list has not returned it", () => {
  expect(render({ activeSessionId: "unlisted" })).toContain("Current conversation");
});

it("provides an empty state and disables the chooser while loading or busy", () => {
  expect(render({ sessions: [], activeSessionId: "" })).toContain("No saved chats yet");
  const loading = render({ loading: true });
  expect(loading).toContain("Loading chats");
  expect(loading).toContain('disabled=""');
  expect(render({ busy: true }).match(/disabled=""/g)).toHaveLength(2);
});
