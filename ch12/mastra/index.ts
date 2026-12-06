/**
 * 第 12 章 12.2 节：Mastra 同题小实现。
 * Agent 加一个语料检索工具，模型以字符串形式指定，
 * 钥由环境变量 OPENROUTER_API_KEY 提供。
 * 运行：npx tsx index.ts（在 ch12/mastra 目录）
 */
import { readFileSync } from 'node:fs';
import { Agent } from '@mastra/core/agent';
import { createTool } from '@mastra/core/tools';
import { z } from 'zod';

interface Doc {
  doc_id: string;
  title: string;
  body: string;
}

const corpus: Doc[] = JSON.parse(
  readFileSync(new URL('./corpus.json', import.meta.url), 'utf-8'),
);

const searchCorpus = createTool({
  id: 'search-corpus',
  description: '按关键词检索语料库，返回命中文档的编号、标题与摘要',
  inputSchema: z.object({ query: z.string() }),
  outputSchema: z.array(
    z.object({ doc_id: z.string(), title: z.string(), summary: z.string() }),
  ),
  execute: async ({ query }) =>
    corpus
      .filter((d) => d.title.includes(query) || d.body.includes(query))
      .map((d) => ({
        doc_id: d.doc_id,
        title: d.title,
        summary: d.body.slice(0, 60),
      })),
});

const readDoc = createTool({
  id: 'read-doc',
  description: '按编号读取语料库文档全文',
  inputSchema: z.object({ doc_id: z.string() }),
  outputSchema: z.object({ body: z.string() }),
  execute: async ({ doc_id }) => {
    const doc = corpus.find((d) => d.doc_id === doc_id);
    return { body: doc ? doc.body : `错误：语料库中不存在编号 ${doc_id} 的文档` };
  },
});

export const researchAgent = new Agent({
  id: 'research-assistant',
  name: '研究助理',
  instructions: '检索语料库回答问题，要点须标注文档编号。',
  model: 'openrouter/deepseek/deepseek-chat-v3.1',
  tools: { searchCorpus, readDoc },
});

const result = await researchAgent.generate(
  '护栏分为哪几类，分别在什么时候运行？',
);
console.log(result.text);
