from slack_sdk import WebClient

from thread_context import run_store


def handle_agent_session_stopped(client: WebClient, event: dict):
    """Handle the native stop button by stopping the thread's runs."""
    run_store.stop(event["channel"], event["thread_ts"], event["event_ts"])
    try:
        client.agents_sessions_setStatus(
            channel_id=event["channel"], thread_ts=event["thread_ts"], status="active"
        )
    finally:
        client.chat_postMessage(
            channel=event["channel"], thread_ts=event["thread_ts"], text="Stopped."
        )
