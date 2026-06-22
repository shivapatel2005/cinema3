# 🎬 CineMate AI — Autonomous Movie Recommendation Agent

> **GENAI Internship — Milestone 2** | Built by Shiva Patel

---

## Overview

**CineMate AI** is an autonomous AI agent that recommends movies tailored to your taste. Unlike a basic chatbot, CineMate **plans**, **acts**, and **remembers** — fetching real-time movie data from TMDB and generating intelligent, personalized recommendations using the Groq LLM (llama3-70b-8192).

---

## ✨ Features

- 🧠 **Multi-step task planning** — breaks your request into logical steps, executed sequentially
- 🎬 **Real-time TMDB integration** — live movie search with posters, ratings, and overviews
- 💾 **Session memory** — remembers your genres, actors, and language preferences across the conversation
- 🤖 **Groq-powered AI** — llama3-70b generates personalized recommendations and explains why each movie fits
- 🎨 **Netflix-inspired UI** — dark glassmorphism design with smooth animations
- 📱 **Fully responsive** — works great on mobile and desktop

---

## 🤖 Agent Capabilities (Milestone 2)

### 1. Multi-Step Task Planning & Execution
The agent breaks every request into visible steps:
```
🧠 Planning your movie request...
🔍 Identifying your movie preferences...
🎭 Detected genre: thriller
🎬 Searching TMDB movie database...
🤖 Generating personalized recommendations with AI...
✅ Recommendations ready!
```

### 2. Tool / API Integration
- **TMDB API** — searches movies dynamically, fetches posters, ratings, overviews, and release dates
- **Groq API** — llama3-70b-8192 generates intelligent recommendations with explanations
- Graceful fallback if either API is unavailable

### 3. Context Memory & Decision Making
- Remembers **favorite genres**, **actors**, and **preferred languages**
- Tracks **previously recommended movies** to avoid repetition
- Injects memory into every AI prompt for automatic personalization
- Memory persists throughout the session and is displayed in the sidebar

---

## 🛠 Tech Stack

| Layer     | Technology             |
|-----------|------------------------|
| Frontend  | HTML, CSS, JavaScript  |
| Backend   | Python Flask           |
| AI Model  | Groq — llama3-70b-8192 |
| Movie API | TMDB                   |
| Deployment| Render                 |

---

## ⚙️ Setup Instructions (Local)

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/cinemate-ai.git
cd cinemate-ai
```

### 2. Create virtual environment
```bash
python -m venv venv
source venv/bin/activate      # Mac/Linux
venv\Scripts\activate         # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
cp .env.example .env
```
Open `.env` and add your API keys:
```
GROQ_API_KEY=your_groq_api_key
TMDB_API_KEY=your_tmdb_api_key
SECRET_KEY=any_random_string
```

### 5. Run the app
```bash
python app.py
```
Open your browser at: **http://localhost:5000**

---

## 🔑 Environment Variables

| Variable      | Where to Get                                         |
|---------------|------------------------------------------------------|
| GROQ_API_KEY  | https://console.groq.com → Create API Key            |
| TMDB_API_KEY  | https://www.themoviedb.org/settings/api → Request Key|
| SECRET_KEY    | Any random string (use `python -c "import secrets; print(secrets.token_hex(32))"`) |

> ⚠️ **Never commit your `.env` file to GitHub. It is already in `.gitignore`.**

---

## 🚀 Deployment to Render

### Step 1 — Push to GitHub
```bash
git init
git add .
git commit -m "Initial commit — CineMate AI"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/cinemate-ai.git
git push -u origin main
```

### Step 2 — Deploy on Render
1. Go to [https://render.com](https://render.com) and log in
2. Click **New → Web Service**
3. Connect your GitHub repository
4. Configure:
   - **Name:** `cinemate-ai`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
5. Add environment variables:
   - `GROQ_API_KEY` → your Groq key
   - `TMDB_API_KEY` → your TMDB key
   - `SECRET_KEY` → random string
6. Click **Create Web Service**
7. Copy your public URL (e.g. `https://cinemate-ai.onrender.com`)

---

## 📸 Screenshots

> *(Add screenshots of the app here after deployment)*

| Feature | Screenshot |
|---------|------------|
| Chat Interface | |
| Movie Cards | |
| Memory Sidebar | |

---

## 👤 Author

**Shiva Patel**
Built for **GENAI Internship — Milestone 2**

---

## 📝 License

This project was built for educational purposes as part of the GENAI Internship program.
