import { getSession } from "../../neo4j.js";

export class Neo4jReadService {
  constructor({ sessionFactory = getSession } = {}) {
    this.sessionFactory = sessionFactory;
  }

  async withSession(work) {
    const session = this.sessionFactory();

    try {
      return await work(session);
    } finally {
      await session.close();
    }
  }

  async runRecords(query, params = {}) {
    return this.withSession(async session => {
      const result = await session.run(query, params);
      return result.records;
    });
  }

  async runScalarList(query, key, params = {}, { omitEmpty = false } = {}) {
    const records = await this.runRecords(query, params);
    const values = records.map(record => record.get(key));

    if (!omitEmpty) {
      return values;
    }

    return values.filter(value => value !== null && value !== undefined && value !== "");
  }
}
