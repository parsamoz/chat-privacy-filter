import anthropic
from fastapi import HTTPException

MODEL = "claude-haiku-5-5"
MAX_TOKENS = 4000  # limit for one answer: it also limits the cost of one message
REFUSED = "Sorry, I can't help with this request."
SYSTEM = (
    "You are a helpful assistant. Answer briefly, in the language of the user. "
    "The words [EMAIL], [PHONE] and [ID] replace personal data that was removed for privacy. "
    "Keep them as they are, and do not ask for the real values."
)

# The package finds the key by itself in the ANTHROPIC_API_KEY environment variable.
# Never write the key in this file.
client = anthropic.Anthropic(timeout=30, max_retries=1)


def ask_model(text):
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM,
            output_config={"effort": "low"},  # short thinking: faster and cheaper
            messages=[{"role": "user", "content": text}],
        )
    except TypeError:  # the package raises this when it finds no key
        raise HTTPException(503, "No Claude API key found. Set ANTHROPIC_API_KEY and restart the server.")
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
