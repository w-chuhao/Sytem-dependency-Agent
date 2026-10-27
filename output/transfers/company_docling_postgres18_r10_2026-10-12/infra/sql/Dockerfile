# Match the confirmed retained PostgreSQL 18 cluster and company Nexus tag.
# Pull through the company Nexus proxy; do not add public-registry fallbacks.
ARG POSTGRES_BASE_IMAGE=public-docker-grp.nexus.ngine.htd.gov.sg/pgvector/pgvector:0.8.6-pg18-bookworm
FROM ${POSTGRES_BASE_IMAGE}

# R8/R9 Compose exposes the same retained volume at both mount points.
# PostgreSQL 18 stores its existing cluster under the versioned 18/docker path.
ENV PGDATA=/company-postgres-store/18/docker \
    PGPORT=5434

RUN test -f "$(pg_config --sharedir)/extension/vector.control" \
    && pg_config --version | grep -Eq '^PostgreSQL 18\.'

# Select an existing compatible cluster instead of silently creating another one.
COPY postgres-entrypoint.sh /usr/local/bin/company-postgres-entrypoint.sh
RUN chmod 0755 /usr/local/bin/company-postgres-entrypoint.sh
ENTRYPOINT ["/usr/local/bin/company-postgres-entrypoint.sh"]
CMD ["postgres", "-p", "5434"]
