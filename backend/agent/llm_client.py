"""
Tri-Analyst LLM Client.

Supports three independent AI analysts:
- Analyst Alpha: DeepSeek R1 (via Groq)
- Analyst Beta:  Qwen (via Groq)
- Analyst Gamma: Gemini 2.5 Flash (via Google AI Studio) — Senior Reviewer

Alpha + Beta run in parallel.  Gamma reviews both sequentially.
"""
from __future__ import annotations

import asyncio
import logging
import re

logger = logging.getLogger(__name__)


class LLMClient:
    """Manages three LLM providers for tri-analyst mode."""

    def __init__(self):
        import config

        self.alpha = None
        self.beta = None
        self.gamma = None

        if config.GROQ_API_KEY:
            self.alpha = {
                "name": "Llama 3.3 70B",
                "provider": "groq",
                "api_key": config.GROQ_API_KEY,
                "base_url": config.GROQ_BASE_URL,
                "model": config.ALPHA_MODEL,
            }
            self.beta = {
                "name": "Qwen3 32B",
                "provider": "groq",
                "api_key": config.GROQ_API_KEY,
                "base_url": config.GROQ_BASE_URL,
                "model": config.BETA_MODEL,
            }
            logger.info(
                "Groq analysts registered: %s (%s), %s (%s)",
                self.alpha["name"], self.alpha["model"],
                self.beta["name"], self.beta["model"],
            )

        if config.GOOGLE_API_KEY:
            self.gamma = {
                "name": "Gemini 2.5 Flash",
                "provider": "google",
                "api_key": config.GOOGLE_API_KEY,
                "model": config.GEMINI_MODEL,
            }
            logger.info(
                "Gemini analyst registered: %s (%s)",
                self.gamma["name"], self.gamma["model"],
            )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def tri_analyze(
        self,
        system_prompt: str,
        user_prompt: str,
        gamma_system: str | None = None,
        gamma_user_template: str | None = None,
        summaries_text: str = "",
        ticker: str = "",
        current_price: float = 0.0,
    ) -> dict:
        """Run Alpha + Beta in parallel, then Gamma reviews both.

        Returns
        -------
        dict with keys:
            mode: "tri" | "dual" | "single" | "template"
            analysts: list[dict]   — up to 3 analyst result dicts
            consensus: dict        — final verdict info
        """
        # --- No primary analysts available → template fallback -----------
        if not self.alpha and not self.beta:
            return {"mode": "template", "analysts": [], "consensus": None}

        # --- Step 1: run Alpha + Beta in parallel -----------------------
        tasks = []
        task_map = []  # track which index maps to which analyst
        if self.alpha:
            tasks.append(self._call_groq(self.alpha, system_prompt, user_prompt))
            task_map.append(self.alpha)
        if self.beta:
            tasks.append(self._call_groq(self.beta, system_prompt, user_prompt))
            task_map.append(self.beta)

        raw_results = await asyncio.gather(*tasks, return_exceptions=True)

        analyst_results: list[dict] = []
        for analyst, result in zip(task_map, raw_results):
            if isinstance(result, Exception):
                logger.warning("Analyst %s failed: %s", analyst["name"], result)
                analyst_results.append({
                    "name": analyst["name"],
                    "error": str(result),
                    "verdict": None,
                    "confidence": 0,
                    "text": f"[{analyst['name']} unavailable: {result}]",
                })
            else:
                # DeepSeek R1 returns reasoning in <think> tags — strip them
                clean_text = self._strip_thinking(result)
                parsed = self._parse_verdict(clean_text)
                analyst_results.append({
                    "name": analyst["name"],
                    "text": clean_text,
                    "verdict": parsed.get("verdict", "HOLD"),
                    "confidence": parsed.get("confidence", 50),
                    "price_target_low": parsed.get("price_target_low"),
                    "price_target_high": parsed.get("price_target_high"),
                    "error": None,
                })

        # Ensure we always have alpha_result and beta_result slots
        alpha_result = analyst_results[0] if len(analyst_results) > 0 else None
        beta_result = analyst_results[1] if len(analyst_results) > 1 else None

        # --- Step 2: run Gamma (Gemini) if available --------------------
        gamma_result = None
        valid_primary = [a for a in analyst_results if not a.get("error")]

        if self.gamma and valid_primary and gamma_system and gamma_user_template:
            try:
                # Build Gamma prompt with Alpha + Beta outputs
                a_text = alpha_result["text"] if alpha_result and not alpha_result.get("error") else "[Alpha unavailable]"
                a_verdict = alpha_result.get("verdict", "N/A") if alpha_result else "N/A"
                a_conf = alpha_result.get("confidence", 0) if alpha_result else 0
                b_text = beta_result["text"] if beta_result and not beta_result.get("error") else "[Beta unavailable]"
                b_verdict = beta_result.get("verdict", "N/A") if beta_result else "N/A"
                b_conf = beta_result.get("confidence", 0) if beta_result else 0

                gamma_user = gamma_user_template.format(
                    ticker=ticker,
                    current_price=current_price,
                    summaries=summaries_text,
                    alpha_text=a_text,
                    alpha_verdict=a_verdict,
                    alpha_confidence=a_conf,
                    beta_text=b_text,
                    beta_verdict=b_verdict,
                    beta_confidence=b_conf,
                )

                gamma_raw = await self._call_gemini(
                    self.gamma, gamma_system, gamma_user,
                )
                gamma_parsed = self._parse_verdict(gamma_raw)
                gamma_result = {
                    "name": "Gemini 2.5 Flash — Senior Review",
                    "text": gamma_raw,
                    "verdict": gamma_parsed.get("verdict", "HOLD"),
                    "confidence": gamma_parsed.get("confidence", 50),
                    "price_target_low": gamma_parsed.get("price_target_low"),
                    "price_target_high": gamma_parsed.get("price_target_high"),
                    "error": None,
                }
            except Exception as exc:
                logger.warning("Gamma analyst (Gemini) failed: %s", exc)
                gamma_result = {
                    "name": "Gemini 2.5 Flash — Senior Review",
                    "error": str(exc),
                    "verdict": None,
                    "confidence": 0,
                    "text": f"[Gemini unavailable: {exc}]",
                }

        # --- Step 3: assemble final return ------------------------------
        all_analysts = list(analyst_results)
        if gamma_result:
            all_analysts.append(gamma_result)

        valid_count = len([a for a in all_analysts if not a.get("error")])
        gamma_ok = gamma_result and not gamma_result.get("error")

        if valid_count >= 3 and gamma_ok:
            mode = "tri"
        elif valid_count >= 2:
            mode = "dual"
        elif valid_count >= 1:
            mode = "single"
        else:
            mode = "template"

        consensus = self._build_consensus(all_analysts, gamma_ok)
        return {"mode": mode, "analysts": all_analysts, "consensus": consensus}

    # Keep backward-compat alias
    async def dual_analyze(self, system_prompt: str, user_prompt: str) -> dict:
        """Legacy 2-analyst call (no Gamma review)."""
        return await self.tri_analyze(system_prompt, user_prompt)

    # ------------------------------------------------------------------
    # Provider calls
    # ------------------------------------------------------------------

    async def _call_groq(self, analyst: dict, system: str, user: str) -> str:
        """Call a Groq model (OpenAI-compatible API)."""
        from openai import AsyncOpenAI

        client = AsyncOpenAI(
            api_key=analyst["api_key"],
            base_url=analyst["base_url"],
        )
        response = await client.chat.completions.create(
            model=analyst["model"],
            max_tokens=8192,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return response.choices[0].message.content

    async def _call_gemini(self, analyst: dict, system: str, user: str) -> str:
        """Call Google Gemini via the google-genai SDK."""
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=analyst["api_key"])
        response = await client.aio.models.generate_content(
            model=analyst["model"],
            contents=user,
            config=types.GenerateContentConfig(
                system_instruction=system,
                max_output_tokens=4096,
            ),
        )
        return response.text

    # ------------------------------------------------------------------
    # Parsing helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _strip_thinking(text: str) -> str:
        """Remove <think>...</think> blocks from DeepSeek R1 reasoning output."""
        return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()

    def _parse_verdict(self, text: str) -> dict:
        result: dict = {"verdict": "HOLD", "confidence": 50}
        for pattern, verdict in [
            (r"STRONG\s*BUY", "STRONG BUY"),
            (r"STRONG\s*SELL", "STRONG SELL"),
            (r"\bBUY\b", "BUY"),
            (r"\bSELL\b", "SELL"),
            (r"\bHOLD\b", "HOLD"),
        ]:
            if re.search(pattern, text, re.IGNORECASE):
                result["verdict"] = verdict
                break
        m = re.search(r"confidence[:\s]*(\d{1,3})", text, re.IGNORECASE)
        if m:
            result["confidence"] = min(100, max(0, int(m.group(1))))
        m = re.search(
            r"price\s*target[:\s]*\$?([\d.]+)\s*[-\u2013to]+\s*\$?([\d.]+)",
            text,
            re.IGNORECASE,
        )
        if m:
            result["price_target_low"] = float(m.group(1))
            result["price_target_high"] = float(m.group(2))
        return result

    def _build_consensus(self, analyst_results: list[dict], gamma_ok: bool = False) -> dict:
        valid = [a for a in analyst_results if not a.get("error")]
        if not valid:
            return {"verdict": "N/A", "confidence": 0, "agreement": "N/A"}

        # If Gamma succeeded, use Gamma as the final word
        gamma_analysts = [a for a in valid if "Senior Review" in a.get("name", "")]
        if gamma_ok and gamma_analysts:
            gamma = gamma_analysts[0]
            # Still compute agreement from primary analysts
            primary = [a for a in valid if "Senior Review" not in a.get("name", "")]
            score_map = {"STRONG BUY": 5, "BUY": 4, "HOLD": 3, "SELL": 2, "STRONG SELL": 1}
            if len(primary) >= 2:
                scores = [score_map.get(a["verdict"], 3) for a in primary]
                spread = max(scores) - min(scores)
                if spread <= 1:
                    agreement = "STRONG AGREEMENT"
                elif spread <= 2:
                    agreement = "PARTIAL AGREEMENT"
                else:
                    agreement = "DIVERGENT"
            else:
                agreement = "SINGLE ANALYST"
                spread = 0
            return {
                "verdict": gamma["verdict"],
                "confidence": gamma["confidence"],
                "agreement": agreement,
                "score_spread": spread,
                "reviewed_by": gamma["name"],
            }

        # Fallback: average across available analysts
        if len(valid) == 1:
            return {
                "verdict": valid[0]["verdict"],
                "confidence": valid[0]["confidence"],
                "agreement": "SINGLE ANALYST",
            }
        score_map = {"STRONG BUY": 5, "BUY": 4, "HOLD": 3, "SELL": 2, "STRONG SELL": 1}
        reverse_map = {v: k for k, v in score_map.items()}
        scores = [score_map.get(a["verdict"], 3) for a in valid]
        avg_score = sum(scores) / len(scores)
        avg_conf = sum(a["confidence"] for a in valid) / len(valid)
        spread = max(scores) - min(scores)
        if spread <= 1:
            agreement = "STRONG AGREEMENT"
        elif spread <= 2:
            agreement = "PARTIAL AGREEMENT"
        else:
            agreement = "DIVERGENT"
        return {
            "verdict": reverse_map.get(round(avg_score), "HOLD"),
            "confidence": round(avg_conf),
            "agreement": agreement,
            "score_spread": spread,
        }
