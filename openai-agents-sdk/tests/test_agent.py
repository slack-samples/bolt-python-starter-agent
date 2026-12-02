import asyncio
import threading

import pytest

from agent.agent import StopHooks


class TestStopHooks:
    def test_raises_before_the_next_model_call_once_stopped(self):
        stopped = threading.Event()
        stopped.set()

        with pytest.raises(RuntimeError, match="The run was stopped"):
            asyncio.run(StopHooks(stopped).on_llm_start(None, None, None, []))
