import logging
import requests
from pathlib import Path
from typing import Dict


logger = logging.getLogger(__name__)


def load_prompt_template() -> str:
    template_path = Path(__file__).parent.parent / "templates" / "prompt_template.txt"
    if template_path.exists():
        with open(template_path, "r") as f:
            return f.read()
    return ""


def build_prompt(current_data: str, ytd_trends: str) -> str:
    template = load_prompt_template()

    if template:
        prompt = template.format(current_week_data=current_data, ytd_trends=ytd_trends)
    else:
        prompt = f"""You are a business analyst helping summarize weekly reports.

## TASK
Analyze the following weekly report data and provide a professional summary with key highlights.

{current_data}

{ytd_trends}

## REQUIREMENTS
1. Summarize the key metrics and performance indicators
2. Identify significant changes compared to previous week
3. Highlight any anomalies or notable patterns
4. Provide 3-5 key takeaways in bullet points
5. Write in professional business English

## OUTPUT FORMAT
- Start with a brief executive summary (2-3 sentences)
- Follow with key highlights as bullet points
- Keep the total summary concise but informative
"""

    return prompt


def call_llm(prompt: str, config: Dict) -> str:
    api_key = config.get("api_key")
    model = config.get("model", "anthropic/claude-3-haiku")
    temperature = config.get("temperature", 0.7)
    max_tokens = config.get("max_tokens", 2000)

    if not api_key:
        raise ValueError("OpenRouter API key is not configured")

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://brand-weekly-report.local",
        "X-Title": "Brand Weekly Report",
    }

    if model.startswith("anthropic/"):
        provider = {"provider": {"only": ["Anthropic"]}}
    else:
        provider = {}

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens,
        **provider,
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=120)
        response.raise_for_status()

        data = response.json()
        content = data["choices"][0]["message"]["content"]

        logger.info(f"LLM call successful, response length: {len(content)} chars")
        return content

    except requests.exceptions.RequestException as e:
        logger.error(f"LLM API request failed: {e}")
        raise


def parse_summary(response: str) -> str:
    cleaned = response.strip()
    return cleaned
