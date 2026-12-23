from google import genai

from . import config

_client = None


def _get_client():
    global _client
    if _client is None:
        if not config.GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY is not set. Check your .env file.")
        _client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _client


def generate(prompt: str, schema=None):
    """Return text, or a parsed Pydantic object when a schema is given."""
    cfg = None
    if schema:
        cfg = {"response_mime_type": "application/json", "response_schema": schema}
    resp = _get_client().models.generate_content(
        model=config.GEMINI_MODEL, contents=prompt, config=cfg
    )
    if schema:
        if resp.parsed is None:
            raise ValueError("The model returned an invalid response.")
        return resp.parsed
    return resp.text