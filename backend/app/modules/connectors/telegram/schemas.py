from pydantic import BaseModel, Field


class TelegramJson(BaseModel):
    """`telegram.send_message`: the message to send and who receives it.

    `text` may contain placeholders such as `{{previous.title}}`.
    """

    chat_id: str = Field(
        min_length=1,
        description="Chat to write to: its number, or `@name` for a public channel.",
    )
    text: str = Field(
        min_length=1,
        max_length=4096,
        description="The message to send (1 to 4096 characters).",
    )
