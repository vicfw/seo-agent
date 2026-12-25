import asyncio
import json

from openai import AsyncOpenAI
from seo_agent.config import get_settings
from pydantic import BaseModel, Field, ValidationError

from seo_agent.config import get_settings


def get_openai_client() -> AsyncOpenAI:
    settings = get_settings()
    return AsyncOpenAI(
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
    )


async def ask_llm(
    prompt: str,
    system: str = "You are a senior technical SEO specialist.",
) -> str:
    settings = get_settings()
    client = get_openai_client()

    response = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
    )
    return response.choices[0].message.content or ""

def _strip_json_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 2 and lines[-1].strip() == "```":
            cleaned = "\n".join(lines[1:-1]).strip()
    return cleaned


async def ask_structured[T: BaseModel](
    prompt: str,
    response_model: type[T],
    system: str = "You are a senior technical SEO specialist.",
    max_retries: int = 2,
) -> T:
    settings = get_settings()
    client = get_openai_client()
    schema_json = json.dumps(response_model.model_json_schema(), indent=2)
    messages: list[dict[str, str]] = [
        {
            "role": "system",
            "content": (
                f"{system}\n\n"
                "Respond ONLY with a valid JSON object that matches this JSON Schema:\n"
                f"{schema_json}"
            ),
        },
        {"role": "user", "content": prompt},
    ]
    for attempt in range(max_retries):
        response = await client.chat.completions.create(
            model=settings.openai_model,
            messages=messages,
            temperature=0.2,
            response_format={"type": "json_object"},
        )
        raw = _strip_json_fences(response.choices[0].message.content or "")
        try:
            return response_model.model_validate_json(raw)
        except ValidationError as exc:
            if attempt == max_retries - 1:
                raise
            messages.append({"role": "assistant", "content": raw})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"Your JSON failed validation:\n{exc}\n\n"
                        "Return ONLY the corrected valid JSON object."
                    ),
                }
            )
    raise RuntimeError("ask_structured exited retry loop unexpectedly")



if __name__ == "__main__":
    class MetaSuggestion(BaseModel):
        title: str = Field(max_length=60)
        meta_description: str = Field(max_length=160)
        reasoning: str
    result = asyncio.run(
        ask_structured(
            prompt=(
                "Write an SEO title (max 60 chars) and meta description (max 160 chars) "
                "for a SaaS landing page about an AI Technical SEO Audit Agent."
            ),
            response_model=MetaSuggestion,
        )
    )
    print(type(result).__name__)
    print(result.model_dump_json(indent=2))