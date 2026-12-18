// 第 5 章章末实战：客服工单分流服务。
// 形态分两步：先带工具核对订单事实，再把事实交给结构化输出
// 生成分流结果。工具调用与结构化输出分开两次请求，
// 每一步的失败都能单独定位与重试。
// 整单调用带超时重试（retry.ts），只对瞬时错误生效。
// 运行：npx tsx case-triage.ts
import { generateText, stepCountIs, tool, Output } from "ai";
import { z } from "zod";
import { model, modelInfo } from "./model";
import { withTimeoutRetry } from "./retry";

// 订单查询：第一次调用抛瞬时错误，第二次起正常返回，
// 用于演示工具错误回喂后模型重新提议同一工具。
let orderCalls = 0;
const lookupOrder = tool({
  description: "按订单号查询订单状态与金额",
  inputSchema: z.object({ order_no: z.string() }),
  execute: async ({ order_no }) => {
    orderCalls += 1;
    if (orderCalls === 1) {
      throw new Error("503 upstream temporarily unavailable");
    }
    if (order_no !== "SO20261201007") {
      return { found: false, order_no };
    }
    return { found: true, order_no, status: "已发货",
             amount_cny: 1299, item: "无线耳机" };
  },
});

const triageSchema = z.object({
  category: z.enum(["物流", "退款", "质量", "咨询", "其他"]),
  priority: z.enum(["高", "中", "低"]),
  order_no: z.string().nullable(),
  summary: z.string(),
  reply_draft: z.string(),
});

async function main() {
  console.log("model:", modelInfo);
  const ticket =
    "订单 SO20261201007 的耳机收到三天了，左耳没有声音，" +
    "物流显示已签收。我想换货，不要退款。";

  // 第一步：带工具核对事实。工具瞬时失败时，错误作为工具结果
  // 回喂，模型在步数上限内重新提议。
  const gathered = await withTimeoutRetry(
    (abortSignal) => generateText({
      model,
      tools: { lookupOrder },
      stopWhen: stepCountIs(6),
      abortSignal,
      temperature: 0.2,
      prompt:
        "用 lookupOrder 核对工单中订单的状态与金额，" +
        "然后用一段话汇总已核实的事实（订单号、状态、金额、用户诉求）。\n" +
        `工单内容：${ticket}`,
    }),
    { timeoutMs: 120_000, maxAttempts: 3 },
  );
  console.log("order tool calls:", orderCalls);
  console.log("facts:", gathered.text.trim().slice(0, 300));
  if (orderCalls < 2) {
    throw new Error("工具瞬时失败后未发生重新提议");
  }

  // 第二步：结构化分流。无工具，输出形状由 schema 约束。
  // 校验失败时把缺失项回喂再生成（第 3 章的回喂口径），上限 3 次。
  const basePrompt =
    "你是客服分流程序。根据工单原文与已核实事实输出分流结果。" +
    "输出必须包含全部字段：category、priority、order_no、summary、" +
    "reply_draft，不得省略任何字段。summary 只写事实，" +
    "reply_draft 给客服确认后发送。\n" +
    `工单内容：${ticket}\n已核实事实：${gathered.text}`;
  let triage;
  let feedback = "";
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      triage = await withTimeoutRetry(
        (abortSignal) => generateText({
          model,
          output: Output.object({ schema: triageSchema }),
          abortSignal,
          temperature: 0.2,
          prompt: basePrompt + feedback,
        }),
        { timeoutMs: 120_000, maxAttempts: 3 },
      );
      break;
    } catch (error) {
      if (attempt === 3) throw error;
      const cause = (error as { cause?: Error }).cause;
      feedback = `\n上一次输出未通过校验：${cause?.message ?? (error as Error).message}` +
        "请逐项修正后重新输出完整对象，枚举字段只能取 schema 给定的值。";
      console.log(`triage attempt ${attempt} failed validation, retry`);
    }
  }
  if (!triage) {
    throw new Error("分流生成未返回结果");
  }
  console.log("triage:", JSON.stringify(triage.output, null, 2));
  if (triage.output.category !== "质量"
      || triage.output.order_no !== "SO20261201007") {
    throw new Error("分流结果与工单事实不一致");
  }
  console.log("CASE PASS");
}

main().catch((e) => { console.error(e); process.exit(1); });
