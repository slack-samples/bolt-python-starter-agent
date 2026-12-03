from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, Mock, patch

import ai
import pytest

from agent import AgentDeps, run_agent


class TestRunAgent:
    @pytest.mark.asyncio
    async def test_raises_the_one_error_inside_nested_groups_with_its_cause(self):
        cause = KeyError("refresh")
        token_error = ValueError("Invalid token")
        token_error.__cause__ = cause

        async def failing_stream():
            raise ExceptionGroup(
                "unhandled errors in a TaskGroup",
                [ExceptionGroup("unhandled errors in a TaskGroup", [token_error])],
            )
            yield

        @asynccontextmanager
        async def run(*_args):
            yield failing_stream()

        with (
            patch("agent.agent.ai.Agent", return_value=Mock(run=run)),
            patch("agent.agent.ai.get_model"),
            pytest.raises(ValueError, match="Invalid token") as raised,
        ):
            await run_agent("hello", deps=Mock(AgentDeps, user_token=None))

        assert raised.value.__cause__ is cause

    @pytest.mark.asyncio
    async def test_raises_a_group_of_several_errors_whole(self):
        group = ExceptionGroup(
            "unhandled errors in a TaskGroup", [ValueError("one"), ValueError("two")]
        )

        async def failing_stream():
            raise group
            yield

        @asynccontextmanager
        async def run(*_args):
            yield failing_stream()

        with (
            patch("agent.agent.ai.Agent", return_value=Mock(run=run)),
            patch("agent.agent.ai.get_model"),
            pytest.raises(ExceptionGroup) as raised,
        ):
            await run_agent("hello", deps=Mock(AgentDeps, user_token=None))

        assert raised.value is group

    @pytest.mark.asyncio
    async def test_ends_the_run_at_the_next_step_once_stopped(self):
        async def stream():
            yield ai.types.events.StreamStart()

        @asynccontextmanager
        async def run(*_args):
            yield stream()

        with (
            patch("agent.agent.ai.Agent", return_value=Mock(run=run)),
            patch("agent.agent.ai.get_model"),
            pytest.raises(RuntimeError, match="The run was stopped"),
        ):
            await run_agent(
                "hello",
                deps=Mock(AgentDeps, user_token=None),
                is_stopped=AsyncMock(return_value=True),
            )
