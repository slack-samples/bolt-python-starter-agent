from slack_bolt import SayStream

from listeners.views.feedback_builder import build_feedback_blocks

MAX_REPLY_LENGTH = 12_000
"""The most markdown text that one streamed message can hold."""


def stream_reply(say_stream: SayStream, text: str) -> None:
    """Stream a reply into the thread with feedback buttons.

    A reply too long for one message streams as several, split at paragraph breaks,
    then line breaks, with the buttons on the last.
    """
    pieces = split_reply(text)
    for index, piece in enumerate(pieces):
        streamer = say_stream()
        streamer.append(markdown_text=piece)
        is_last = index == len(pieces) - 1
        streamer.stop(blocks=build_feedback_blocks() if is_last else None)


def split_reply(text: str) -> list[str]:
    """Split text into pieces of at most `MAX_REPLY_LENGTH` characters."""
    pieces = []
    rest = text
    while len(rest) > MAX_REPLY_LENGTH:
        window = rest[:MAX_REPLY_LENGTH]
        paragraph_break = window.rfind("\n\n")
        line_break = window.rfind("\n")
        cut = (
            paragraph_break
            if paragraph_break > 0
            else line_break
            if line_break > 0
            else MAX_REPLY_LENGTH
        )
        pieces.append(rest[:cut])
        rest = rest[cut:].lstrip("\n")
    pieces.append(rest)
    return pieces
