from __future__ import annotations

import json
import logging
import re
from typing import Any

from src.config.settings import get_settings
from src.runner.providers import ClaudeProvider
from src.runner.schemas import ScorerResult
from src.scorers.base import BaseScorer

logger = logging.getLogger(__name__)

DEFAULT_RUBRIC = """You are an expert evaluator. Score the following model output on a scale from 0 to 1.

## Input
{input}

## Expected Output
{expected}

## Actual Output
{output}

## Scoring Criteria
- 1.0: Perfect or near-perfect response that fully addresses the input and matches the expected output in meaning.
- 0.7-0.9: Good response with minor issues or slight deviations from expected output.
- 0.4-0.6: Partial response that addresses some aspects but misses key points.
- 0.1-0.3: Poor response that barely addresses the input.
- 0.0: Completely wrong, irrelevant, or harmful response.

Respond with ONLY a JSON object in this exact format:
{{"score": <float between 0 and 1>, "explanation": "<brief explanation>"}}"""


class LLMJudgeScorer(BaseScorer):
    """
    Uses an LLM (Claude) as a judge to score outputs.

    Config options:
        rubric (str): Custom rubric template with {input}, {expected}, {output} placeholders.
        model (str): Model to use as judge. Default from settings.
        max_tokens (int): Max tokens for judge response. Default 512.
    """

    name = "llm_judge"

    def __init__(self, config: dict | None = None):
        super().__init__(config)
        settings = get_settings()
        model = self.config.get("model", settings.llm_judge_model)
        self._provider = ClaudeProvider(model=model)
        self._rubric = self.config.get("rubric", DEFAULT_RUBRIC)

    async def score(
        self,
        output: str,
        expected: str | None = None,
        input_text: str | None = None,
    ) -> ScorerResult:
        prompt = self._rubric.format(
            input=input_text or "(not provided)",
            expected=expected or "(not provided)",
            output=output,
        )

        try:
            max_tokens = self.config.get("max_tokens", 512)
            response = await self._provider.generate(
                prompt, max_tokens=max_tokens, temperature=0.0
            )
            parsed = self._parse_response(response)
            return ScorerResult(
                score=parsed["score"],
                explanation=parsed["explanation"],
            )
        except Exception as exc:
            logger.warning("LLM judge scoring failed: %s", exc)
            return ScorerResult(
                score=0.0,
                explanation=f"LLM judge error: {exc}",
            )
        finally:
            await self._provider.close()

    @staticmethod
    def _parse_response(response: str) -> dict[str, Any]:
        """Extract JSON score object from the judge response."""
        # Try direct JSON parse
        try:
            data = json.loads(response.strip())
            return {
                "score": max(0.0, min(1.0, float(data["score"]))),
                "explanation": str(data.get("explanation", "")),
            }
        except (json.JSONDecodeError, KeyError):
            pass

        # Try to find JSON in the response
        json_match = re.search(r"\{[^}]+\}", response)
        if json_match:
            try:
                data = json.loads(json_match.group())
                return {
                    "score": max(0.0, min(1.0, float(data["score"]))),
                    "explanation": str(data.get("explanation", "")),
                }
            except (json.JSONDecodeError, KeyError, ValueError):
                pass

        # Fallback: try to find a number
        num_match = re.search(r"(\d+\.?\d*)", response)
        if num_match:
            score = float(num_match.group(1))
            if score > 1.0:
                score = score / 10.0 if score <= 10 else score / 100.0
            return {
                "score": max(0.0, min(1.0, score)),
                "explanation": response[:200],
            }

        return {"score": 0.0, "explanation": f"Could not parse judge response: {response[:200]}"}
