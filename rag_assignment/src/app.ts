import express, { NextFunction, Request, Response } from "express";

const app = express();

app.get("/", (req, res) => {
  res.send("Hello, World!");
});

app.use((err: Error, _req: Request, res: Response, _next: NextFunction) => {
  console.error(err.stack);
  res.status(500).json({ message: "Internal Server Error: " + err.message });
});

export default app;
