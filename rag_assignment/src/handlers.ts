import { RecursiveCharacterTextSplitter } from "@langchain/textsplitters";
import { parseDocument, verifyDocument } from "./utils";
import { Request, Response } from "express";
import { saveDocumentVectors } from "./core/database";
import { generateEmbeddings, generateUserResponse } from "./core/model";

const splitter = new RecursiveCharacterTextSplitter({
  chunkSize: 1024,
  chunkOverlap: 200,
});

/**
 * Upload a document to the server.
 * Converts the document to vectors and stores them in the vector database.
 * @param req
 * @param res
 */
export const UploadDocument = async (req: Request, res: Response) => {
  if (!req.file)
    return res.status(400).json({ message: "No document uploaded" });

  if (!verifyDocument(req.file))
    return res.status(400).json({ message: "Invalid document" });

  const filename = req.file.originalname.replace(/\s+/g, "_").toLowerCase();
  const docs = await parseDocument(req.file);

  try {
    const chunks = await splitter.splitDocuments(docs);
    const embeddings = await generateEmbeddings(
      chunks.map((chunk) => chunk.pageContent)
    );

    await saveDocumentVectors(chunks, embeddings, filename);

    return res.status(200).json({
      message: "Document uploaded and processed successfully",
      success: true,
      filename,
    });
  } catch (error) {
    console.error("Error splitting document into chunks:", error);
    return res.status(500).json({ message: "Internal server error" });
  }
};

/**
 * Query document vectors from the vector database.
 * @param req
 * @param res
 */
export const QueryDocument = async (req: Request, res: Response) => {
  const { query }: { query: string } = req.body;

  if (!query || typeof query !== "string") {
    return res.status(400).json({ message: "Invalid query" });
  }

  try {
    const generatedResult = await generateUserResponse(query);

    return res.status(200).json({
      response: generatedResult.response,
      consideredChunks: generatedResult.consideredChunks,
      usedChunks: generatedResult.usedChunks,
    });
  } catch (error) {
    console.error("Error querying document vectors:", error);
    return res.status(500).json({ message: "Internal server error" });
  }
};
