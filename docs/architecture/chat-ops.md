# Chat-Ops Channel Roadmap


External messaging channels should be treated as thin delivery and input
adapters over the same backend services used by the web app. The next MVP
channel should be a Telegram bot because it is free to start, has a simple
HTTP-based bot API, and is suitable for personal or small-team alerts,
suggestions, and dependency queries.

Near-term Telegram bot capabilities:

- receive deterministic alerts or risk suggestions from the backend
- accept short user queries such as impacted systems, possible root causes, or
  recent risk signals
- call the same FastAPI/LangGraph graph-chat endpoint or a channel-specific
  backend facade
- return concise text plus stable references to systems, incidents, or evidence
- preserve read-only graph behavior unless a future confirmed action flow is
  explicitly designed

Microsoft Teams is feasible later and should be treated as an enterprise
chat-ops channel. Teams can support conversational bots, notification bots,
command bots, and workflow bots, but it usually adds more setup around app
registration, tenant permissions, installation scopes, and enterprise identity.
The platform should therefore keep channel-specific code behind adapters so
Telegram can be replaced or complemented by Teams without rewriting graph,
alerting, memory, or AI orchestration logic.

Suggested channel boundary:

```text
Telegram or Teams webhook/activity
  -> channel adapter
  -> backend channel service
  -> graph, alert, incident, memory, or LangGraph tools
  -> normalized response
  -> channel formatter
```

Channel adapters should not contain dependency traversal, incident scoring, or
AI prompt logic. They should authenticate the sender, normalize the incoming
message, map the channel user or chat to an internal user/session identity,
call backend services, and format the response for that channel.
