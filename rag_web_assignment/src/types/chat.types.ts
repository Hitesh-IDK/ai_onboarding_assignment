// Types for the chat application

export interface Chunk {
  id: string;
  text: string;
  relevanceScore: number;
}

export interface GroundingData {
  status: "initial" | "considering" | "ranked" | "complete";
  consideredChunks: Chunk[];
  usedSources: Chunk[];
}

export interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  isStreaming: boolean;
  grounding: GroundingData | null;
}

// API Response Types
export interface ChatAPIResponse {
  response: string; // The assistant's response text
  consideredChunks: Chunk[]; // All chunks that were considered
  usedChunks: Chunk[]; // Chunks that were actually used (ranked/filtered)
}

// API Request Types
export interface ChatAPIRequest {
  query: string;
}
