from slack_sdk.web.async_client import AsyncWebClient

from thread_context import stop_store


async def handle_agent_session_stopped(client: AsyncWebClient, event: dict):
    try:
        await stop_store.stop(event["channel"], event["thread_ts"], event["event_ts"])
    finally:
        try:
            await client.agents_sessions_setStatus(
                channel_id=event["channel"],
                thread_ts=event["thread_ts"],
                status="active",
            )
        finally:
            await client.chat_postMessage(
                channel=event["channel"], thread_ts=event["thread_ts"], text="Stopped."
            )
