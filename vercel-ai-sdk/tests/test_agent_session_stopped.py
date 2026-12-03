import logging
from unittest.mock import AsyncMock, Mock, call, patch

import pytest
from slack_bolt.context.async_context import AsyncBoltContext
from slack_sdk.web.async_client import AsyncWebClient

from listeners.events.agent_session_stopped import handle_agent_session_stopped
from listeners.events.app_mentioned import handle_app_mentioned
from thread_context import stop_store

test_logger = logging.getLogger(__name__)


class TestAgentSessionStopped:
    def setup_method(self):
        self.fake_client = Mock(AsyncWebClient)
        self.fake_client.chat_postMessage = AsyncMock()
        self.fake_client.agents_sessions_setStatus = AsyncMock()

    async def stop(self, thread_ts: str):
        await handle_agent_session_stopped(
            client=self.fake_client,
            event={
                "channel": "C_STOPPED",
                "thread_ts": thread_ts,
                "event_ts": "3.0",
                "streaming_message_ts": [],
            },
        )

    @pytest.mark.asyncio
    async def test_stops_runs_from_before_the_stop_confirms_and_leaves_processing(
        self,
    ):
        await self.stop("1.0")

        assert await stop_store.is_stopped("C_STOPPED", "1.0", "2.0")
        assert not await stop_store.is_stopped("C_STOPPED", "1.0", "4.0")
        self.fake_client.chat_postMessage.assert_called_once_with(
            channel="C_STOPPED", thread_ts="1.0", text="Stopped."
        )
        self.fake_client.agents_sessions_setStatus.assert_called_once_with(
            channel_id="C_STOPPED", thread_ts="1.0", status="active"
        )

    @pytest.mark.asyncio
    async def test_confirms_and_leaves_processing_when_the_stop_cannot_be_saved(
        self,
    ):
        with (
            patch.object(
                stop_store, "stop", AsyncMock(side_effect=RuntimeError("cache down"))
            ),
            pytest.raises(RuntimeError),
        ):
            await self.stop("1.0")

        self.fake_client.agents_sessions_setStatus.assert_called_once_with(
            channel_id="C_STOPPED", thread_ts="1.0", status="active"
        )
        self.fake_client.chat_postMessage.assert_called_once_with(
            channel="C_STOPPED", thread_ts="1.0", text="Stopped."
        )

    @pytest.mark.asyncio
    async def test_a_stopped_run_posts_nothing_more(self):
        async def stop_mid_run(*_args, **_kwargs):
            await self.stop("2.5")
            raise RuntimeError("The run was stopped")

        context = Mock(AsyncBoltContext)
        context.channel_id = "C_STOPPED"
        context.user_id = "U123"
        say = AsyncMock()
        say_stream = AsyncMock()

        with patch(
            "listeners.events.app_mentioned.run_agent",
            AsyncMock(side_effect=stop_mid_run),
        ) as fake_run_agent:
            await handle_app_mentioned(
                client=self.fake_client,
                context=context,
                event={"channel": "C_STOPPED", "text": "<@UBOT> hello", "ts": "2.5"},
                logger=test_logger,
                say=say,
                say_stream=say_stream,
            )

        say.assert_not_called()
        say_stream.assert_not_called()
        self.fake_client.chat_postMessage.assert_called_once()
        assert await fake_run_agent.call_args.kwargs["is_stopped"]()
        assert self.fake_client.agents_sessions_setStatus.call_args_list == [
            call(channel_id="C_STOPPED", thread_ts="2.5", status="processing"),
            call(channel_id="C_STOPPED", thread_ts="2.5", status="active"),
        ]
