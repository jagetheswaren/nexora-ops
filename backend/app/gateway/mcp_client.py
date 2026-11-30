import sys
from pathlib import Path
from typing import Any

from mcp import Client, StdioServerParameters

from app.gateway.tools import authorize_tool_call

BACKEND_ROOT = str(Path(__file__).resolve().parents[2])


async def call_mcp_tool(
    *,
    tool_name: str,
    arguments: dict[str, Any] | None,
    agent_role: str,
    autonomy_level: str,
) -> list[str]:
    authorize_tool_call(
        tool_name=tool_name,
        agent_role=agent_role,
        autonomy_level=autonomy_level,
    )

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.gateway.mcp_ops_server"],
        cwd=BACKEND_ROOT,
    )
    async with Client(server_params) as client:
        result = await client.call_tool(tool_name, arguments or {})
        outputs: list[str] = []
        for block in result.content:
            text = getattr(block, "text", None)
            if text is not None:
                outputs.append(text)
        return outputs
