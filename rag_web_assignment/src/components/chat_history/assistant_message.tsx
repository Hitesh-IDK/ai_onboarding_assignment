import { useState } from "react";
import { ArrowUpRight, Loader2 } from "lucide-react";
import SourceModal from "./source_modal";
import type { ChatMessage } from "../../types/chat.types";

const AssistantMessage: React.FC<{ message: ChatMessage }> = ({ message }) => {
  const [showSources, setShowSources] = useState(false);

  // Clean the streamed text: removes the initial 'Searching knowledge base...' text once streaming starts
  const cleanContent =
    message.isStreaming &&
    message.content.startsWith("Searching knowledge base...")
      ? message.content.substring(message.content.indexOf("...") + 3).trim()
      : message.content;

  // State machine indicators for the grounding process
  const groundingStatus = message.grounding?.status;
  const isConsidering = groundingStatus === "considering";
  const isInitialSearch = groundingStatus === "initial";
  const isStreamingFinished = !message.isStreaming;
  const hasSources = (message.grounding?.usedSources.length || 0) > 0;

  return (
    <div className="flex justify-start mb-6">
      <div className="shrink-0 w-8 h-8 rounded-full bg-blue-600 text-white flex items-center justify-center font-bold mr-3">
        A
      </div>
      <div className="max-w-4xl">
        <div className="font-semibold text-sm text-gray-300 mb-1">
          Assistant
        </div>
        <div className="bg-gray-700/50 text-white p-4 rounded-xl rounded-tl-none shadow-md whitespace-pre-wrap">
          {/* Status/Loading Indicator while searching */}
          {(isInitialSearch || isConsidering) && (
            <div className="flex items-center text-sm text-blue-400 mb-2">
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              {isInitialSearch
                ? "Searching knowledge base..."
                : "Reranking and generating response..."}
            </div>
          )}

          {/* Assistant Text Output */}
          <p>
            {cleanContent}
            {message.isStreaming && (
              <span className="typing-cursor font-extrabold text-blue-400">
                |
              </span>
            )}
          </p>

          {/* Sources Button - Only show when streaming is complete and sources exist */}
          {isStreamingFinished && hasSources && !!message?.grounding && (
            <button
              onClick={() => setShowSources(true)}
              className="mt-3 inline-flex items-center text-xs font-medium text-blue-400 bg-blue-900/30 px-3 py-1.5 rounded-full hover:bg-blue-800/50 transition-colors shadow-sm"
            >
              <ArrowUpRight className="w-3 h-3 mr-1" />
              {message.grounding.usedSources.length} Source
              {message.grounding.usedSources.length !== 1 ? "s" : ""} & Chunks
            </button>
          )}
        </div>
      </div>
      {showSources && message.grounding && (
        <SourceModal
          grounding={message.grounding}
          onClose={() => setShowSources(false)}
        />
      )}
    </div>
  );
};

export default AssistantMessage;
