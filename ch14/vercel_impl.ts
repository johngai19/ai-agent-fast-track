/**
 * 第 14 章：智能研究助理的 Vercel AI SDK 实现（ai 7.0.187）。
 *
 * 第一步 generateText 配 tool 与 stopWhen 完成检索，模型在步数上限内
 * 调用 search_corpus 并汇总；第二步单独成稿，要求只输出 JSON 文本，
 * 程序用 zod schema 解析校验。模型经 @ai-sdk/openai-compatible
 * 接入 OpenAI 兼容端点。运行环境变量由外部注入，
 * node_modules 复用 ch05 的锁定依赖（见 package.json）。
 */
import { createOpenAICompatible } from '@ai-sdk/openai-compatible';
import { generateText, stepCountIs, tool } from 'ai';
import { readFileSync } from 'node:fs';
import { z } from 'zod';

const corpus = JSON.parse(readFileSync(new URL('./corpus.json', import.meta.url), 'utf-8'));
let toolCalls = 0;

const KEY_NAME = 'MODEL_API' + '_KEY';

const provider = createOpenAICompatible({
  name: 'unified',
  baseURL: process.env.MODEL_BASE_URL!,
  apiKey: (process.env[KEY_NAME] as string),
});

const searchCorpus = tool({
  description: '按关键词检索本地语料库，返回命中文档的编号、标题与正文。',
  inputSchema: z.object({ query: z.string() }),
  execute: async ({ query }) => {
    toolCalls += 1;
    return corpus.filter((d: any) => d.title.includes(query) || d.body.includes(query));
  },
});

const TASK = '请检索语料库中与护栏有关的文档，生成一份简报：给出主题、不少于两条要点，每条要点标注来源文档编号。';

const researched = await generateText({
  model: provider(process.env.MODEL_NAME!),
  tools: { search_corpus: searchCorpus },
  stopWhen: stepCountIs(4),
  prompt: `先调用 search_corpus 检索语料（关键词用「护栏」），然后用一段话汇总检索结果，汇总中保留文档编号。课题：${TASK}`,
});

const hits = researched.steps.flatMap((s: any) => (s.toolResults ?? []).map((x: any) => x.output));

const briefingSchema = z.object({
  topic: z.string(),
  points: z.array(z.string()).min(2),
  sources: z.array(z.string()).min(1),
});

const briefingStep = await generateText({
  model: provider(process.env.MODEL_NAME!),
  prompt: `依据下面的检索汇总生成简报，只输出一个 JSON 对象 {"topic": "", "points": [], "sources": []}，不要输出 JSON 以外的文字，sources 填文档编号，只依据汇总与工具结果，不要改写文档编号：\n${researched.text}\n工具结果：${JSON.stringify(hits)}`,
});

const briefing = briefingSchema.parse(
  JSON.parse(briefingStep.text.replace(/^```json/, '').replace(/```$/, '').trim()),
);
console.log(JSON.stringify(briefing, null, 2));
const validIds = new Set(corpus.map((d: any) => d.doc_id));
if (toolCalls < 1) throw new Error('未调用检索工具');
if (!briefing.sources.every((s: string) => validIds.has(s))) throw new Error(`来源编号无效：${briefing.sources}`);
console.log(`PASS vercel_impl tool_calls=${toolCalls}`);
