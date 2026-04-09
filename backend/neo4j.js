import dotenv from "dotenv";
dotenv.config();
import neo4j from "neo4j-driver";

const driver = neo4j.driver(
  process.env.NEO4J_URI,
  neo4j.auth.basic(process.env.NEO4J_USER, process.env.NEO4J_PASSWORD)
);

/**
 * Create a new Neo4j session for one request or service operation.
 *
 * The caller is responsible for closing the session in a finally block.
 */
export function getSession() {
  return driver.session();
}

export default driver;
