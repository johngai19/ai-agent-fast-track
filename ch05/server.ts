// 第 5 章：流式服务端点。用 Node 内置 http 起一个与 useChat
// 对接的端点：POST /api/chat 收到 UI 消息后，以 UI 消息流返回。
// Next.js 项目中同一处理逻辑写在 app/api/chat/route.ts 的 POST
// 导出里，处理函数本体不变（见正文 5.6 节）。
// 运行：npx tsx server.ts，然后另开终端：
//   curl -N -X POST localhost:3210/api/chat -H 'content-type: application/json' \
//     -d '{"messages":[{"role":"user","parts":[{"type":"text","text":"查2026-12-10深圳到上海十点前的航班"}]}]}'
import { createServer } from "node:http";
import { convertToModelMessages } from "ai";
import { researchAgent } from "./agent";

const server = createServer(async (req, res) => {
  if (req.method !== "POST" || req.url !== "/api/chat") {
    res.writeHead(404).end("not found");
    return;
  }
  const chunks: Buffer[] = [];
  for await (const chunk of req) chunks.push(chunk as Buffer);
  const { messages } = JSON.parse(Buffer.concat(chunks).toString("utf-8"));
  const result = await researchAgent.stream({
    messages: await convertToModelMessages(messages),
  });
  const uiResponse = result.toUIMessageStreamResponse();
  res.writeHead(uiResponse.status, Object.fromEntries(uiResponse.headers));
  const reader = uiResponse.body!.getReader();
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    res.write(Buffer.from(value));
  }
  res.end();
});

server.listen(3210, () => console.log("listening on http://localhost:3210"));
