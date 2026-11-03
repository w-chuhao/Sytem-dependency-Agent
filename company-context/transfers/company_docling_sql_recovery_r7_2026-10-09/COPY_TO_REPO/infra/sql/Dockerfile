# Fresh-install replacement for the missing company Postgres build context.
# Pull through the company Nexus proxy; do not add public-registry fallbacks.
ARG POSTGRES_BASE_IMAGE=public-docker-grp.nexus.ngine.htd.gov.sg/pgvector/pgvector:0.8.7-pg16-bookworm
FROM ${POSTGRES_BASE_IMAGE}

# The company Compose mounts the parent /var/lib/postgresql, rather than /data.
# Keep active data outside the base image's declared anonymous /data volume.
ENV PGDATA=/var/lib/postgresql/pgdata \
    PGPORT=5434

RUN test -f "$(pg_config --sharedir)/extension/vector.control" \
    && pg_config --version | grep -Eq '^PostgreSQL 16\.'

# Inherit the upstream initialization entrypoint and supply the company port.
CMD ["postgres", "-p", "5434"]
