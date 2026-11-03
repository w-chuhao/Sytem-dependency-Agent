# Chat-Ops Channel Roadmap


External messaging channels should be treated as thin delivery and input
adapters over the same backend services used by the web app. The current
repository includes a Telegram adapter layer:

```text
backend/app/api/telegram_routes.py
backend/app/services/telegram/telegram_client.py
backend/app/services/telegram/telegram_service.py
backend/app/services/telegram/telegram_polling_worker.py
backend/app/telegram_polling.py
```

Telegram is suitable for personal or small-team alerts, suggestions, and
dependency queries because it is free to start and has a simple HTTP-based bot
API.

Implemented Telegram boundary:

- `POST /api/telegram/webhook` receives Telegram webhook updates
- `python -m app.telegram_polling` runs the polling worker from the backend
  package
- `TelegramBotService` delegates supported user messages to `GraphChatService`
- `TelegramBotClient` owns Telegram API calls when `TELEGRAM_BOT_TOKEN` is set

Near-term Telegram capabilities should continue to:

- receive deterministic alerts or risk suggestions from the backend
- accept short user queries such as impacted systems, possible root causes, or
  recent risk signals
- call the same FastAPI/LangGraph graph-chat services or a channel-specific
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
