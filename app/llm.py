import os

# Thin wrapper around the LLM with a deterministic fallback so the bot still
# works (and tests pass) without network access / API keys.
def generate(prompt: str, fallback: str) -> str:
    if not os.getenv("OPENAI_API_KEY"):
        return fallback
    try:
        import openai
        openai.api_key = os.environ["OPENAI_API_KEY"]
        resp = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "system", "content": "You are a concise legal intake assistant."},
                      {"role": "user", "content": prompt}],
            temperature=0.2,
        )
        return resp.choices[0].message["content"].strip()
    except Exception:
        return fallback
