from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass
class ParsedGammaDocUrl:
    url: str
    slug: str
    title_part: str


def parse_gamma_doc_url(url: str) -> ParsedGammaDocUrl:
    parsed = urlparse(url.strip())
    if parsed.netloc not in {"gamma.app", "www.gamma.app"}:
        raise ValueError(f"Not a Gamma docs URL: {url}")

    path = parsed.path.strip("/")
    match = re.fullmatch(r"docs/(.+)", path)
    if not match:
        raise ValueError(f"Could not parse Gamma docs path from: {url}")

    slug = match.group(1)
    title_part = slug.rsplit("-", 1)[0] if "-" in slug else slug
    return ParsedGammaDocUrl(url=url, slug=slug, title_part=title_part)


def is_api_gamma_id(value: str) -> bool:
    return value.strip().startswith("g_")


def resolve_template_id(
    *,
    template_id: str | None = None,
    template_url: str | None = None,
) -> str:
    if template_id:
        candidate = template_id.strip()
        if is_api_gamma_id(candidate):
            return candidate
        if "gamma.app/docs/" in candidate:
            return resolve_template_id(template_url=candidate)
        raise ValueError(_slug_error_message(candidate))

    if template_url:
        parsed = parse_gamma_doc_url(template_url)
        raise ValueError(_slug_error_message(parsed.slug, parsed.url))

    raise ValueError(
        "Gamma template ID is required. Set GAMMA_TEMPLATE_ID or pass --template-id."
    )


def _slug_error_message(slug: str, url: str | None = None) -> str:
    url_line = f"\nYour URL: {url}" if url else ""
    return (
        f"'{slug}' is a Gamma web URL slug, not an API file ID.{url_line}\n"
        "The Gamma API needs a file ID that starts with 'g_' (for example g_l0mf2jvf1fpmi1v).\n"
        "How to find it:\n"
        "1. Open your Gamma doc in Chrome/Edge\n"
        "2. Press F12 → Network tab → reload the page\n"
        "3. Filter responses for 'g_' or search 'gammaId'\n"
        "4. Put that value in .env as GAMMA_TEMPLATE_ID=g_..."
    )
