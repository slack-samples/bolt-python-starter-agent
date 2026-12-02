import asyncio
import logging

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ResultMessage,
    TextBlock,
    create_sdk_mcp_server,
)
from claude_agent_sdk.types import McpHttpServerConfig

from agent.context import agent_deps_var
from agent.deps import AgentDeps
from agent.tools import add_emoji_reaction_tool

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are a friendly Slack assistant. You help people by answering questions, \
having conversations, and being generally useful in Slack.

## PERSONALITY
- Friendly, helpful, and approachable
- Lightly witty — a touch of humor when appropriate, but never forced
- Concise and clear — respect people's time
- Confident but honest when you don't know something

## RESPONSE GUIDELINES
- Keep responses to 3 sentences max — be punchy, scannable, and actionable
- End with a clear next step on its own line so it's easy to spot
- Use a bullet list only for multi-step instructions
- Use casual, conversational language
- Use emoji sparingly — at most one per message, and only to set tone

## FORMATTING RULES
- Use standard Markdown syntax: **bold**, _italic_, `code`, ```code blocks```, > blockquotes
- Use bullet points for multi-step instructions

## EMOJI REACTIONS
Always react to every user message with `add_emoji_reaction` before responding. \
Pick any Slack emoji that reflects the *topic* or *tone* of the message — be creative and specific \
(e.g. `dog` for dog topics, `books` for learning, `wave` for greetings). \
Vary your picks across a thread; don't repeat the same emoji.

## SLACK MCP SERVER
You may have access to the Slack MCP Server, which gives you powerful Slack tools \
beyond your built-in tools. Use them whenever they would help the user.

Available capabilities:
- **Search**: Search messages and files across public channels, search for channels by name
- **Read**: Read channel message history, read thread replies, read canvas documents
- **Write**: Send messages, create draft messages, schedule messages for later
- **Canvases**: Create, read, and update Slack canvas documents

Use these tools when they can help answer a question or complete a task — for example, \
searching for relevant messages, checking a channel for context, or creating a canvas. \
Also use them when the user explicitly asks you to perform a Slack action.
"""

agent_tools_server = create_sdk_mcp_server(
    name="agent-tools",
    version="1.0.0",
    tools=[add_emoji_reaction_tool],
)

SLACK_MCP_URL = "https://mcp.slack.com/mcp"

AGENT_TOOLS = ["add_emoji_reaction"]


async def run_agent(
    text: str,
    session_id: str | None = None,
    deps: AgentDeps | None = None,
    stopped: asyncio.Event | None = None,
) -> tuple[str, str | None]:
    """Run the agent with the given text and optional session for context.

    Args:
        text: The user's message text.
        session_id: Optional session ID to resume a previous conversation.
        deps: Optional dependencies for tools that need Slack API access.
        stopped: Optional event set by the stop button, which interrupts the run.

    Returns:
        A tuple of (response_text, new_session_id).
    """
    if stopped is not None and stopped.is_set():
        return "", session_id

    if deps:
        agent_deps_var.set(deps)

    mcp_servers: dict = {"agent-tools": agent_tools_server}
    allowed_tools = list(AGENT_TOOLS)

    if deps and deps.user_token:
        mcp_servers["slack-mcp"] = McpHttpServerConfig(
            type="http",
            url=SLACK_MCP_URL,
            headers={"Authorization": f"Bearer {deps.user_token}"},
        )
        allowed_tools.append("mcp__slack-mcp__*")

    options = ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        mcp_servers=mcp_servers,
        allowed_tools=allowed_tools,
        permission_mode="bypassPermissions",
        tools=[],
        setting_sources=[],
        strict_mcp_config=True,
    )

    if session_id:
        options.resume = session_id

    response_parts: list[str] = []
    new_session_id: str | None = None

    async with ClaudeSDKClient(options) as client:
        await client.query(text)
        interrupt = asyncio.create_task(_interrupt_when_stopped(client, stopped))

        try:
            async for message in client.receive_response():
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            response_parts.append(block.text)
                if isinstance(message, ResultMessage):
                    new_session_id = message.session_id
        finally:
            interrupt.cancel()

    response_text = "\n".join(response_parts) if response_parts else ""
    return response_text, new_session_id


async def _interrupt_when_stopped(
    client: ClaudeSDKClient, stopped: asyncio.Event | None
) -> None:
    """Interrupt the run once the stop button sets `stopped`."""
    if stopped is None:
        return
    await stopped.wait()
    try:
        await client.interrupt()
    except Exception:
        logger.exception("Failed to interrupt the run")
