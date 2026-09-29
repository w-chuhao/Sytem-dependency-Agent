# Company deployment handover — 2026-09-28

## Frontend graph highlighting candidate

The R1 frontend candidate gives the investigated failed system an explicit
`down` state rendered in strong red and changes affected systems and possible
upstream causes to amber. It does not alter graph traversal, result data,
stable IDs, backend code, configuration, or volumes. The transfer is
`company_graph_failure_highlighting_r1_2026-09-28.zip`; live deployment has not
been confirmed.

## Confirmed diagnosis

- Rootless Podman had been configured with
  `graphroot=/tmp/coder-podman-storage`. That graphroot is on the workspace
  container's overlay filesystem, so its images, containers, and named volumes
  disappear when that environment is replaced.
- Moving graphroot to a persistent filesystem under `/home/coder` prevents
  that lifecycle loss, but the reported home filesystem had only about 1.1 GiB
  free after rebuilding. Capacity must be increased or reclaimed before large
  data ingestion.
- The newly created exact external volumes were therefore genuinely empty.
  Compose attaches volumes; it does not put an existing database into them.
- A fresh Neo4j store requires initial authentication setup. The R1 custom
  entrypoint attempted this with `neo4j-admin dbms set-initial-password`.
- Java itself was healthy: `/usr/bin/java` resolved to supported Java 17,
  direct Neo4j startup worked, and `neo4j-admin --version` worked.
- The password command failed in Neo4j 5.26.12
  `BootloaderOsAbstraction.getJava()`, which reads
  `ProcessHandle.current().info().command()`. The rootless Podman runtime did
  not expose that command, producing `Wasn't able to figure out java binary`.
  `JAVA_HOME` and the storage location do not repair this launcher behavior.
- Backend was not an independent failure. Its Compose dependency on healthy
  Neo4j prevented normal startup while Neo4j was repeatedly failing.

## R2 resolution

The cumulative R2 transfer preserves the external volume mapping and custom
direct-Java service. On a fresh store, the normal entrypoint exits with a clear
bootstrap instruction instead of invoking the incompatible admin launcher.
The operator runs `infra/neo4j/bootstrap-fresh-volume.sh` once; it starts the
same image and volumes directly, waits for Bolt, and opens Cypher Shell's
interactive password-change flow. Subsequent Compose starts use the initialized
authentication store normally.

R2 also includes a guarded script that creates only missing external volumes,
rejects graphroots under `/tmp`, warns about low persistent-disk capacity, and
provides a preflight that verifies storage, volume names, private configuration,
the matched Neo4j image files, and completed bootstrap state.

## Transfer

- Current revision:
  `company_persistent_database_volumes_auth_r2_2026-09-28.zip`
- Revision type: cumulative; supersedes R1.
- Secret policy: no `.env`, credentials, certificates, database contents, or
  backup archives are included.
- Live status: prepared and statically reviewed locally; live company-machine
  bootstrap and connectivity verification remain to be performed.
