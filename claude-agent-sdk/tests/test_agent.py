import asyncio
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

from agent.agent import _interrupt_when_stopped, run_agent


class TestRunAgent:
    @pytest.mark.asyncio
    async def test_skips_the_run_when_already_stopped(self):
        stopped = asyncio.Event()
        stopped.set()

        with patch("agent.agent.ClaudeSDKClient") as fake_client_class:
            result = await run_agent("hello", session_id="S1", stopped=stopped)

        assert result == ("", "S1")
        fake_client_class.assert_not_called()

    @pytest.mark.asyncio
    async def test_stops_watching_for_the_stop_once_the_run_finishes(self):
        async def no_messages():
            return
            yield

        client = MagicMock()
        client.__aenter__ = AsyncMock(return_value=client)
        client.__aexit__ = AsyncMock(return_value=False)
        client.query = AsyncMock()
        client.interrupt = AsyncMock()
        client.receive_response = no_messages
        stopped = asyncio.Event()

        with patch("agent.agent.ClaudeSDKClient", return_value=client):
            await run_agent("hello", stopped=stopped)
        stopped.set()
        await asyncio.sleep(0)

        client.interrupt.assert_not_awaited()


class TestInterruptWhenStopped:
    @pytest.mark.asyncio
    async def test_interrupts_the_run_once_stopped(self):
        client = Mock(interrupt=AsyncMock())
        stopped = asyncio.Event()
        stopped.set()

        await _interrupt_when_stopped(client, stopped)

        client.interrupt.assert_awaited_once()
