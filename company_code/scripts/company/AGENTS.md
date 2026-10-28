# Company operator script map

`fresh-setup.sh` coordinates retained-store setup;
`docling-runtime.sh` manages the host Docling process;
`docling_runtime/` contains its installer, manager, smoke check and setup
helpers. `compose.sh` and `docling-deploy.sh` are operator wrappers.

Read `../../../handover/initial-setup.md` or
`../../../handover/future-changes.md` for when to run commands. Check script
help, the live checkout and named volumes before invoking a setup, clear or
rebuild path. Do not treat a reference script as proof of live behavior.
