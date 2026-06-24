from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import requests


class GammaAPIError(Exception):
    """Raised when the Gamma API returns an error response."""


@dataclass
class GammaGenerationResult:
    generation_id: str
    status: str
    gamma_id: str | None = None
    gamma_url: str | None = None
    export_url: str | None = None
    credits_deducted: int | None = None
    credits_remaining: int | None = None


class GammaClient:
    """Minimal client for Gamma Public API v1.0."""

    BASE_URL = "https://public-api.gamma.app/v1.0"

    def __init__(self, api_key: str, timeout: int = 60) -> None:
        if not api_key:
            raise ValueError("Gamma API key is required.")
        self.api_key = api_key
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        return {
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json",
        }

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        url = f"{self.BASE_URL}{path}"
        response = requests.request(
            method,
            url,
            headers=self._headers(),
            timeout=self.timeout,
            **kwargs,
        )
        if response.status_code >= 400:
            detail = response.text[:500]
            raise GammaAPIError(f"Gamma API {response.status_code}: {detail}")
        if not response.content:
            return {}
        return response.json()

    def list_themes(self) -> list[dict[str, Any]]:
        themes: list[dict[str, Any]] = []
        after: str | None = None
        while True:
            params = {"after": after} if after else None
            payload = self._request("GET", "/themes", params=params)
            themes.extend(payload.get("data") or payload.get("themes") or [])
            after = payload.get("nextCursor")
            if not payload.get("hasMore") or not after:
                break
        return themes

    def create_generation(
        self,
        input_text: str,
        *,
        title: str | None = None,
        theme_id: str | None = None,
        num_cards: int | None = None,
        export_as: str | None = "pptx",
        text_mode: str = "preserve",
        card_split: str = "inputTextBreaks",
        additional_instructions: str | None = None,
    ) -> str:
        body: dict[str, Any] = {
            "inputText": input_text,
            "format": "presentation",
            "textMode": text_mode,
            "cardSplit": card_split,
            "textOptions": {
                "language": "en",
                "tone": "clear and encouraging",
                "audience": "adult ESL foundation learners",
            },
            "imageOptions": {
                "source": "webFreeToUseCommercially",
            },
            "cardOptions": {
                "dimensions": "16x9",
            },
        }
        if title:
            body["title"] = title
        if theme_id:
            body["themeId"] = theme_id
        if num_cards:
            body["numCards"] = num_cards
        if export_as:
            body["exportAs"] = export_as
        if additional_instructions:
            body["additionalInstructions"] = additional_instructions

        payload = self._request("POST", "/generations", json=body)
        generation_id = payload.get("generationId")
        if not generation_id:
            raise GammaAPIError(f"Gamma API did not return generationId: {payload}")
        return generation_id

    def create_from_template(
        self,
        prompt: str,
        gamma_id: str,
        *,
        title: str | None = None,
        theme_id: str | None = None,
        export_as: str | None = "pptx",
    ) -> str:
        body: dict[str, Any] = {
            "prompt": prompt,
            "gammaId": gamma_id,
        }
        if title:
            body["title"] = title
        if theme_id:
            body["themeId"] = theme_id
        if export_as:
            body["exportAs"] = export_as

        payload = self._request("POST", "/generations/from-template", json=body)
        generation_id = payload.get("generationId")
        if not generation_id:
            raise GammaAPIError(f"Gamma API did not return generationId: {payload}")
        return generation_id

    def get_generation(self, generation_id: str) -> GammaGenerationResult:
        payload = self._request("GET", f"/generations/{generation_id}")
        credits = payload.get("credits") or {}
        return GammaGenerationResult(
            generation_id=generation_id,
            status=payload.get("status", "unknown"),
            gamma_id=payload.get("gammaId"),
            gamma_url=payload.get("gammaUrl"),
            export_url=payload.get("exportUrl"),
            credits_deducted=credits.get("deducted"),
            credits_remaining=credits.get("remaining"),
        )

    def wait_for_completion(
        self,
        generation_id: str,
        *,
        poll_interval: float = 5.0,
        timeout: float = 600.0,
    ) -> GammaGenerationResult:
        deadline = time.time() + timeout
        while time.time() < deadline:
            result = self.get_generation(generation_id)
            if result.status == "completed":
                return result
            if result.status == "failed":
                raise GammaAPIError(f"Gamma generation {generation_id} failed.")
            time.sleep(poll_interval)
        raise GammaAPIError(f"Gamma generation {generation_id} timed out.")

    def download_export(self, export_url: str, target_path: str) -> None:
        response = requests.get(export_url, timeout=self.timeout)
        response.raise_for_status()
        with open(target_path, "wb") as handle:
            handle.write(response.content)
