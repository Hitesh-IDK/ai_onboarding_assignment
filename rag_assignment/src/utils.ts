import { PDFLoader } from "@langchain/community/document_loaders/fs/pdf";
import { Pool, PoolConfig } from "pg";
import { Document } from "@langchain/core/documents";
import { databaseConfig } from "./config";

export const verifyDocument = (document: Express.Multer.File): boolean => {
  // Add your verification logic here
  return document.size > 0;
};

export const parseDocument = async (file: Express.Multer.File) => {
  const pdfBlob = new Blob([file.buffer as BlobPart], {
    type: "application/pdf",
  });

  const loader = new PDFLoader(pdfBlob);
  return loader.load();
};
