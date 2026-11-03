import { afterEach, expect, it, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { useGraphChat } from "./useGraphChat.js";

afterEach(() => vi.unstubAllGlobals());

function renderStoredChat(history: string) {
  const values = new Map([
    ["systemDependencyUserId", "local-user"],
    ["systemDependencyGraphChatSessionId", "session-123"],
    ["systemDependencyGraphChatHistory", history]
  ]);
  vi.stubGlobal("localStorage", {
    getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => values.set(key, value)
  });
  let restored;
  function Probe() {
    restored = useGraphChat().chatProps;
    return null;
  }
  renderToStaticMarkup(<Probe />);
  return restored;
}

it("restores the active session and conversation when the chat remounts", () => {
  const history = [{ role: "user", message: "AUTH-SVC recovered after restart" }];
  const restored = renderStoredChat(JSON.stringify(history));
  expect(restored.activeSessionId).toBe("session-123");
  expect(restored.chatHistory).toEqual(history);
});

it("opens safely when cached history is malformed", () => {
  expect(renderStoredChat("{broken").chatHistory).toEqual([]);
  expect(renderStoredChat("{}").chatHistory).toEqual([]);
});

it("bounds restored browser history", () => {
  const history = Array.from({ length: 120 }, (_, i) => ({ role: "user", message: `Message ${i}` }));
  const restored = renderStoredChat(JSON.stringify(history));
  expect(restored.chatHistory).toHaveLength(100);
  expect(restored.chatHistory[0].message).toBe("Message 20");
});
