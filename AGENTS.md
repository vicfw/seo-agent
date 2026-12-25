# SEO Agent — Codex Repository Instructions

## Project context

This is a production-oriented, agentic SEO SaaS being built incrementally as a
learning project. The planned workflow is: accept a URL, crawl the site,
extract page data, run technical SEO audits, analyze content with an LLM,
prioritize fixes, request human approval, apply approved changes, verify them,
and monitor continuously.

The developer is experienced with TypeScript/Node/React/Next.js and is learning
Python. When explaining Python concepts, briefly compare them with the
equivalent TypeScript/Node idea when useful. Keep explanations concise.

## Current implementation state

Phase 2 (crawler) is in progress. The implemented crawler capabilities include:

- Python 3.12 project setup with `pyproject.toml`, setuptools, `src` layout,
  editable installation, and a `.venv`.
- FastAPI application with a `/health` endpoint and API documentation config.
- Async HTTPX page fetching.
- Pydantic `FetchResult` and `PageData` models.
- Selectolax (Lexbor) parsing for title, meta description, `h1`, and `h2` data.
- Crawler support files for URL handling, robots, sitemaps, and crawl
  orchestration.
- Initial SEO checks and SEO models.

The Cursor notes identify URL normalization as the next tutorial step. Stay
within the user-requested step and inspect the existing implementation before
assuming those notes are current.

## Repository structure

```text
seo-agent/
├── pyproject.toml
├── .venv/
└── src/seo_agent/
    ├── __init__.py
    ├── main.py
    ├── api/              # HTTP routes
    ├── crawler/          # Fetching, parsing, URLs, robots, sitemaps, crawling
    └── seo/              # SEO models and checks
```

## Development rules

- Stay within the requested step or scope; do not build future features without
  an explicit request.
- Do not install packages that have not been introduced for the current step.
- When a dependency is intentionally added, update `pyproject.toml` and install
  the project with `python -m pip install -e .`.
- Use the project `.venv` for Python commands. Never use `sudo pip`.
- Prefer simple, maintainable solutions over abstractions or speculative
  overengineering.
- Preserve unrelated user changes in the working tree.
- Before changing an existing module, inspect its callers and nearby tests or
  usage patterns.

## Code standards

- Target Python 3.12+ and use complete type hints.
- Follow PEP 8 and use modern syntax such as `str | None`, `list[str]`, and
  `dict[str, str]`.
- Use Pydantic v2 APIs for data models, including `model_dump()` and
  `model_dump_json()`.
- Use `async def` / `await` for I/O such as network and database operations;
  keep parsing and other CPU-local transformations synchronous unless there is
  a clear reason otherwise.
- Keep layers separate: `api/` handles HTTP, `crawler/` handles fetching and
  parsing, and future `seo/`, `ai/`, `agent/`, and `db/` layers should not make
  business logic depend on FastAPI.
- Use absolute imports, for example:
  `from seo_agent.crawler.models import PageData`.
- Run package modules with `python -m seo_agent.<module>`.

## Library-specific conventions

- Selectolax imports must use
  `from selectolax.lexbor import LexborHTMLParser`; do not use the removed
  `selectolax.parser` API.
- HTTPX page fetching should use `AsyncClient` with
  `follow_redirects=True`, an explicit timeout, and the
  `SEOAgentBot/0.1` User-Agent.

## Verification expectations

After making code changes, run the smallest relevant checks using the project
environment. Report what was run and any checks that could not be run. Keep
changes limited to the requested work.
