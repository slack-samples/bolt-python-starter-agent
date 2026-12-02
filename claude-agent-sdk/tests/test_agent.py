import asyncio
from unittest.mock import AsyncMock, Mock

import pytest

from agent.agent import _interrupt_when_stopped


class TestInterruptWhenStopped:
    @pytest.mark.asyncio
    async def test_interrupts_the_run_once_stopped(self):
        client = Mock(interrupt=AsyncMock())
        stopped = asyncio.Event()
        stopped.set()

        await _interrupt_when_stopped(client, stopped)

        client.interrupt.assert_awaited_once()
