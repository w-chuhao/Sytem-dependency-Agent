# Export the requested skill for OpenCode

Export only the skill the user names, from its existing skill directory. This
local company skill owns packaging guidance; that does not make it the export
target. The former local workflow skill is retired; its historical OpenCode
export does not establish a current local export source.

## Clean archive layout

Use `.opencode/skills/<name>/SKILL.md` and that skill's required references,
scripts and assets. Retain its workflow behavior, adapt explicit invocation to
"Use the <name> skill", and omit Codex-only `agents/openai.yaml`. Include required
`name` and `description` frontmatter with a matching directory name; use
`compatibility: opencode` in the exported copy. Keep the local Codex skill intact.

Do not add company context, snapshots, handover, unrelated skills, FILES_TO_COPY,
checksums, manifests, installers or export helpers. Verify archive integrity and
reference paths locally. Add a concise root README.md only if commands or setup
instructions are needed. Do not add a README just to repeat an obvious file copy.

## Optional local packaging helper

Run from this repository root with Python 3:

```text
python .codex/skills/company-code-context/scripts/export_workflow.py --skill <existing-skill-directory> --output <local-output-zip>
```

The `--skill` argument is required. The helper writes only the selected skill,
omits its Codex metadata and caches, adapts explicit dollar-name mentions, and
verifies the resulting ZIP. Review exported wording and any product-specific
tool dependencies; text conversion alone cannot establish runtime compatibility.
To include necessary command/setup instructions, author a short local Markdown
file and pass `--readme <path-to-that-file>`. It is copied as root README.md.
No copy lists or checksum files are generated. The helper needs only Python's
standard library and is never automatically added to another skill's export.

## Manual installation

Unzip into a separate local folder, then copy/paste the files under
`.opencode/skills/<name>/` into the same relative paths in remote NGINe Coder.
The user cannot copy ZIPs into Coder; do not require remote upload or unzip.
Enable hidden-folder display locally to see `.opencode`. Compare existing files
before replacing them and keep any instruction README local.

Start OpenCode in the Coder project and say "Use the <name> skill". Skill-only
installation needs no app rebuild, container restart or database operation.
External context referenced by a skill is not implicitly bundled; report missing
inputs only when needed. Local format checks do not establish remote discovery.
