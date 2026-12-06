// 第 10 章 TS 版沙箱示例核对（@openai/agents 0.23.1，仅类型检查，不实际运行）
import { run } from "@openai/agents";
import {
  SandboxAgent,
  Manifest,
  localFile,
} from "@openai/agents/sandbox";
import { UnixLocalSandboxClient } from "@openai/agents/sandbox/local";

const agent = new SandboxAgent({
  name: "sandbox statistician",
  instructions: "Read notes.txt in the workspace and count its lines.",
  defaultManifest: new Manifest({
    entries: { "notes.txt": localFile({ src: "./notes.txt" }) },
  }),
});

export async function main(): Promise<string> {
  const result = await run(agent, "Count the lines of notes.txt.", {
    sandbox: { client: new UnixLocalSandboxClient() },
  });
  return result.finalOutput ?? "";
}
