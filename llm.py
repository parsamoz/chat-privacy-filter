import os

import anthropic
from fastapi import HTTPException

import local_model

CLAUDE_MODEL = "claude-haiku-5-5"
MAX_TOKENS = 4000  # limit for one Claude answer: it also limits the cost of one message
REFUSED = "Sorry, I can't help with this request."
SYSTEM = (
    "You are a helpful assistant. Answer briefly, in the language of the user. "
    "The words [EMAIL], [PHONE], [ID] and [NUMBER] replace personal data that was removed for privacy. "
    "Keep them as they are, and do not ask for the real values."
)

# With a key in the ANTHROPIC_API_KEY environment variable, we use Claude.
# Without a key, we use a small free model on this computer. Never write the key in this file.
USE_CLAUDE = bool(os.environ.get("ANTHROPIC_API_KEY"))
MODEL_NAME = CLAUDE_MODEL if USE_CLAUDE else local_model.MODEL


def ask_model(text):
    if USE_CLAUDE:
        return ask_claude(text)
    return local_model.ask_local(text, SYSTEM)


def ask_claude(text):
    client = anthropic.Anthropic(timeout=30, max_retries=1)  # finds the key by itself
    try:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM,
            output_config={"effort": "low"},  # short thinking: faster and cheaper
            messages=[{"role": "user", "content": text}],
        )
    except anthropic.AuthenticationError:
        raise HTTPException(503, "The Claude API key is not valid.")
    except anthropic.RateLimitError:
        raise HTTPException(503, "Too many requests to the Claude API. Try again later.")
    except anthropic.APIConnectionError:  # no internet, or no answer in time
        raise HTTPException(503, "The Claude API did not answer. Try again later.")
    except anthropic.APIStatusError as error:  # any other error, for example no credit left
        print("Claude API error:", error.message)  # details for us, not for the user
        raise HTTPException(502, "The Claude API returned an error. See the server window for details.")

    if response.stop_reason == "refusal":
        return REFUSED
    # The answer is a list of blocks. We keep only the text, not the thinking.
    return "".join(block.text for block in response.content if block.type == "text")
