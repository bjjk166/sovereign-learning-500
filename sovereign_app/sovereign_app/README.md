# 👑 Sovereign Learning OS
**Your Personal English Learning System — B2 → C1**

---

## 🆕 What Changed in This Version

- ✅ Fixed the `get_errors` crash on the Error Vault page
- ✅ Fully responsive design — works cleanly on phone, tablet, and desktop
- ✅ Courses page redesigned: **choose a course first** (ZAmerican / Gateway B1 / Abeer), then a sub-topic, then episodes
- ✅ Gateway B1 now properly counted everywhere (74 items across 4 real units: Employment, Interview, Abbreviations, Describe Yourself)
- ✅ New "🔔 Upcoming Reviews" reminder banner on Command Center — tells you exactly what to review and when
- ✅ Vocabulary page: Source and Session/Topic are now dropdowns tied to your actual courses (no free typing = no messy data)
- ✅ Removed the confusing duplicate "Review Date" — Neural SRS is now the single source of truth for all reviews
- ✅ Added tooltips explaining "Ready for Story?" / "Story Made?" and why Error Vault matters

---

## 🚀 Setup in 5 Steps (One Time Only)

### Step 1: Create GitHub Account
Go to **github.com** → Sign up (free)

### Step 2: Create New Repository
**+** (top right) → New repository → name it `sovereign-learning-os` → Public → Create

### Step 3: Upload All Files
"uploading an existing file" → drag in everything (`.streamlit`, `data`, `pages`, `utils`, `.gitignore`, `app.py`, `README.md`, `requirements.txt`) → Commit changes

### Step 4: Deploy on Streamlit Cloud
**share.streamlit.io** → sign in with GitHub → New app → select your repo → Main file path: `app.py` → Deploy

### Step 5: Bookmark Your Link
You'll get something like `https://your-app.streamlit.app` — save it on phone and computer.

---

## 📱 Daily Use (30 seconds)

1. Open your link
2. "⚡ Log Session" → fill in → Log
3. Check "🔔 Upcoming Reviews" on Command Center
4. Done ✅

---

## 🎬 Using Courses

1. Open "🎬 Courses"
2. **Pick a course**: ZAmerican English / Gateway B1 / Abeer Course
3. **Pick a sub-topic**: e.g. Phonics, Employment, Session 1
4. Mark episodes ✅ as you complete them — progress rolls up automatically

---

## 🧠 How ML Works

- **Sessions 1–19:** Smart rules guide you (Oracle)
- **Session 20+:** Real Logistic Regression (scikit-learn) activates
  - Learns from your Energy + Quality + Complexity + Focus + Pomodoro patterns
  - Predicts next session's ideal difficulty
  - Improves with every session

---

## 🌿 Rest Days
Default: Friday. Change anytime in ⚙️ Settings. Streak never breaks on your rest day.

---

## 📚 Story Generator (Perplexity — free, no API)
1. 📝 Vocabulary → mark words ✅ Ready
2. 📚 Story Generator → select words → copy prompt
3. perplexity.ai → paste → generate
4. Paste story back → Save → auto-added to SRS

---

## 🔍 Why Error Vault Matters
Every learner repeats the same 5-10 mistakes for months. Logging a mistake once here **automatically schedules it into Neural SRS** (+1, +3, +7, +14, +30 days) so you actually fix it — and the Oracle detects patterns like "3 grammar mistakes this week."

---

## 📊 Your Data
Stored in `data/sovereign.db` (SQLite, never uploaded to GitHub thanks to `.gitignore`).
Export anytime: ⚙️ Settings → "Export to Excel"
