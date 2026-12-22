from functools import lru_cache
from threading import Lock

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL = "Qwen/Qwen3-0.6B"
REVISION = "c1899de289a04d12100db370d81485cdf75e47ca"  # exact version, so tests can be repeated
MAX_NEW_TOKENS = 200  # longest answer, so that nobody waits too long
lock = Lock()


@lru_cache  # load the model only once, when the first message arrives
def load():
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    model = AutoModelForCausalLM.from_pretrained(MODEL, revision=REVISION, dtype=torch.bfloat16)
    return tokenizer, model


def ask_local(text, system):
    with lock:  # one answer at a time: each one already uses the whole processor
        tokenizer, model = load()
        messages = [{"role": "system", "content": system}, {"role": "user", "content": text}]
        # Write the messages in the format this model learned, without its long "thinking" text.
        prompt = tokenizer.apply_chat_template(messages, add_generation_prompt=True, enable_thinking=False,
                                               tokenize=True, return_dict=True, return_tensors="pt")
        with torch.no_grad():
            output = model.generate(**prompt, max_new_tokens=MAX_NEW_TOKENS, do_sample=False)
    # The output repeats the prompt first. We keep only the new tokens.
    answer = output[0, prompt["input_ids"].shape[1]:]
    return tokenizer.decode(answer, skip_special_tokens=True).strip()


if __name__ == "__main__":
    print(ask_local("What is a capacitor?", "You are a helpful assistant. Answer briefly."))
