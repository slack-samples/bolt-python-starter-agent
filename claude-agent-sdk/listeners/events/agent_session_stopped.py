from slack_sdk.web.async_client import AsyncWebClient

from thread_context import run_store


async def handle_agent_session_stopped(client: AsyncWebClient, event: dict):
    run_store.stop_before(event["channel"], event["thread_ts"], event["event_ts"])
    try:
        await client.agents_sessions_setStatus(
            channel_id=event["channel"], thread_ts=event["thread_ts"], status="active"
        )
    finally:
        await client.chat_postMessage(
            channel=event["channel"], thread_ts=event["thread_ts"], text="Stopped."
        )
