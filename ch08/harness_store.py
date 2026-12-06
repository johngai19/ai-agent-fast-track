"""第 8 章：Harness 层会话存储（pydantic-ai 2.77.0 / pydantic-ai-harness 0.77.0）。

SqliteSessionStore 以修订号做乐观并发控制：保存时带上读到的 revision，
若期间已有其他写入者推进了 revision，保存抛 SessionConflict，调用方重读后再写。
本例演示一次正常保存、一次冲突、重读后保存成功的完整过程。
PeerConnection 是 Harness 层为对等 Agent 网络定义的连接协议（列出对等方并以本方身份发送），
本例给出一个进程内实现，说明其形状。
"""
import asyncio
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Sequence

from pydantic_ai.messages import ModelRequest, ModelResponse, TextPart, UserPromptPart
from pydantic_ai_harness.peers import PeerConnection, PeerInfo
from pydantic_ai_harness.step_persistence.conversations import (
    ConversationSummary, SessionConflict, SqliteSessionStore,
)


def make_messages(text: str):
    return [
        ModelRequest(parts=[UserPromptPart(content=text)]),
        ModelResponse(parts=[TextPart(content="已记录。")]),
    ]


async def store_demo(db: Path):
    store = SqliteSessionStore(database=db)
    summary = ConversationSummary(workspace="/tmp/research", title="研究助理会话")
    saved = await store.save(summary=summary, messages=make_messages("第一轮问题"))
    print("saved revision:", saved.revision)
    assert saved.revision == 1

    # 用过期 revision 再写一次，模拟两个写入者竞争同一会话
    try:
        await store.save(summary=summary, messages=make_messages("并发写入"))
        raise AssertionError("应当抛 SessionConflict")
    except SessionConflict as e:
        print("conflict as expected:", e)

    # 重读当前修订后追加，保存成功
    saved2 = await store.save(summary=saved, messages=make_messages("第二轮问题"))
    print("saved revision after reload:", saved2.revision)
    assert saved2.revision == 2
    print("PASS harness_store (SqliteSessionStore + SessionConflict)")


@dataclass
class LocalPeerConnection:
    """PeerConnection 协议的进程内实现：对等方为同进程注册的两个 Agent 名。"""
    name: str
    inbox: list

    async def peers(self) -> Sequence[PeerInfo]:
        return [PeerInfo(id="checker-1", handle="checker"), PeerInfo(id="writer-1", handle="writer")]

    async def send(self, peer: str, content: str) -> None:
        self.inbox.append((self.name, peer, content))


async def peer_demo():
    conn = LocalPeerConnection(name="coordinator", inbox=[])
    names = [p.handle for p in await conn.peers()]
    print("peers:", names)
    assert names == ["checker", "writer"]
    print("PASS harness_store (PeerConnection shape)")


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        asyncio.run(store_demo(Path(d) / "sessions.db"))
    asyncio.run(peer_demo())
