# 🚀 SmartWrites: Influencer Idea Hub

**SmartWrites** is an **AI (Groq)** powered "Idea and Interaction Network" where influencers and content creators share new content ideas, project drafts, and visions, while other creators can evaluate and interact with these ideas.

## ✨ Features

- **AI-Powered Idea Assistant:** Automatic SEO title and summary generation for shared ideas using Groq AI.
- **Interaction & Evaluation:** Allow other influencers to support (like), save (bookmark), and leave comments/evaluations on ideas.
- **Markdown Support:** Present your ideas with rich content using Markdown format.
- **Email Notifications:** Asynchronous email notifications to all members when an influencer in the network shares a new idea.
- **Idea Discovery:** Discover trending projects on the platform with pagination and search functionalities.
- **Advanced Security:** User sessions and REST API infrastructure protected with Flask-Login and JWT.

## 🛠️ Technologies Used

- **AI & NLP:** Groq API (`mixtral-8x7b-32768`)
- **Other:** Bleach (XSS Protection), Python-Slugify, Markdown
- **Database:** SQLite (Development) / PostgreSQL (Production-ready)

## ⚙️ Setup and Installation

Follow the steps below to run the project on your local machine:

### 1. Clone the Repository
```bash
git clone https://github.com/Aleynaklc/bloger.git
cd smartbloger
```

### 2. Sanal Ortam (Virtual Environment) Oluşturun
```bash
python -m venv venv
source venv/bin/activate  # Windows için: venv\Scripts\activate
```

### 3. Gerekli Paketleri Yükleyin
```bash
pip install -r requirements.txt
```

### 4. Çevre Değişkenlerini (Environment Variables) Ayarlayın
`.env.example` dosyasının kopyasını oluşturarak `.env` olarak adlandırın ve içindeki bilgileri doldurun:
```bash
cp .env.example .env
```
*Not: OpenAI API anahtarınızı ve E-Posta SMTP ayarlarınızı .env dosyasına girmeyi unutmayın.*

### 5. Veritabanını Başlatın
```bash
flask --app run:app init-db
# veya migration kullanıyorsanız:
flask --app run:app db upgrade
```

### 6. Uygulamayı Çalıştırın
```bash
python run.py
```
Varsayılan adres: `http://127.0.0.1:5001` (macOS'ta 5000 genelde AirPlay tarafından kullanılır).

Mimari ayrıntılar için [ARCHITECTURE.md](ARCHITECTURE.md) dosyasına bakın.

## 🤝 Katkıda Bulunma

Katkılarınızı bekliyoruz! Lütfen bir "Pull Request" açmadan önce projeyi forklayın ve kendi branch'inizde geliştirmelerinizi yapın.

## 📝 Lisans

Bu proje MIT Lisansı altında lisanslanmıştır.