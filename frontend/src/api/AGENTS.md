# Frontend API client map

`graphApi.ts` calls graph/system endpoints, `evidenceApi.ts` handles upload and
evidence endpoints, `aiApi.ts` handles chat/AI calls, and `fetchJson.ts` shares
request/error handling. Follow the calling hook or component to understand the
user action before changing a client.

Keep provider credentials and database access out of browser code. Preserve
response IDs and error shapes consumed by graph selection and import UI.
