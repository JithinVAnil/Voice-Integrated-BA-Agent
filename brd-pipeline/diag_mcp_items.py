"""One-off diagnostic: inspect mcp_list_tools items across recent conversations."""
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

from config import PROJECT_ENDPOINT, AGENT_NAME

CONVS = [
    ("run1-interview", "conv_0d84531d381e261a003RvBgQQuwPp5prVAMgn2mFENtdxvw1Xu"),
    ("run1-generation", "conv_070d92ba93a0633800yalKdQQLQVxz9HxMM3najMNOZIVf02lL"),
    ("run2-interview", "conv_016a45369af4014b00on2pjrLoNCZ5Fb0FSTUii4roQHhRl3t0"),
    ("run2-generation", "conv_0ae75410910d977400K92VPwsXAA3QFw1mA4ftMLaRvhTzPZSR"),
]

cred = DefaultAzureCredential()
client = AIProjectClient(endpoint=PROJECT_ENDPOINT, credential=cred)

for label, cid in CONVS:
    try:
        items = list(client.voice_agents.conversations.list_items(AGENT_NAME, cid, order="asc"))
        mcp = [i for i in items if getattr(i, "type", None) == "mcp_list_tools"]
        mcp_info = []
        for m in mcp:
            tl = getattr(m, "tools", None)
            n = len(tl) if tl is not None else None
            mcp_info.append(str(n))
        types = sorted({str(getattr(i, "type", "?")) for i in items})
        print(f"{label}: items={len(items)} mcp_list_tools=[{', '.join(mcp_info) or 'none'}] types={types}")
        msgs = [i for i in items if getattr(i, "type", None) == "message"]
        asst = [i for i in msgs if getattr(i, "role", None) == "assistant"]
        if asst:
            t = ""
            for b in getattr(asst[-1], "content", None) or []:
                t += getattr(b, "transcript", None) or getattr(b, "text", None) or ""
            print(f"   last assistant: {t[:260]}")
    except Exception as e:
        print(label, "ERR", e)

client.close()
