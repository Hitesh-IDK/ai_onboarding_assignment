import type { ChatAPIRequest, ChatAPIResponse } from "../types/chat.types";

// Configuration
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:3000/api";

/**
 * Send a chat message to the backend and get the response with grounding data
 * @param request - The chat request containing the user message
 * @returns Promise containing the assistant's response and grounding chunks
 */
export async function sendChatMessage(
  request: ChatAPIRequest
): Promise<ChatAPIResponse> {
  try {
    const response = await fetch(`${API_BASE_URL}/query`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      throw new Error(`API request failed with status ${response.status}`);
    }

    const data: ChatAPIResponse = await response.json();
    return data;
  } catch (error) {
    console.error("Error sending chat message:", error);
    throw error;
  }
}

/**
 * Upload a PDF document to the backend
 * @param file - The PDF file to upload
 * @returns Promise containing the upload response
 */
export async function uploadDocument(file: File): Promise<{ success: boolean; filename: string }> {
  try {
    // Validate that the file is a PDF
    if (file.type !== "application/pdf") {
      throw new Error("Only PDF files are supported");
    }

    const formData = new FormData();
    formData.append("document", file);

    const response = await fetch(`${API_BASE_URL}/upload`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      throw new Error(`Upload failed with status ${response.status}`);
    }

    const data = await response.json();
    return data;
  } catch (error) {
    console.error("Error uploading document:", error);
    throw error;
  }
}
