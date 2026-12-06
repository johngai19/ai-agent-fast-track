// 第 5 章：ToolLoopAgent。把模型、指令、工具与停止条件收进一个
// Agent 对象，generate 与 stream 共用同一份配置。
// 运行：npx tsx agent.ts
import { ToolLoopAgent, stepCountIs } from "ai";
import { model, modelInfo } from "./model";
import { researchTools } from "./tools";

export const researchAgent = new ToolLoopAgent({
  model,
  instructions:
    "你是一个研究助理，使用工具完成任务。工具返回错误时按错误信息" +
    "修正后重试；给出最终答复时引用工具返回的具体数据。",
  tools: researchTools,
  stopWhen: stepCountIs(6),
  temperature: 0.3,
});

async function main() {
  console.log("model:", modelInfo);
  const result = await researchAgent.generate({
    prompt:
      "查 2026-12-10 深圳到上海、上午十点前起飞的航班，" +
      "并把票价换算成美元。",
  });
  for (const [i, step] of result.steps.entries()) {
    console.log(`step ${i + 1}: toolCalls=${step.toolCalls.length} ` +
      `finish=${step.finishReason}`);
  }
  console.log("answer:", result.text.trim().slice(0, 400));
  if (!result.text.includes("CA1234")) {
    throw new Error("Agent 答复未引用 CA1234");
  }
  console.log("AGENT PASS");
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main().catch((e) => { console.error(e); process.exit(1); });
}
