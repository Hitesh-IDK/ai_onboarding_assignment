import type { ChatMessage } from "../../types/chat.types";

const UserMessage: React.FC<{ message: ChatMessage }> = ({ message }) => (
  <div className="flex justify-end mb-6">
    <div className="max-w-4xl">
      <div className="font-semibold text-sm text-gray-300 mb-1 text-right">
        You
      </div>
      <div className="bg-blue-600/90 text-white p-4 rounded-xl rounded-tr-none shadow-md whitespace-pre-wrap">
        {message.content}
      </div>
    </div>
    <div className="shrink-0 w-8 h-8 rounded-full bg-gray-400 text-gray-900 flex items-center justify-center font-bold ml-3">
      U
    </div>
  </div>
);

export default UserMessage;
