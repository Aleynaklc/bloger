# app/blog/utils.py
import os
import time
from slugify import slugify
from groq import Groq
from markdown import markdown
import bleach
from sqlalchemy.exc import IntegrityError
from flask import current_app
from ..extensions import db
from ..models import Post

# Allowed tags/attributes for sanitized HTML (bleach)


ALLOWED_TAGS = bleach.sanitizer.ALLOWED_TAGS.union({
    "p", "pre", "span", "h1", "h2", "h3", "h4", "h5", "h6",
    "img", "blockquote", "code", "ul", "ol", "li", "strong", "em",
    "iframe"  # Video (YouTube, Vimeo) eklemek için
})

ALLOWED_ATTRIBUTES = {
    **bleach.sanitizer.ALLOWED_ATTRIBUTES,
    "img": ["src", "alt", "title"],
    "a": ["href", "title", "rel"],
    "iframe": ["src", "width", "height", "frameborder", "allow", "allowfullscreen", "title"]
}

def render_markdown_to_html(md_text: str) -> str:
    """
    Markdown -> HTML dönüşümü ve XSS temizleme.
    """
    html = markdown(md_text, extensions=["fenced_code", "codehilite"])
    clean = bleach.clean(html, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRIBUTES, strip=True)
    return clean

def generate_unique_slug(title: str, model=Post):
    """
    Basit slug üretir, veritabanında çakışma varsa sonuna -1, -2 ekler.
    """
    base = slugify(title)[:220] or "post"
    slug = base
    index = 1
    while model.query.filter_by(slug=slug).first():
        slug = f"{base}-{index}"
        index += 1
    return slug

def estimate_read_time(text: str) -> int:
    words = len(text.split())
    return max(1, words // 200)

def generate_summary_and_seo(text: str, max_tokens: int = 150):
    """
    OpenAI'ye kısa bir özet ve 3 SEO başlık önerisi istemek için helper.
    """
    api_key = current_app.config.get("GROQ_API_KEY")
    if not api_key:
        return {"summary": "", "seo_titles": []}

    prompt = (
        "Verilen metin için kısa bir Türkçe özet (maks 40 kelime) ve 3 kısa SEO başlık önerisi üret.\n\n"
        f"Metin:\n{text}\n\n"
        "Çıktı formatı:\nSummary: <özet>\nSEO:\n- <başlık1>\n- <başlık2>\n- <başlık3>\n"
    )
    try:
        client = Groq(api_key=api_key)
        resp = client.chat.completions.create(
            model="mixtral-8x7b-32768", # veya llama3-8b-8192
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.5
        )
        out = resp.choices[0].message.content.strip()
        # Basit parse
        summary = ""
        seo_titles = []
        lines = [l.strip() for l in out.splitlines() if l.strip()]
        for line in lines:
            if line.lower().startswith("summary:"):
                summary = line.split(":", 1)[1].strip()
            elif line.startswith("-"):
                seo_titles.append(line.lstrip("- ").strip())
        return {"summary": summary, "seo_titles": seo_titles}
    except Exception as e:
        # Hata durumunda boş dön (rate limit vb. olabilir)
        return {"summary": "", "seo_titles": []}
