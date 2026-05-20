"""Groq tabanlı AI işlemleri."""
from __future__ import annotations

from flask import current_app
from groq import Groq


class AIService:
    def generate_summary_and_seo(self, text: str, max_tokens: int = 150) -> dict:
        api_key = current_app.config.get("GROQ_API_KEY")
        if not api_key:
            current_app.logger.warning("GROQ_API_KEY not configured")
            return {"summary": "", "seo_titles": []}

        prompt = (
            "Verilen metin için kısa bir Türkçe özet (maks 40 kelime) ve 3 kısa SEO başlık önerisi üret.\n\n"
            f"Metin:\n{text}\n\n"
            "Çıktı formatı:\nSummary: <özet>\nSEO:\n- <başlık1>\n- <başlık2>\n- <başlık3>\n"
        )
        try:
            client = Groq(api_key=api_key)
            resp = client.chat.completions.create(
                model="mixtral-8x7b-32768",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=0.5,
            )
            return self._parse_summary_response(resp.choices[0].message.content.strip())
        except Exception as e:
            current_app.logger.error("Groq API error: %s", e)
            return {"summary": "", "seo_titles": []}

    def translate_content(
        self, title: str, summary: str, body: str, target_lang: str
    ) -> dict[str, str]:
        api_key = current_app.config.get("GROQ_API_KEY")
        if not api_key:
            return {"title": title, "summary": summary, "body": body}

        prompt = (
            f"You are a professional translator. Translate to {target_lang}.\n"
            "Preserve Markdown. Output format:\n"
            "---TITLE---\n...\n---SUMMARY---\n...\n---BODY---\n...\n\n"
            f"---TITLE---\n{title}\n---SUMMARY---\n{summary}\n---BODY---\n{body}"
        )
        try:
            client = Groq(api_key=api_key)
            resp = client.chat.completions.create(
                model="mixtral-8x7b-32768",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=3000,
                temperature=0.3,
            )
            out = resp.choices[0].message.content.strip()
            return {
                "title": self._extract_section(out, "TITLE", title),
                "summary": self._extract_section(out, "SUMMARY", summary),
                "body": self._extract_section(out, "BODY", body, last=True),
            }
        except Exception as e:
            current_app.logger.error("Translation error: %s", e)
            return {"title": title, "summary": summary, "body": body}

    @staticmethod
    def _parse_summary_response(out: str) -> dict:
        summary = ""
        seo_titles: list[str] = []
        for line in (l.strip() for l in out.splitlines() if l.strip()):
            if line.lower().startswith("summary:"):
                summary = line.split(":", 1)[1].strip()
            elif line.startswith("-"):
                seo_titles.append(line.lstrip("- ").strip())
        return {"summary": summary, "seo_titles": seo_titles}

    @staticmethod
    def _extract_section(text: str, name: str, default: str, last: bool = False) -> str:
        marker = f"---{name}---"
        if marker not in text:
            return default
        parts = text.split(marker)
        if last:
            return parts[-1].strip() if len(parts) > 1 else default
        if len(parts) < 2:
            return default
        content = parts[1]
        for other in ("TITLE", "SUMMARY", "BODY"):
            if other != name:
                end = f"---{other}---"
                if end in content:
                    content = content.split(end)[0]
        return content.strip() or default


def get_ai_service() -> AIService:
    return AIService()
