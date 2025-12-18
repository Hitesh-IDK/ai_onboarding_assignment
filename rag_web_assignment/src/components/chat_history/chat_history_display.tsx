import { useEffect, useRef } from "react";
import type { ChatMessage } from "../../types/chat.types";
import UserMessage from "./user_message";
import AssistantMessage from "./assistant_message";

interface ChatHistoryDisplayProps {
  messages: ChatMessage[];
}

const ChatHistoryDisplay: React.FC<ChatHistoryDisplayProps> = ({ messages }) => {
  const chatEndRef = useRef<HTMLDivElement>(null);

  // Scroll to bottom on new message or update
  const scrollToBottom = () => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  // Scroll to bottom on mount and on message list change
  useEffect(scrollToBottom, [messages]);

  return (
    <div className="w-full max-w-4xl mx-auto grow overflow-y-auto pt-4 pb-20 px-4 scrollbar-thin scrollbar-thumb-gray-600 scrollbar-track-gray-800">
      {messages.map((message) => {
        if (message.role === "user") {
          return <UserMessage key={message.id} message={message} />;
        }
        return <AssistantMessage key={message.id} message={message} />;
      })}

      {/* Spacer to ensure last message is visible */}
      <div ref={chatEndRef} className="h-1" />

      {/* Global CSS for the typing cursor animation */}
      <style>{`
        .typing-cursor {
          opacity: 1;
          animation: blink 0.7s infinite steps(1);
        }
        @keyframes blink {
          50% {
            opacity: 0;
          }
        }
        /* Tailwind Scrollbar Fixes for dark background */
        .scrollbar-thin {
          scrollbar-width: thin;
          scrollbar-color: #4b5563 #1f2937; /* thumb track */
        }
        .scrollbar-thin::-webkit-scrollbar {
          width: 8px;
        }
        .scrollbar-thin::-webkit-scrollbar-track {
          background: #1f2937;
          border-radius: 10px;
        }
        .scrollbar-thin::-webkit-scrollbar-thumb {
          background-color: #4b5563;
          border-radius: 10px;
          border: 2px solid #1f2937;
        }
      `}</style>
    </div>
  );
};

export default ChatHistoryDisplay;
