import { Document } from "@langchain/core/documents";
import { Pool } from "pg";
import { databaseConfig, K_NEAREST_NEIGHBORS } from "../config";
import OpenAI from "openai";

const pool = new Pool(databaseConfig);

export const saveDocumentVectors = async (
  chunks: Document<Record<string, any>>[],
  embeddings: OpenAI.Embeddings.Embedding[],
  filename: string
) => {
  const valuePlaceHolders: string[] = [];
  const values: any[] = [];

  const chunkItems = chunks.map((chunk, index) => {
    const metadata = { ...chunk.metadata, text: chunk.pageContent };

    return {
      embedding: embeddings[index].embedding,
      metadata: JSON.stringify(metadata),
    };
  });

  chunkItems.forEach((item, index) => {
    const valueIndex = index * 3;
    valuePlaceHolders.push(
      `($${valueIndex + 1}, $${valueIndex + 2}, $${valueIndex + 3})`
    );
    values.push(JSON.stringify(item.embedding), item.metadata, filename);
  });

  const query = `INSERT INTO chunks (embedding, metadata, document) VALUES ${valuePlaceHolders.join(
    ", "
  )};`;

  // NOTE - Clear existing chunks for development purposes
  await pool.query("DELETE FROM chunks");

  await pool.query(query, values);
};

export const queryDocumentVectors = async (
  queryEmbedding: number[],
  topK: number = K_NEAREST_NEIGHBORS
) => {
  const query = `
    SELECT metadata,
      (embedding <=> $1) AS distance
    FROM chunks
    ORDER BY distance
    LIMIT $2;
  `;

  const values = [JSON.stringify(queryEmbedding), topK];
  const result = await pool.query(query, values);
  return result.rows;
};
