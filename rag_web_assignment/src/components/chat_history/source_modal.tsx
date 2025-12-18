import { CheckCircle, FileText, Layers } from "lucide-react";
import type { GroundingData } from "../../types/chat.types";

const SourceModal: React.FC<{
  grounding: GroundingData;
  onClose: () => void;
}> = ({ grounding, onClose }) => {
  const allChunks = grounding.consideredChunks;
  const usedIds = new Set(grounding.usedSources.map((s) => s.id));

  const chunksForDisplay = allChunks.map((chunk) => ({
    ...chunk,
    isUsed: usedIds.has(chunk.id),
  }));

  // Sort: Used first, then by score descending
  chunksForDisplay.sort((a, b) => {
    if (a.isUsed !== b.isUsed) return a.isUsed ? -1 : 1;
    return b.relevanceScore - a.relevanceScore;
  });

  return (
    <div
      className="fixed inset-0 z-50 bg-gray-900/80 backdrop-blur-sm flex justify-center items-center p-4"
      onClick={onClose} // Close on backdrop click
    >
      <div
        className="bg-gray-800 rounded-xl shadow-2xl w-full max-w-3xl max-h-[90vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()} // Prevent modal closure when clicking inside
      >
        <div className="sticky top-0 p-4 border-b border-gray-700 bg-gray-800 flex justify-between items-center">
          <h3 className="text-xl font-semibold text-white flex items-center">
            <Layers className="w-5 h-5 mr-2 text-blue-400" />
            Grounding Sources & Chunks
          </h3>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-white transition-colors p-1"
            aria-label="Close modal"
          >
            &times;
          </button>
        </div>

        <div className="p-4 space-y-6">
          <p className="text-sm text-gray-400">
            The assistant's response was formulated using the top ranked sources
            below. Other considered chunks, though less relevant, are also
            shown.
          </p>

          <div className="space-y-4">
            {chunksForDisplay.map((chunk, _) => (
              <div
                key={chunk.id}
                className={`p-3 rounded-lg border transition-all duration-300 ${
                  chunk.isUsed
                    ? "bg-blue-900/30 border-blue-600/50"
                    : "bg-gray-700/50 border-gray-600"
                }`}
              >
                <div className="flex justify-between items-start mb-2">
                  <span
                    className={`text-sm font-medium flex items-center ${
                      chunk.isUsed ? "text-blue-300" : "text-gray-300"
                    }`}
                  >
                    {chunk.isUsed ? (
                      <CheckCircle className="w-4 h-4 mr-1 text-green-400" />
                    ) : (
                      <FileText className="w-4 h-4 mr-1 text-gray-400" />
                    )}
                    {chunk.isUsed ? "Source Used (Ranked)" : "Chunk Considered"}
                  </span>
                  <span
                    className={`text-xs px-2 py-0.5 rounded-full ${
                      chunk.relevanceScore > 0.85
                        ? "bg-green-500/20 text-green-400"
                        : chunk.relevanceScore > 0.6
                        ? "bg-yellow-500/20 text-yellow-400"
                        : "bg-red-500/20 text-red-400"
                    }`}
                  >
                    Score: {(chunk.relevanceScore * 100).toFixed(1)}%
                  </span>
                </div>
                <p className="text-sm text-gray-300 whitespace-pre-wrap">
                  {chunk.text}
                </p>
              </div>
            ))}
          </div>

          {chunksForDisplay.length === 0 && (
            <p className="text-center text-gray-500 py-4">
              No grounding data available for this response.
            </p>
          )}
        </div>
      </div>
    </div>
  );
};

export default SourceModal;
