// 第 5 章：generateText 与 streamText 的最小对照。
// 运行：npx tsx basic.ts
import { generateText, streamText, stepCountIs } from "ai";
import { model, modelInfo } from "./model";
import { researchTools } from "./tools";

async function main() {
  console.log("model:", modelInfo);

  // 一次性生成：等待完整结果，适合批处理与服务端任务
  const once = await generateText({
    model,
    prompt: "用一句话说明工具调用中模型与程序的分工。",
    temperature: 0.3,
  });
  console.log("generateText:", once.text.trim().slice(0, 200));

  // 流式生成：正文逐段到达，适合交互界面先出字
  const streamed = streamText({
    model,
    prompt: "用两句话说明流式输出改善了什么体验。",
    temperature: 0.3,
  });
  let buf = "";
  for await (const delta of streamed.textStream) buf += delta;
  console.log("streamText:", buf.trim().slice(0, 200));

  // 带工具的一次性生成：stopWhen 决定循环上限
  const withTools = await generateText({
    model,
    tools: researchTools,
    stopWhen: stepCountIs(5),
    prompt: "查 2026-12-10 深圳到上海、上午十点前起飞的航班，只报告航班号与起飞时间。",
    temperature: 0.3,
  });
  console.log("steps:", withTools.steps.length);
  console.log("withTools:", withTools.text.trim().slice(0, 300));
  if (!withTools.text.includes("CA1234")) {
    throw new Error("工具往返后答复未引用 CA1234");
  }
  console.log("BASIC PASS");
}

main().catch((e) => { console.error(e); process.exit(1); });
