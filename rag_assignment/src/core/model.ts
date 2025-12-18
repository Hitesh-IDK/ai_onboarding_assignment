import OpenAI from "openai";
import { RERANKING_TOP_K } from "../config";
import { CohereClient } from "cohere-ai";
import { V2RerankResponse } from "cohere-ai/api";
import { ChatCompletionTool } from "openai/resources";
import { queryDocumentVectors } from "./database";

const openAI = new OpenAI();
const embeddingModel = "text-embedding-3-large";
const embeddingDimensions = 2000;

const cohereApiKey = process.env.COHERE_API_KEY;
if (!cohereApiKey) {
  throw new Error("Cohere API key is not set in environment variables");
}

const cohere = new CohereClient({ token: cohereApiKey });
const rerankingModel = "rerank-v3.5";

export const generateEmbeddings = async (texts: string[]) => {
  const openAIResponse = await openAI.embeddings.create({
    model: embeddingModel,
    input: texts,
    dimensions: embeddingDimensions,
  });

  return openAIResponse.data;
};

export const rerankDocuments = async (
  documents: string[],
  query: string,
  topN: number = RERANKING_TOP_K
) => {
  const rerankedResponse: V2RerankResponse = await cohere.v2.rerank({
    documents,
    query,
    topN,
    model: rerankingModel,
  });

  const rerankedDocuments = rerankedResponse.results.map((result) => ({
    document: documents[result.index],
    score: result.relevanceScore,
  }));

  return rerankedDocuments;
};

interface DocumentMetadata {
  [key: string]: any;
  text: string;
}

interface Chunk {
  id: number;
  text: string;
  relevenceScore?: number;
}

const getContext = async (
  query: string
): Promise<{
  documents: string[];
  consideredChunks: Chunk[];
  usedChunks: Chunk[];
}> => {
  const queryEmbedding = (await generateEmbeddings([query]))[0].embedding;
  const nearestDocs: { metadata: DocumentMetadata; distance: number }[] =
    await queryDocumentVectors(queryEmbedding);

  const rerankedDocuments = await rerankDocuments(
    nearestDocs.map((doc) => doc.metadata.text),
    query
  );

  return {
    documents: rerankedDocuments.map((doc) => doc.document),
    consideredChunks: nearestDocs.map((doc, i) => ({
      id: i + 1,
      text: doc.metadata.text,
      relevanceScore: doc.distance,
    })),
    usedChunks: rerankedDocuments.map((doc, i) => ({
      id: i + 1,
      text: doc.document,
      relevanceScore: doc.score,
    })),
  };
};

export const generateUserResponse = async (query: string) => {
  const getContextTool: ChatCompletionTool = {
    type: "function",
    function: {
      name: "get_context",
      description:
        "Use this tool to retrieve relevant context documents to answer user queries.",
      parameters: {
        type: "object",
        properties: {
          reason: {
            type: "string",
            description: "The reason for retrieving the context.",
          },
        },
        required: ["reason"],
      },
    },
  };

  const systemPrompt = `You are an AI assistant that provides helpful and concise answers, try to not sound like an AI.
    You have access to a tool called "get_context" that allows you to retrieve relevant context documents.
    A general question is something like "How are you doing", "What can you do for me?" etc, anything regarding a topic or person does not fall under general knowledge.
    When a user asks a question, first determine if the question is general and does not require extra context.
    Use the tool to get context documents that might help answer the question if its not something general, then ->
    - After retrieving the context, use it to generate a helpful and concise answer that is 1 or 2 sentences long to the user's question.
    - Use the context to answer the user's question accurately. 
    - If the context does not contain relevant information, respond with "I'm sorry, I don't have enough information to answer that question."
    
    Only use the tool when necessary to get context documents.`;

  const userPrompt = `Question: ${query}\nAnswer:`;

  const chatResponse = await openAI.chat.completions.create({
    model: "gpt-5-mini",
    messages: [
      { role: "system", content: systemPrompt },
      { role: "user", content: userPrompt },
    ],
    max_completion_tokens: 4096,
    tools: [getContextTool],
  });

  console.log(chatResponse.choices[0].message.tool_calls?.length);

  if (chatResponse.choices[0].message.tool_calls?.length) {
    const toolCall = chatResponse.choices[0].message.tool_calls[0] as {
      id: string;
      type: string;
      function: any;
    };
    if (toolCall?.function?.name === "get_context") {
      console.log(`\nTool call to get_context detected for query: ${query}\n`);
      const context = await getContext(query);

      const contextResponse = await openAI.chat.completions.create({
        model: "gpt-5-mini",
        messages: [
          { role: "system", content: systemPrompt },
          { role: "user", content: userPrompt },
          chatResponse.choices[0].message,
          {
            role: "tool",
            tool_call_id: toolCall.id,
            content: context.documents.join("\n\n"),
          },
        ],
        max_completion_tokens: 4096,
      });

      return {
        response: contextResponse.choices[0].message.content,
        consideredChunks: context.consideredChunks,
        usedChunks: context.usedChunks,
      };
    }
  }

  console.log(`\nNo tool call detected for query: ${query}\n`);

  return {
    response: chatResponse.choices[0].message.content,
    consideredChunks: [],
    usedChunks: [],
  };
};
