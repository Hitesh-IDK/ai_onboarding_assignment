import type { Express } from "express";
import { QueryDocument, UploadDocument } from "./handlers";
import multer from "multer";

const memoryStorage = multer.memoryStorage();
const upload = multer({ storage: memoryStorage });

export default function setupRoutes(app: Express) {
  app.post("/api/upload", upload.single("document"), UploadDocument);
  app.post("/api/query", QueryDocument);
}
