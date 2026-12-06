// 第 5 章：模型接入。沿用第 2 章统一接入层口径，只读三个环境变量：
// MODEL_BASE_URL / MODEL_NAME / MODEL_API_KEY。
// 默认指向本地 Ollama（学习与评测）；生产环境把三项改成
// OpenRouter 等公开平台的端点、模型标识与钥，代码不改。
import { createOpenAICompatible } from "@ai-sdk/openai-compatible";

const baseURL = process.env.MODEL_BASE_URL ?? "http://localhost:11434/v1";
const modelName = process.env.MODEL_NAME ?? "lfm3:1.7b";
const apiKey = process.env.MODEL_API_KEY ?? "";

const provider = createOpenAICompatible({
  name: "unified",
  baseURL,
  apiKey: apiKey || undefined,
});

export const model = provider(modelName);
export const modelInfo = { baseURL, modelName };
