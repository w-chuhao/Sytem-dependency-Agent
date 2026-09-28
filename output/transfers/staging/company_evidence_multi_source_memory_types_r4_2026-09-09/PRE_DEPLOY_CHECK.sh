#!/usr/bin/env sh
set -eu
root=${1:?Usage: ./PRE_DEPLOY_CHECK.sh /path/to/live/checkout}
rg -q 'function stringIds\(value: unknown\): string\[\]' "$root/frontend/src/components/import/EvidenceImportPanel.tsx"
rg -q 'const nextPromotionSystemIds: string\[\]' "$root/frontend/src/components/import/EvidenceImportPanel.tsx"
echo 'R4 preflight passed.'
