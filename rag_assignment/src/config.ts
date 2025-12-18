import { PoolConfig } from "pg";

export const databaseConfig: PoolConfig = {
  user: process.env.DB_USER || "postgres",
  host: process.env.DB_HOST || "localhost",
  database: process.env.DB_NAME || "rag",
  password: process.env.DB_PASSWORD || "password",
  port: parseInt(process.env.DB_PORT || "5432", 10),
};

export const K_NEAREST_NEIGHBORS = 20;
export const RERANKING_TOP_K = Math.round(K_NEAREST_NEIGHBORS / 4) || 1;
