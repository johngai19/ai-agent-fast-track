// 第 5 章 5.15：读取推理内容。现行推理模型把推理过程与最终回答分开返回，
// AI SDK 将其统一为结果 content 中的 reasoning 部分与 text 部分，
// 应用程序按部分类型分别消费（与第 2 章、第 6 章接入层按类型读取
// 内容块的口径一致）。端点与钥沿用 MODEL_BASE_URL / MODEL_API_KEY。
import { generateText } from 'ai';
import { createOpenAICompatible } from '@ai-sdk/openai-compatible';

const provider = createOpenAICompatible({
  name: 'unified',
  baseURL: process.env.MODEL_BASE_URL ?? 'http://localhost:11434/v1',
  apiKey: process.env.MODEL_API_KEY || undefined,
});

const model = provider('deepseek-v4.1-flash');

const result = await generateText({
  model,
  prompt: [
    '请解答问题。',
    '',
    '问题：一个工单今天收到，承诺明天处理，最迟处理日期是什么？',
  ].join('\n'),
});

for (const part of result.content) {
  if (part.type === 'reasoning') {
    console.log('推理内容：', part.text);
  } else if (part.type === 'text') {
    console.log('最终文本：', part.text);
  }
}
