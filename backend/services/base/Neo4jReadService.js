import { getSession } from "../../neo4j.js";

export class Neo4jReadService {
  /**
   * Stores the session factory used by read-oriented Neo4j services.
   */
  constructor({ sessionFactory = getSession } = {}) {
    this.sessionFactory = sessionFactory;
  }

  /**
   * Opens a Neo4j session for a unit of work and always closes it afterward.
   */
  async withSession(work) {
    const session = this.sessionFactory();

    try {
      return await work(session);
    } finally {
      await session.close();
    }
  }

  /**
   * Runs a query and returns the raw Neo4j records.
   */
  async runRecords(query, params = {}) {
    return this.withSession(async session => {
      const result = await session.run(query, params);
      return result.records;
    });
  }

  /**
   * Runs a query and extracts one named column from every returned record.
   */
  async runScalarList(query, key, params = {}, { omitEmpty = false } = {}) {
    const records = await this.runRecords(query, params);
    const values = records.map(record => record.get(key));

    if (!omitEmpty) {
      return values;
    }

    return values.filter(value => value !== null && value !== undefined && value !== "");
  }
}
