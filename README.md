# ✍️ AI Writing Assistant (SaaS Platform)

![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)
![React](https://img.shields.io/badge/react-%2320232a.svg?style=for-the-badge&logo=react&logoColor=%2361DAFB)
![PostgreSQL](https://img.shields.io/badge/postgresql-4169e1?style=for-the-badge&logo=postgresql&logoColor=white)
![Gemini](https://img.shields.io/badge/Google%20Gemini-8E75B2?style=for-the-badge&logo=google&logoColor=white)
![Security](https://img.shields.io/badge/Security-Enterprise%20Grade-success?style=for-the-badge)

A production-ready, highly secure AI Writing Assistant SaaS built with **FastAPI**, **React**, **PostgreSQL**, and **Google's Gemini API**. This platform allows users to generate premium AI content (blog posts, ad copy, emails, etc.) with real-time text streaming, personal generation history, and per-user word quotas.

This project was built with a **"Security-First"** mindset, defending against the OWASP Top 10, SaaS-specific attack vectors, and LLM usage vulnerabilities.

## ✨ Core Features

- **Real-Time AI Streaming**: Lightning-fast content generation utilizing `gemini-2.5-flash` with a real-time streaming UI.
- **Per-User Quotas**: Database-tracked word limits seamlessly deducted upfront to prevent API drainage and race conditions.
- **Rich Dashboard**: History tracking, 1-click copy native clipboard integration, and dynamic quota badges.
- **Robust Authentication**: Full user lifecycle including Registration, Login, Email Verification (OTP), and Password Resets via secure SMTP.

## 🛡️ Enterprise-Grade Security Architecture

This repository has been extensively hardened against modern vulnerabilities:

- **Bulletproof Session Management**: Uses **Rotating Refresh Tokens** with family lineage tracking to instantly detect and neutralize replay attacks. Tokens are securely stored in `HttpOnly`, `Secure`, `SameSite=Lax` cookies to prevent XSS exfiltration.
- **CSRF Defense**: Custom middleware implementing the **Double-Submit Cookie Pattern** validating `X-CSRF-Token` headers.
- **Database Hardening**: 100% immune to SQL/NoSQL Injection via strict SQLAlchemy parameterized ORM queries. OTPs and passwords are irreversibly hashed (Bcrypt) and validated using timing-attack safe comparisons.
- **Strict Network & Content Policies**: 
  - Locked down **CORS** configurations (no wildcards).
  - Advanced **Security Headers**: HSTS (`Strict-Transport-Security`), strict `Content-Security-Policy`, `X-Frame-Options: DENY` (Clickjacking prevention), and `nosniff`.
  - **Mobile Cache Prevention**: Global `Cache-Control: no-store` headers to prevent iOS/iPadOS browsers from caching sensitive JSON data to device storage.
- **DoS & API Abuse Prevention**: 
  - **Rate Limiting**: Endpoint-specific limits (e.g., 5/min for login, 10/min for generation) powered by `slowapi`.
  - **LPDos Mitigation**: Strict Pydantic schemas capping prompt payload lengths (`max_length=2000`) and preventing JSON bombs.
- **Failsafe Audit Logging**: Asynchronous database commits are wrapped in fail-safes. Database failures write lost content to an emergency restricted file, avoiding PII leakage into standard application stdout monitors.

## 🛠️ Tech Stack

**Backend:** Python 3.12+, FastAPI, SQLAlchemy (AsyncPG), Alembic, Pydantic v2, PyJWT, Passlib, Slowapi.

**Frontend:** React (Vite), Tailwind CSS, Axios.

## 🚀 How to Run Locally

### Prerequisites
Before you begin, ensure you have the following installed on your system:
- **Node.js** (v18 or higher)
- **Python** (3.10 or higher)
- **PostgreSQL** (running locally or via Docker)
- A **Google Gemini API Key** (Get one from [Google AI Studio](https://aistudio.google.com/))
- An **SMTP App Password** (e.g., Gmail App Password for sending verification emails)

### 1. Clone the Repository
```bash
git clone https://github.com/krish-the-goat/AI-writing-assistant.git
cd AI-writing-assistant
```

### 2. Database Setup
Ensure PostgreSQL is running on your machine and create a new database for the project:
```sql
CREATE DATABASE ai_writer_db;
```

### 3. Backend Setup
Open a terminal and navigate to the `backend` directory:
```bash
cd backend

# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create your environment variables file
cp .env.example .env
```

**Configure `.env`**:
Open the `backend/.env` file in your editor and fill in the required credentials:
- `DATABASE_URL=postgresql+asyncpg://<USER>:<PASSWORD>@localhost/ai_writer_db`
- `GEMINI_API_KEY=your_gemini_api_key_here`
- `SMTP_USER=your_email@gmail.com`
- `SMTP_PASSWORD=your_app_specific_password`
- `SECRET_KEY=generate_a_random_secure_string`

**Run Migrations & Start Server**:
```bash
# Apply database migrations
alembic upgrade head

# Start the FastAPI backend
uvicorn main:app --reload
```
The backend API will now be running at `http://localhost:8000`.

### 4. Frontend Setup
Open a **new** terminal window and navigate to the `frontend` directory:
```bash
cd frontend

# Install Node modules
npm install

# Start the Vite development server
npm run dev
```
The frontend will now be accessible at `http://localhost:5173`. 

🎉 **You're all set!** Open the frontend URL in your browser to start generating content.
