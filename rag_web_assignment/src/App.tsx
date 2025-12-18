import { useState, useCallback } from "react";
import "./App.css";
import ChatHistoryDisplay from "./components/chat_history/chat_history_display";
import ChatBotInput from "./components/search";
import Upload from "./components/upload";
import { sendChatMessage } from "./services/chatApi";
import type { ChatMessage, Chunk } from "./types/chat.types";

function App() {
  const [firstMessageSent, setFirstMessageSent] = useState(false);
  const [filename, setFilename] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);

  // Visual streaming simulation function
  const simulateStreaming = useCallback(
    (
      messageId: number,
      finalResponse: string,
      consideredChunks: Chunk[],
      usedChunks: Chunk[]
    ) => {
      // Step 1: Show considering status
      setTimeout(() => {
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === messageId
              ? {
                  ...msg,
                  grounding: {
                    status: "considering",
                    consideredChunks,
                    usedSources: [],
                  },
                }
              : msg
          )
        );
      }, 500);

      // Step 2: Show ranked status
      setTimeout(() => {
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === messageId
              ? {
                  ...msg,
                  grounding: {
                    status: "ranked",
                    consideredChunks,
                    usedSources: usedChunks,
                  },
                }
              : msg
          )
        );
      }, 1500);

      // Step 3: Simulate streaming the response text
      setTimeout(() => {
        let streamedContent = "";
        let i = 0;
        const streamInterval = setInterval(() => {
          if (i < finalResponse.length) {
            streamedContent += finalResponse[i];
            i++;
            setMessages((prev) =>
              prev.map((msg) =>
                msg.id === messageId
                  ? {
                      ...msg,
                      content: streamedContent,
                      grounding: msg.grounding
                        ? { ...msg.grounding, status: "ranked" }
                        : null,
                    }
                  : msg
              )
            );
          } else {
            clearInterval(streamInterval);
            // Step 4: Mark as complete
            setMessages((prev) =>
              prev.map((msg) =>
                msg.id === messageId
                  ? {
                      ...msg,
                      isStreaming: false,
                      content: finalResponse,
                      grounding: msg.grounding
                        ? { ...msg.grounding, status: "complete" }
                        : null,
                    }
                  : msg
              )
            );
            setIsProcessing(false);
          }
        }, 15); // Typing speed
      }, 2000);
    },
    []
  );

  const onSend = async (message: string) => {
    if (!firstMessageSent) setFirstMessageSent(true);
    if (isProcessing) return;

    setIsProcessing(true);

    // 1. Add user message
    const userMessage: ChatMessage = {
      id: Date.now(),
      role: "user",
      content: message,
      isStreaming: false,
      grounding: null,
    };

    setMessages((prev) => [...prev, userMessage]);

    // 2. Add placeholder assistant message
    const assistantMessageId = Date.now() + 1;
    const assistantMessage: ChatMessage = {
      id: assistantMessageId,
      role: "assistant",
      content: "Searching knowledge base...",
      isStreaming: true,
      grounding: {
        status: "initial",
        consideredChunks: [],
        usedSources: [],
      },
    };

    setMessages((prev) => [...prev, assistantMessage]);

    try {
      // 3. Make API call
      const response = await sendChatMessage({
        query: message,
      });

      // 4. Start visual streaming simulation
      simulateStreaming(
        assistantMessageId,
        response.response,
        response.consideredChunks,
        response.usedChunks
      );
    } catch (error) {
      console.error("Error sending message:", error);

      // Handle error - update assistant message with error
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === assistantMessageId
            ? {
                ...msg,
                content:
                  "Sorry, I encountered an error processing your request. Please try again.",
                isStreaming: false,
                grounding: null,
              }
            : msg
        )
      );
      setIsProcessing(false);
    }
  };

  return (
    <main>
      <div className="search-container">
        {firstMessageSent && filename && (
          <>
            <div className="mb-4 mt-2 text-lg text-gray-400 text-center">
              Document uploaded: <strong>{filename}</strong>
            </div>
            <ChatHistoryDisplay messages={messages} />
          </>
        )}

        <div
          className={`${
            firstMessageSent ? "bottom-0" : "bottom-65"
          } fixed w-full max-w-6xl mx-auto p-4 flex flex-col transition-all duration-500 ease-in-out`}
        >
          {!firstMessageSent && (
            <>
              <h2 className="text-center">
                RAGnaroK - Ask me anything and everything
              </h2>
              <p className="text-center">
                As long as I am given a document :')
              </p>
            </>
          )}
          <div className="w-full">
            <ChatBotInput onSend={onSend} fileUploaded={!!filename} />
            {!firstMessageSent && <Upload setFilename={setFilename} />}
          </div>
        </div>
      </div>
    </main>
  );
}

export default App;
