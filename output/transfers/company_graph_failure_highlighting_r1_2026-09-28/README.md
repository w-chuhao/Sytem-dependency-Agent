# Graph failure highlighting — R1

Date: 2026-09-28  
Scope: frontend-only graph-state visualization correction.

## Revision and prerequisites

This is `R1`, the first revision in the graph failure-highlighting family.
It is a narrow additive overlay, not a cumulative repository package. It has
no earlier R revisions or code-transfer prerequisites, but it must be compared
with the live company checkout before copying because the checkout may contain
newer frontend work.

## Change

- Marks the investigated failed system with the explicit `down` graph state.
- Renders the down system in strong red.
- Renders downstream affected systems and possible upstream root causes in
  amber so they are visually distinct from the failed system.
- Leaves graph IDs, API responses, traversal behavior, and query results
  unchanged.

## Included files

- `frontend/src/graph/status.ts`
- `frontend/src/graph/stylesheet.ts`
- `frontend/src/styles/theme.css`
- `README.md`
- `PRE_DEPLOY_CHECK.sh`
- `MANIFEST.sha256`

No test files, backend files, configuration, `.env`, secrets, certificates,
migrations, data, Compose files, or named-volume changes are included.

## Apply

1. Extract the ZIP outside `/home/coder/projects/cs-innovation`.
2. Verify the archive from its extracted root:

   ```sh
   sha256sum -c MANIFEST.sha256
   ```

3. Compare the three production files with the live checkout and merge any
   newer live changes. Do not overwrite newer company work blindly.
4. Copy or merge the three production files into the same relative paths.
5. Run the preflight against the live checkout:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

6. Rebuild and recreate only the frontend:

   ```sh
   cd /home/coder/projects/cs-innovation
   docker compose build --no-cache frontend
   docker compose up -d --force-recreate --no-deps frontend
   ```

Do not add `-v`, prune volumes, or replace `.env`, credentials, certificates,
or TLS settings.

## Verify

1. Run an impact analysis for a system treated as down.
2. Confirm that the down system is strong red.
3. Confirm that downstream affected systems are amber, not red.
4. Run a root-cause analysis and confirm that the investigated failed system
   remains strong red while possible upstream causes are amber.
5. Confirm node selection, inspection, graph fitting, and result counts still
   work.

Local source verification before packaging: 7 Vitest tests passed, TypeScript
typecheck passed, and the Vite production build passed. The existing large
bundle-size warning remains non-blocking.
