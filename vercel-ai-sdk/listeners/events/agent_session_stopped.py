from slack_sdk.web.async_client import AsyncWebClient

from thread_context import stop_store


async def handle_agent_session_stopped(client: AsyncWebClient, event: dict):
    """Handle the native stop button by stopping the thread's runs."""
    await stop_store.stop(event["channel"], event["thread_ts"], event["event_ts"])
    await client.agents_sessions_setStatus(
        channel_id=event["channel"], thread_ts=event["thread_ts"], status="active"
    )
    await client.chat_postMessage(
        channel=event["channel"], thread_ts=event["thread_ts"], text="Stopped."
    )
