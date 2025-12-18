import { useState } from "react";
import { Send, CornerDownLeft } from "lucide-react"; // Using CornerDownLeft to suggest Enter key functionality

interface ChatInputProps {
  onSend: (message: string) => void;
  fileUploaded: boolean;
  placeholder?: string;
}

const ChatBotInput = ({
  onSend,
  fileUploaded,
  placeholder = "Ask me anything...",
}: ChatInputProps) => {
  const [message, setMessage] = useState("");
  const [isFocused, setIsFocused] = useState(false);

  const isDisabled = !fileUploaded || message.trim() === "";
  console.log("Render ChatBotInput with isEnabled:", !isDisabled);

  const handleSend = () => {
    const trimmedMessage = message.trim();
    if (isDisabled) return;
    if (trimmedMessage) {
      onSend(trimmedMessage);
      setMessage("");
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    // Check for Enter key (without Shift) to send message
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault(); // Prevents a newline in the input field
      handleSend();
    }
  };

  return (
    <div className="w-full max-w-6xl mx-auto p-4">
      <div
        className={`
          flex items-center 
          rounded-2xl shadow-xl 
          transition-all duration-300 ease-in-out
          
          /* Elevated Appearance */
          bg-gray-800 border border-gray-700

          w-full
          
          /* Focus State */
          ${
            isFocused
              ? "border-blue-500 ring-2 ring-blue-500/50"
              : "hover:border-gray-600"
          }
        `}
      >
        {/* Textarea for Multi-line Input */}
        <textarea
          rows={1}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onFocus={() => setIsFocused(true)}
          onBlur={() => setIsFocused(false)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          className="
            grow h-auto max-h-40 overflow-y-auto resize-none
            p-3 md:p-4 
            bg-transparent 
            text-white placeholder-gray-400 
            focus:outline-none 
            text-base 
            caret-blue-400 
            rounded-l-2xl
          "
          style={{ minHeight: "3rem" }} // Ensure a minimum height
        />

        {/* Send Button/Icon Area */}
        <div className="flex items-center p-2">
          {/* Visual Hint for Enter Key */}
          <CornerDownLeft
            className="w-4 h-4 text-gray-500 mr-2 hidden sm:block"
            name="Press Enter to send"
          />

          <button
            onClick={handleSend}
            disabled={isDisabled}
            className={`
              p-3 rounded-full 
              transition-all duration-200 
              ${
                !isDisabled
                  ? "bg-blue-600 text-white shadow-lg hover:bg-blue-500 active:scale-95"
                  : "bg-gray-700 text-gray-500 cursor-not-allowed"
              }
            `}
            title="Send Message"
          >
            <Send className="w-5 h-5" />
          </button>
        </div>
      </div>
    </div>
  );
};

export default ChatBotInput;
