# Import systems and dependencies from CSV

This guide explains the current local application in `backend/` and `frontend/`.
Check the live company checkout before assuming it has the same behavior.
Graph CSV import uses deterministic parsing, validation and Neo4j writes. It
does not call AI, create embeddings or use the uploaded-evidence search pipeline.

This is just a very simple model I came up with, I know that the actual systems are more
complicated than this please feel free to add more

## Try the sample

Use [sample-dependencies.csv](sample-dependencies.csv). It contains fictional
systems with an `explanation` column beside each row. The first four data rows
are valid against an empty graph without first creating nodes. After two blank
rows, a labeled section contains deliberately invalid examples and corrections.

**The complete file is a teaching example and will fail validation.** Blank
rows do not end an import. Delete the `BAD EXAMPLES BELOW` separator and every
row below it before applying. Keeping the header and first four data rows is
enough; the extra `explanation` column can remain because the importer ignores
it. Notes in that column are for readers and are not stored as graph properties
or retained in preview-generated editable CSV.

1. Open the application's CSV import screen.
2. Load the complete file to explore validation, or load a copy containing only
   the header and first four data rows for a successful import.
3. Select **Preview import**. Review names, resolved targets, types and arrows.
   Compare any deliberate errors with the explanations in the original CSV.
4. Remove the bad-example separator and all bad rows, then preview again.
   Correct any remaining issues. Select **Apply edited rows** to submit preview edits, or
   **Apply import** to submit the CSV content box.
5. Inspect the resulting graph after a successful apply.

On an empty graph, the four valid rows create five systems and three relationships:

```text
System A --PostgreSQL, true--> System B
System B --HTTPS, true--> System C
System D --OIDC, false--> System B
System E (standalone node)
```

The System A row reuses System B declared as a source later in the file.
System C is created from a typed target. System E demonstrates a node-only row.
The file uses names only; the importer generates IDs internally. If these names
already exist, the import reuses them and updates the matching dependency edges;
preview against the intended graph before applying.

## Columns and file format

```csv
source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate
```

| Column | Rule |
| --- | --- |
| `source_node_name` | Required source name. Used to match an existing system or create a new one. |
| `source_node_type` | Required: `Internal` or `External`. For an existing source, use its stored type. |
| `target_node_name` | Target name. Leave blank for a node-only row. |
| `target_node_type` | `Internal` or `External` when supplied. Required to create an unknown target, but optional when resolving an existing or already planned target. |
| `protocol` | Nonempty communication protocol for a dependency, such as `HTTPS`, `PostgreSQL` or `OIDC`. No protocol allowlist is enforced. Must be blank for a node-only row. |
| `propagate` | `true` or `false` for a dependency. Must be blank for a node-only row. |

- Use comma-separated UTF-8 text with a header row. A leading UTF-8 BOM is supported.
- Column order is flexible. Headers are lowercased, trimmed and have runs of
  punctuation or spaces converted to underscores; `Source Node Name` works.
- Cells are trimmed. Completely empty rows are ignored.
- Unrecognized columns such as `explanation` are ignored. A row containing only
  an explanation is still a nonempty row and fails required-field validation;
  CSV has no supported comment-row or end-of-import marker.
- Quote values containing commas, quotes or line breaks using standard CSV
  quoting; double embedded quotes inside quoted values.
- Type and boolean text is case-insensitive. `INTERNAL` and `TRUE` work;
  `yes`, `no`, `1` and `0` are invalid boolean values.
- Missing cells become blank. Extra cells beyond the header width are ignored.
  Use unique, recognized headers; there is no strict header-schema check.
- Node-only rows must leave target name, target type, protocol and propagate blank.

## What to fill in for each situation

Supply the source name and type for both new and existing systems. You do
not need an ID column in your file.

| Situation | Source fields to fill in | Target and dependency fields to fill in |
| --- | --- | --- |
| Add a new system without a dependency | `source_node_name` and `source_node_type`. | Leave all four fields blank. |
| Reference an existing system without adding a dependency | Its name and matching type. | Leave all four fields blank. This reuses the system. |
| Add a dependency from an existing source | Its name and matching type. | Fill in `target_node_name`, `protocol` and `propagate`. Add `target_node_type` if the target is new. |
| Add a dependency from a new source | Its name and type. | Fill in `target_node_name`, `protocol` and `propagate`. Add `target_node_type` if the target is new. |
| Target a system declared as a source elsewhere in the same file | Use the applicable source fields above. | Use that system's name as `target_node_name`; its target type can be blank. Include `protocol` and `propagate`. The source declaration can appear later in the file. |

### Example: add only a new system

```csv
source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate
System A,Internal,,,,
```

This creates System A if its name does not already match a system. Its internal
ID is generated automatically, normally as `system-a`.

### Example: use an existing source and existing target

Assume System A and System B already exist, with System A typed Internal:

```csv
source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate
System A,Internal,System B,,PostgreSQL,true
```

Both systems are matched by name. The existing target's type can be blank.
This adds or updates the dependency from System A to System B.

### Example: create both systems and their dependency together

```csv
source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate
System A,Internal,System B,Internal,PostgreSQL,true
```

Both new systems need types. You do not need to import them in separate steps
before adding the relationship. If only the target is new, use the existing
source's name and type and fill in the new target's type.

In every case, preview the file, check the resolved systems and any issues,
then explicitly apply the import. Preview alone does not create systems.

## Dependency direction and propagation

Each dependency becomes `(source:System)-[:AFFECTS]->(target:System)`.
The target may be affected when the source fails, degrades or changes.

For example, if an application depends on a database, put the database in the
source column and the application in the target column. The arrow follows
potential impact from database to application.

`propagate=false` does not remove the direct dependency. Direct targets still
appear in impact results. A multi-hop impact path is accepted only when every
relationship along that path permits propagation. Legacy relationships missing
the property are treated as `true` by the traversal queries.

## How names are matched

Use system names in your CSV. The application generates stable IDs internally
for graph relationships; you do not need to fill them in.

| Supplied system name | Name matching key | Generated internal ID if available |
| --- | --- | --- |
| `System A` | `systema` | `system-a` |
| `SYSTEM_A` | `systema` | `system-a` |
| `system-a` | `systema` | `system-a` |
| `System B` | `systemb` | `system-b` |
| `System C` | `systemc` | `system-c` |

**The first three spellings match the same system**, for both sources and
targets. System B and System C have different matching keys and are separate
systems. Matching ignores capitalization, spaces and punctuation. Use one
consistent spelling in normal imports.

A target type does not force creation of a separate node when the normalized
name already matches. Adding multiple spellings of System A as node-only rows
in one file produces duplicate-row errors rather than creating separate nodes.

A matched system keeps its stored ID, although importing a source by name can
update its displayed spelling. A substantially different source name can be
treated as a new system if no name matches. CSV import is not a rename workflow.

## How source identity is resolved

1. A supplied source ID is matched case-insensitively against existing IDs.
   If found, the stored ID, name and type are used. This is an unambiguous
   selection of that system, rather than a request to rename or retype it.
2. Otherwise, the source name is matched against existing and planned source
   names using a normalized comparison key.
3. A matching name reuses the node. A conflicting supplied type blocks apply.
4. If no name matches, a new source is planned. Similar existing names produce
   a warning but do not automatically redirect the source.

Name normalization lowercases and removes everything except ASCII letters
`a-z` and digits `0-9`. `System A`, `system-a` and `SYSTEM_A` therefore
match. Accents and non-Latin characters are removed rather than transliterated;
names made only of such characters can collapse to the same comparison key.

New IDs normally use a lowercase, hyphen-separated name slug, for example
`system-a`. Collisions receive suffixes such as `-2` and `-3`; an empty
slug falls back to `system`. A supplied unused source ID is preserved when a new
source is created. If the name already matches a node, its existing ID is reused.

All sources in the file are planned before targets are resolved. A dependency
can therefore reference a source declared later in the same CSV.

## How target names are resolved

Targets use name resolution; the canonical format has no stable target-ID column.

1. An exact normalized name match reuses an existing or planned node.
2. If there is no exact match and a target type is supplied, a new target is
   planned. This explicit creation instruction takes priority over fuzzy matching.
3. If the type is blank, the importer looks for names within two character edits
   of the normalized target. Exactly one candidate is automatically selected.
4. Multiple typo candidates block apply and appear as candidates in preview.
5. If there are no typo candidates, substring matches require correction rather
   than automatic selection. If no match exists, a target type is required.

A target type conflicting with the resolved node's stored type blocks apply.
An earlier newly created target is available to later target rows in the file.
For predictable results, use complete, exact target names and inspect any
automatic typo resolution before applying.

## Duplicate rows and existing graph data

- The same resolved source-to-target pair may appear only once per file, even
  if the rows specify different protocols or propagation values.
- Repeated node-only rows for the same source are also rejected.
- A node-only row and dependency rows using that source are allowed together.
- Reimporting an existing directed pair updates its `protocol` and `propagate`.
  Protocol is a relationship property, not part of its merge identity.
- Source nodes are upserted by stable ID. Name-based reuse can update their
  displayed name spelling or punctuation. Existing-ID selection preserves the
  stored identity values.
- The import adds or updates data; it does not replace the graph or delete
  nodes and edges missing from the file.
- The write queries remove deprecated properties on touched records: node
  `displayName`, `tier`, `componentKind`, `ownerDomain`, `environment`, and edge
  `label`, `protocal`, `interactionType`, `impact`, `reason`.

## Preview, validation and apply behavior

Preview and apply run the same parsing and validation path against the graph
catalog available at request time. Preview does not reserve IDs or names.
Any row issue blocks every write in that request; warnings alone do not block it.
Valid rows are not selectively imported around invalid ones.

Preview shows row-level issues and resolution candidates. Rows with issues are
displayed first, five per page; edited submissions preserve the original row
order. Selecting an existing source from the dropdown carries its stable ID.
Edited rows are serialized and validated again when submitted.

**Apply import** submits the CSV text box. **Apply edited rows** submits the
preview's edited fields. Use the latter after editing preview controls.
**Remove file** clears the loaded input and preview; it does not undo graph writes.

The recommended operator workflow is preview, correct, then explicitly apply.
The current UI and API allow apply without a prior preview. The apply request
still validates the entire batch before writing.

Validation blocking is not a database rollback guarantee. The importer writes
nodes first, then edges, through separate repository calls. A database failure
midway can leave partial changes. Inspect the graph before retrying after a
failure. A header-only file has zero data rows and produces no writes.

## Common validation issues

| Issue | Correction |
| --- | --- |
| Missing source name | Supply the source system name. |
| Invalid source or target type | Use `Internal` or `External`; do not use tier or component kind as type. |
| Target type required for a new target | Supply its type, or correct the name to match the intended existing system. |
| Ambiguous or partial target match | Replace the target with its full intended name and preview again. |
| Existing type conflicts with CSV | Check the selected system and correct the CSV type. Import is not a type-change workflow. |
| Missing protocol | Supply a communication protocol for the dependency. |
| Missing or invalid propagate | Supply `true` or `false`. |
| Target fields on a node-only row | Clear target type, protocol and propagate, or supply the intended target name. |
| Duplicate dependency row | Keep one row for each directed pair, choosing the intended protocol and propagation value. |
| Duplicate standalone row | Keep one node-only row per normalized source name. A node-only row and dependency rows for that source may coexist. |

### Bad examples in the sample CSV

Each row in the bottom section explains its own error and correction. The cases
cover a missing source name, invalid source and target types, an unknown target
without a type, a missing protocol, invalid or missing propagation, each forbidden
field on a node-only row, a duplicate directed pair, a conflicting source type,
and a duplicate standalone row. The duplicate and conflict examples refer to
the valid rows at the top; preview them together to reproduce those errors.

The unknown-target example assumes an empty graph. Against existing data, name
resolution may find a match; always inspect the resolved target in preview.
The separator itself contains only an explanation, so it also fails required-field
validation if retained. No valid rows are written while any of these errors remain.

## API and legacy compatibility

`POST /api/import/csv` accepts JSON containing `csvText`, optional `filename`,
and boolean `apply` (default `false`). Use an actual JSON boolean for `apply`.
It also accepts UTF-8 `text/csv` or `text/plain` with query parameters
`filename` and `apply=true` for apply mode. Filename is informational.

Responses include mode, parsed/imported/skipped counts, validation and warning
flags, editable CSV, and per-row mappings, issues, warnings and persistence
results. Preview's imported count is zero; its skipped count includes all rows
because none were written. Validation issues are returned in this result, so
inspect `hasValidationErrors` rather than assuming HTTP success means import.

Some transitional aliases still work, including `source_display_name`,
`source_system_type`, `target_display_name`, `target_system_type`,
`communication_protocol` and `cascade`. Legacy `target_system_id` is read as a
target name candidate, not looked up as a stable ID. Deprecated metadata such as
tier, owner, interaction type, impact and reason is not imported. Use the
canonical headers in the sample for new files.

## Implementation references

- [Parser, validation, resolution and persistence](../../backend/app/services/csv_import/csv_import_service.py)
- [Canonical headers and normalization](../../backend/app/services/csv_import/csv_import_fields.py)
- [HTTP endpoint](../../backend/app/api/import_routes.py)
- [Neo4j merge and traversal queries](../../backend/app/repositories/graph_queries.py)
- [Neo4j repository](../../backend/app/repositories/neo4j_graph_repository.py)
- [Frontend import state and actions](../../frontend/src/hooks/useCsvImport.ts)
- [Import buttons and input](../../frontend/src/components/import/CsvImportPanel.tsx)
- [Importer tests](../../backend/tests/test_csv_import_service.py)

Some older graph documentation and importer docstrings describe a five-column
format. The current contract includes `protocol` and supports optional
`source_system_id` for compatibility. The six-column sample here omits it;
preview-generated editable CSV may still include it internally.
