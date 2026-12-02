from unittest.mock import AsyncMock, Mock

import pytest

from listeners.events.stream_reply import MAX_REPLY_LENGTH, stream_reply


class TestStreamReply:
    @pytest.mark.asyncio
    async def test_streams_a_long_reply_as_several_messages_with_buttons_on_the_last(
        self,
    ):
        paragraphs = ["a" * 5000, "b" * 5000, "c" * 5000]
        streamers = []

        async def say_stream():
            streamer = Mock(append=AsyncMock(), stop=AsyncMock())
            streamers.append(streamer)
            return streamer

        await stream_reply(say_stream, "\n\n".join(paragraphs))

        texts = [s.append.call_args.kwargs["markdown_text"] for s in streamers]
        assert texts == [f"{paragraphs[0]}\n\n{paragraphs[1]}", paragraphs[2]]
        assert all(len(text) <= MAX_REPLY_LENGTH for text in texts)
        assert streamers[0].stop.call_args.kwargs["blocks"] is None
        assert streamers[1].stop.call_args.kwargs["blocks"][0].type == "context_actions"
