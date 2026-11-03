# Multi-hub graph overview transfer

Copy the archive contents into the root of the target repository, preserving
the included `frontend/` paths. The archive contains only the graph-layout
implementation, its test, and the affected UI files.

The package files are included as `frontend-package.json.txt` and
`frontend-package-lock.json.txt` because `.json` attachments may be blocked.
Copy each text file's complete content into the corresponding target file:

```text
frontend-package.json.txt      -> frontend/package.json
frontend-package-lock.json.txt -> frontend/package-lock.json
```

On the target machine, run:

```bash
cd frontend
npm install
npm test
npm run typecheck
npm run build
```

Then rebuild and recreate the frontend container:

```bash
cd ..
docker compose build --no-cache frontend
docker compose up -d --force-recreate frontend
```

The graph now opens in **Clustered overview** mode with the highest-degree
system as the primary centre and nearby satellite hub clusters. Use **Full
graph** to return to the previous concentric topology. AI chat remains
responsible for requesting direct or bounded-depth dependency context; no graph
hop selector was added.
