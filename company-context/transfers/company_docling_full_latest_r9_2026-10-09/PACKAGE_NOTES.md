R9 is explicitly cumulative at the user's request after files were copied into
the wrong folder. It compiles all current Docling files, including R6's full app
baseline, R7's missing SQL context and R8's retained-volume correction. R6 already
carries the applicable production R1–R5 integration. Earlier archives remain intact.
R1 Serve/direct Python worker-image overrides and the R3–R5 second Compose file
are superseded and excluded. All 50 paths match the current company candidate and
their latest R6/R7/R8 archive version; no additional runtime behavior was introduced.

Frontend/API/hook/UI files are required together for preparation jobs and reviewed
ingestion; backend route/service/conversion/memory worker files implement those
contracts. Runtime helpers are required for host HTTP conversion and private saved
settings. Three SQL schemas support the existing app and Docling upgrade. SQL and
Neo4j build/entrypoint files support rebuilding deleted images while retaining the
same stores. compose.yaml wires all six container services to the host converter.
Exact carried-forward file names are listed in FILES_TO_COPY.txt.

The existing company app baseline and its Dockerfiles/manifests/private configuration
remain required. No unrelated historical features, tests, JSON transport filenames,
credentials, database data, model weights, binaries, installed packages or caches
are included. R9's full-package request overrides the preceding narrow-package
preference only for this compilation. Future package scope must follow the user.

Local checks: exact revision union/current-source comparison, active provider-neutral
scan, Python/shell/Compose contracts, actual frontend overlay typecheck/build and
archive checksums. Existing 21 mocked deployment/record-clearing checks and six
Linux cluster detection cases apply to the unchanged R8 scripts. Earlier basic
conversion/HTTP/frontend checks carry forward. No company build, database clearing,
migration, live upload flow or PDF/OCR was executed here. Nexus image availability,
correct checkout/private settings and existing database data need live verification.
