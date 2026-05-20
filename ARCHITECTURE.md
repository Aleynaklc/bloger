# SmartWrites — Mimari

Bu proje **katmanlı Flask uygulaması** olarak düzenlenmiştir. Amaç: HTTP, iş kuralları ve veri erişimini ayırarak gelecekte test, API genişletmesi ve ekip çalışmasını kolaylaştırmak.

## Dizin yapısı

```
app/
├── __init__.py          # create_app() — uygulama fabrikası
├── cli.py               # Flask CLI (init-db)
├── extensions.py        # db, mail, jwt, babel, …
├── config/              # Ortam yapılandırması
├── core/                # Uygulama iskeleti (blueprint kayıt, jinja, şema)
├── models/              # SQLAlchemy ORM
├── repositories/        # Veri erişim katmanı (sorgular)
├── services/            # İş kuralları
├── utils/               # Saf yardımcılar (markdown, slug)
├── blueprints/          # HTTP controller (ince route’lar)
│   ├── main/
│   ├── auth/
│   ├── blog/
│   └── api/
├── templates/
└── static/
```

## Katman sorumlulukları

| Katman | Ne yapar | Ne yapmaz |
|--------|----------|-----------|
| **blueprints/** | İstek/yanıt, form, redirect, flash | Karmaşık SQL, Groq çağrısı |
| **services/** | Kayıt, fikir oluşturma, beğeni, e-posta tetikleme | `request`, `render_template` |
| **repositories/** | Sorgu, sayfalama, `get_by_*` | Flash mesajı, JWT |
| **models/** | Tablo şeması, `set_password`, ilişkiler | Sayfalama filtreleri |
| **utils/** | Markdown, slug (framework bağımsız) | `db.session` |

## Veri akışı (örnek: fikir oluşturma)

```
HTTP POST /blog/create
    → blueprints/blog/routes.py (form doğrula)
    → services/post_service.py (AI özet, slug, etiket)
    → repositories/post_repository.py (kaydet)
    → models/post.py
```

## Yapılandırma

- `FLASK_ENV`: `development` | `testing` | `production`
- `app.config.get_config()` ile sınıf seçimi
- Testler: `TestingConfig` (bellek içi SQLite)

## Yeni özellik ekleme rehberi

1. Gerekirse `models/` altına alan ekle.
2. Sorgular için `repositories/` metodu yaz.
3. Kurallar `services/` içinde toplansın.
4. `blueprints/.../routes.py` yalnızca service çağırıp şablon dönsün.
5. Yeni modül için `blueprints/<modül>/` + `core/blueprints.py` kaydı.

## Geriye dönük uyumluluk

- `from app.models import User, Post` — aynı kalır (`models/__init__.py`).
- `from app.config import TestingConfig` — aynı kalır.

## Komutlar

```bash
python run.py
flask --app run:app init-db
pytest
```
