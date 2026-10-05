# Evidence multi-source TypeScript correction — R4

Additive frontend-only correction requiring R1, R2, R3, and the R5
classification overlay. It normalizes untyped child-source system-ID arrays to
string arrays before React state updates, fixing the `unknown[]` compiler error.

Included: `frontend/src/components/import/EvidenceImportPanel.tsx` and
`PRE_DEPLOY_CHECK.sh`. No tests are included.

Extract outside the live checkout, compare and merge the panel deliberately,
then run `./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation` and rebuild
the frontend. Do not replace `.env`, certificates, or volumes.
