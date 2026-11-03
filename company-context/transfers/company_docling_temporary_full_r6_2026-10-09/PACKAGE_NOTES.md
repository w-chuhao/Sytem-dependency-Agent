R6 supersedes the R5 two-file Compose setup.
All prior Docling production integration remains cumulative except compose.docling.yaml:
its service/environment changes are merged into compose.yaml and it is not shipped.
The eleven changed/new production paths are named in README; full paths in FILES_TO_COPY.
Complete 2560-dimension memory/evidence schemas and company Neo4j bootstrap files are
included because an empty database cannot use the upgrade-only deployment script.
The existing private configuration, whole repository baseline and infra/sql build
context remain prerequisites. No fabricated replacement for the missing SQL image
or company Nexus/CA settings is provided. Dependencies, weights, installed packages,
JSON transport filenames, tests, credentials and private data are excluded.

R6 setup uses a nonblocking deployment lock, validates exact deletion targets and
external users before reset, and resumes initialization without repeating reset.
Reset explicitly destroys project data; it is separate from Docling runtime recovery
and from normal code changes. Shared backend image and exact volume names retained.
Local tests cover reset scope, unexpected mounts, unrelated volume/image users,
full schema order, resume and refusing implicit resets. Shell/Python/Compose syntax,
production overlay differences, archive members and hashes are checked locally.
Earlier R3/R4 frontend/conversion checks remain applicable to unchanged app sources.
No live company reset, build, password bootstrap or database migration was executed.
