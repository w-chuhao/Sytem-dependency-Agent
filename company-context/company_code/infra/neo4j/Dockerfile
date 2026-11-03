FROM public-docker-grp.nexus.ngine.htd.gov.sg/neo4j:5.26.12-community-ubi9

USER root

COPY neo4j-direct-entrypoint.sh /usr/local/bin/neo4j-direct-entrypoint
COPY cypher-shell-direct.sh /usr/local/bin/cypher-shell-direct

RUN chmod 0755 \
    /usr/local/bin/neo4j-direct-entrypoint \
    /usr/local/bin/cypher-shell-direct \
    && mv /var/lib/neo4j/bin/cypher-shell \
        /var/lib/neo4j/bin/cypher-shell.original \
    && ln -s /usr/local/bin/cypher-shell-direct \
        /var/lib/neo4j/bin/cypher-shell

ENTRYPOINT ["/usr/local/bin/neo4j-direct-entrypoint"]
