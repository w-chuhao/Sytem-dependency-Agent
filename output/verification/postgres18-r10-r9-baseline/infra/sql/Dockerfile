# Fresh-install replacement for the missing company Postgres build context.
# Pull through the company Nexus proxy; do not add public-registry fallbacks.
ARG POSTGRES_BASE_IMAGE=public-docker-grp.nexus.ngine.htd.gov.sg/pgvector/pgvector:0.8.7-pg16-bookworm
FROM ${POSTGRES_BASE_IMAGE}

# The company Compose mounts the parent /var/lib/postgresql, rather than /data.
# Keep active data outside the base image's declared anonymous /data volume.
ENV PGDATA=/company-postgres-store/pgdata \
    PGPORT=5434

RUN test -f "$(pg_config --sharedir)/extension/vector.control" \
    && pg_config --version | grep -Eq '^PostgreSQL 16\.'

# Select an existing compatible cluster instead of silently creating another one.
COPY postgres-entrypoint.sh /usr/local/bin/company-postgres-entrypoint.sh
RUN chmod 0755 /usr/local/bin/company-postgres-entrypoint.sh
ENTRYPOINT ["/usr/local/bin/company-postgres-entrypoint.sh"]
CMD ["postgres", "-p", "5434"]
# synthetic conflicting live change
