import logging
from unittest.mock import Mock, call, patch

from agents.exceptions import UserError
from slack_bolt import BoltContext
from slack_sdk import WebClient

from listeners.events.agent_session_stopped import handle_agent_session_stopped
from listeners.events.app_mentioned import handle_app_mentioned
from thread_context import run_store

test_logger = logging.getLogger(__name__)


class TestAgentSessionStopped:
    def setup_method(self):
        self.fake_client = Mock(WebClient)
        self.fake_client.chat_postMessage = Mock()
        self.fake_client.agents_sessions_setStatus = Mock()

    def stop(self):
        handle_agent_session_stopped(
            client=self.fake_client,
            event={
                "channel": "C123",
                "thread_ts": "1.0",
                "event_ts": "3.0",
                "streaming_message_ts": [],
            },
        )

    def test_stops_the_thread_run_confirms_and_leaves_processing(self):
        stopped = run_store.start("C123", "1.0", "2.0")

        self.stop()

        assert stopped.is_set()
        self.fake_client.chat_postMessage.assert_called_once_with(
            channel="C123", thread_ts="1.0", text="Stopped."
        )
        self.fake_client.agents_sessions_setStatus.assert_called_once_with(
            channel_id="C123", thread_ts="1.0", status="active"
        )

    def test_a_stopped_run_posts_nothing_more(self):
        def stop_mid_run(*_args, **_kwargs):
            self.stop()
            raise UserError("The run was stopped")

        context = Mock(BoltContext)
        context.channel_id = "C123"
        context.user_id = "U123"
        say = Mock()
        say_stream = Mock()

        with patch(
            "listeners.events.app_mentioned.run_agent", Mock(side_effect=stop_mid_run)
        ) as fake_run_agent:
            handle_app_mentioned(
                client=self.fake_client,
                context=context,
                event={"channel": "C123", "text": "<@UBOT> hello", "ts": "1.0"},
                logger=test_logger,
                say=say,
                say_stream=say_stream,
            )

        say.assert_not_called()
        say_stream.assert_not_called()
        self.fake_client.chat_postMessage.assert_called_once()
        assert fake_run_agent.call_args.kwargs["stopped"].is_set()
        assert self.fake_client.agents_sessions_setStatus.call_args_list == [
            call(channel_id="C123", thread_ts="1.0", status="processing"),
            call(channel_id="C123", thread_ts="1.0", status="active"),
        ]
