from contextlib import asynccontextmanager
from unittest.mock import Mock, patch

import pytest

from agent import AgentDeps, run_agent


class TestRunAgent:
    @pytest.mark.asyncio
    async def test_raises_the_error_inside_nested_exception_groups(self):
        async def failing_stream():
            raise ExceptionGroup(
                "unhandled errors in a TaskGroup",
                [
                    ExceptionGroup(
                        "unhandled errors in a TaskGroup", [ValueError("Invalid token")]
                    )
                ],
            )
            yield

        @asynccontextmanager
        async def run(*_args):
            yield failing_stream()

        with (
            patch("agent.agent.ai.Agent", return_value=Mock(run=run)),
            patch("agent.agent.ai.get_model"),
            pytest.raises(ValueError, match="Invalid token"),
        ):
            await run_agent("hello", deps=Mock(AgentDeps, user_token=None))
