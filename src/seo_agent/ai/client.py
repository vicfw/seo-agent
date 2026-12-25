import asyncio

from openai import AsyncOpenAI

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


if __name__ == "__main__":
    reply = asyncio.run(
        ask_llm("In one short sentence, why does a missing meta description hurt SEO?")
    )
    print(reply)