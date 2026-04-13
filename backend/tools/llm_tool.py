import httpx
from typing import Optional
from backend.config import settings

OPENROUTER_BASE = "https://openrouter.ai/api/v1"
_HEADERS = {
    "Content-Type": "application/json",
    "HTTP-Referer": "https://github.com/muqtasid87/claude_auto_research",
    "X-Title": "Claude Auto Research",
}


async def call_llm(
    prompt: str,
    system: Optional[str] = None,
    max_tokens: int = 1024,
    model: Optional[str] = None,
) -> str:
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": model or settings.openrouter_model,
        "messages": messages,
        "max_tokens": max_tokens,
    }

    async with httpx.AsyncClient(timeout=90.0) as client:
        response = await client.post(
            f"{OPENROUTER_BASE}/chat/completions",
            headers={**_HEADERS, "Authorization": f"Bearer {settings.openrouter_api_key}"},
            json=payload,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
