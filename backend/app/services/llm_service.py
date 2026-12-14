"""
Provider-agnostic LLM service.
Supports: openai, anthropic, azure_openai, ollama (local), and any OpenAI-compatible endpoint.
"""
import json
import logging
from typing import Optional, Dict, Any, List
from app.config import settings

logger = logging.getLogger(__name__)


class LLMResponse:
    def __init__(self, content: str, model: str, provider: str, tokens_used: Optional[int] = None):
        self.content = content
        self.model = model
        self.provider = provider
        self.tokens_used = tokens_used

    def parse_json(self) -> Any:
        """Extract JSON from response, handling markdown code blocks."""
        text = self.content.strip()
        # Strip markdown code fences
        if text.startswith("```"):
            lines = text.split("\n")
            # Remove first line (```json or ```) and last line (```)
            inner = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])
            text = inner.strip()
        return json.loads(text)


class LLMService:
    def __init__(self):
        self.provider = settings.llm_provider.lower()
        self.model = settings.llm_model
        self.api_key = settings.llm_api_key
        self.base_url = settings.llm_base_url

    async def complete(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.1,
    ) -> LLMResponse:
        """Send a completion request to the configured LLM provider."""
        if not self.api_key:
            raise ValueError(
                "LLM_API_KEY is not configured. Set it in .env to enable AI features."
            )

        if self.provider in ("openai", "azure_openai", "openai_compatible"):
            return await self._openai_complete(prompt, system_prompt, max_tokens, temperature)
        elif self.provider == "anthropic":
            return await self._anthropic_complete(prompt, system_prompt, max_tokens, temperature)
        elif self.provider == "ollama":
            return await self._ollama_complete(prompt, system_prompt, max_tokens, temperature)
        else:
            # Default: try OpenAI-compatible
            return await self._openai_complete(prompt, system_prompt, max_tokens, temperature)

    async def _openai_complete(
        self, prompt: str, system_prompt: Optional[str], max_tokens: int, temperature: float
    ) -> LLMResponse:
        from openai import AsyncOpenAI

        client_kwargs: Dict[str, Any] = {"api_key": self.api_key}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url

        client = AsyncOpenAI(**client_kwargs)
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = await client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        content = response.choices[0].message.content or ""
        tokens = response.usage.total_tokens if response.usage else None
        return LLMResponse(content=content, model=self.model, provider=self.provider, tokens_used=tokens)

    async def _anthropic_complete(
        self, prompt: str, system_prompt: Optional[str], max_tokens: int, temperature: float
    ) -> LLMResponse:
        import anthropic

        client = anthropic.AsyncAnthropic(api_key=self.api_key)
        kwargs: Dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_prompt:
            kwargs["system"] = system_prompt

        response = await client.messages.create(**kwargs)
        content = response.content[0].text if response.content else ""
        return LLMResponse(content=content, model=self.model, provider="anthropic")

    async def _ollama_complete(
        self, prompt: str, system_prompt: Optional[str], max_tokens: int, temperature: float
    ) -> LLMResponse:
        import httpx

        base = self.base_url or "http://localhost:11434"
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{base}/api/chat",
                json={"model": self.model, "messages": messages, "stream": False},
            )
            resp.raise_for_status()
            data = resp.json()
            content = data.get("message", {}).get("content", "")
        return LLMResponse(content=content, model=self.model, provider="ollama")

    async def extract_structured(
        self,
        text: str,
        schema_description: str,
        output_schema: Dict[str, Any],
        context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Extract structured JSON from document text using the LLM.
        Returns parsed dict or raises on failure.
        """
        system = (
            "You are a senior highway engineering analyst reviewing DPR documents for NHAI. "
            "Extract ONLY information explicitly present in the provided text. "
            "Do NOT invent or infer values not present in the source. "
            "Return ONLY valid JSON matching the requested schema. "
            "If a field is not found, use null. "
            "Include page_reference where possible."
        )

        prompt = f"""Extract the following engineering information from this document text.

SCHEMA DESCRIPTION:
{schema_description}

EXPECTED OUTPUT SCHEMA:
{json.dumps(output_schema, indent=2)}

{f'CONTEXT: {context}' if context else ''}

DOCUMENT TEXT:
{text[:8000]}

Return ONLY the JSON object. Do not include explanations outside the JSON."""

        response = await self.complete(prompt, system_prompt=system, temperature=0.0)
        return response.parse_json()

    async def generate_observation_description(
        self,
        finding: Dict[str, Any],
        evidence: List[Dict[str, Any]],
    ) -> str:
        """Generate a human-readable observation description with evidence."""
        system = (
            "You are a senior highway engineering reviewer writing formal DPR review observations. "
            "Be precise, factual, and reference specific values and document sources. "
            "Every claim must be backed by the provided evidence. "
            "Do not fabricate technical requirements or clause numbers."
        )

        prompt = f"""Write a formal observation description for the following finding.

FINDING:
{json.dumps(finding, indent=2)}

EVIDENCE:
{json.dumps(evidence, indent=2)}

Write a clear, professional observation (3-5 sentences) that:
1. States what was found
2. Cites specific values from each document
3. Explains the discrepancy or issue
4. References applicable standards only if explicitly provided in the evidence

Return only the observation text, no JSON."""

        response = await self.complete(prompt, system_prompt=system, temperature=0.1)
        return response.content.strip()


# Singleton
llm_service = LLMService()
