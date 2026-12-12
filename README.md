# PrepWise AI — Intelligent Interview Preparation Platform

PrepWise AI is a full-stack Django web application designed to help students and job seekers prepare for technical, HR, and behavioral interviews through structured mock sessions, explainable Natural Language Processing (NLP) evaluation, and data-driven performance analytics.

The entire system runs **100% locally** on SQLite, NLTK, and Scikit-learn without requiring any paid APIs or external LLM keys.

---

## Problem Statement

Students and early-career job seekers frequently prepare by passively reading lists of interview questions without practicing structured written articulation or receiving objective feedback on which core concepts they missed. Conversely, generic automated tools often rely on opaque third-party cloud APIs or provide non-explainable scores.

## Objectives

1. Provide a role-aware mock interview platform supporting Technical, Coding Concepts, HR, Behavioral (STAR), and Mixed interviews.
2. Evaluate user-submitted text answers locally using an explainable NLP and Machine Learning pipeline.
3. Highlight matched concepts, missing concepts, and actionable improvement feedback alongside reference answers.
4. Track longitudinal performance using real database-backed Chart.js visualizations.
5. Recommend revision topics, practice questions, and difficulty progressions based on actual user performance.

---

## Technology Stack

- **Backend:** Python 3, Django 5, Django ORM, Django Authentication
- **Frontend:** HTML5, CSS3, Bootstrap 5, Bootstrap Icons, JavaScript, Chart.js
- **Database:** SQLite (`db.sqlite3`)
- **NLP:** NLTK (tokenization, stop-word removal, Porter stemming), Regular Expressions
- **Machine Learning:** Scikit-learn (`TfidfVectorizer`, `cosine_similarity`)
- **Data Processing:** Pandas, NumPy, JSON, Python `logging`

---

## Key Features

- **User Authentication & Onboarding:** Registration, login, logout, password validation/change, profile management, and role-based onboarding.
- **Structured Question Bank (74 Questions):** Curated across Python, Java, Web Development, Database, Machine Learning, HR, and Behavioral (STAR) categories with Easy, Medium, and Hard difficulty levels.
- **Distraction-Free Mock Interview Workspace:** One question at a time, question navigator, word/character count, draft saving, Previous/Next navigation, and pre-submission Review screen.
- **Explainable Answer Evaluation Engine:** Evaluates answers against expected concepts and reference answers without awarding high scores to repetitive filler text.
- **Personalized Recommendations:** Surfaces weak categories, frequently missed concepts, next difficulty level, and unpracticed target questions.
- **Performance Analytics Dashboard:** Displays total sessions, average score, questions practiced, strongest/weakest categories, and four real Chart.js charts.
- **Filterable Interview History:** Filter past sessions by job role, category, difficulty, and date; view reports or delete sessions safely.

---

## System Architecture

```text
prepwise_ai/
├── manage.py
├── requirements.txt
├── README.md
├── PROJECT_REPORT.md
├── .env.example
├── config/                  # Django project settings, root URLs, WSGI/ASGI
├── accounts/                # Registration, login, onboarding, profile, settings
├── interviews/
│   ├── models.py            # InterviewQuestion, InterviewSession, InterviewAnswer
│   ├── views.py             # Mock workflow, analytics, question bank, history
│   ├── forms.py             # Server-side validation forms
│   ├── management/commands/ # seed_questions management command
│   └── services/
│       ├── text_preprocessor.py      # Cleaning, tokenization, stopwords, stemming
│       ├── keyword_extractor.py      # Reference domain keyword extraction
│       ├── answer_evaluator.py       # Weighted NLP + TF-IDF evaluation engine
│       ├── question_service.py       # Role/category/history-aware question selection
│       ├── recommendation_engine.py  # Data-driven topic & difficulty recommender
│       └── analytics_service.py      # Pandas + ORM Chart.js data aggregation
├── templates/               # 15+ server-rendered Bootstrap 5 templates
└── static/                  # Custom CSS design system & interactive JS
```

---

## Database Design

- **`UserProfile`** (`accounts.models`): `OneToOneField` to `User`, storing `full_name`, `target_role`, `experience_level`, `preferred_category`, `skills`, `preparation_goals`, `daily_question_goal`, and `onboarding_completed`.
- **`InterviewQuestion`** (`interviews.models`): Stores `question_text`, `category`, `job_role`, `difficulty`, `relevant_skills` (JSON), `expected_concepts` (JSON), `reference_answer`, and `explanation`.
- **`InterviewSession`** (`interviews.models`): Tracks `user`, `job_role`, `category`, `difficulty`, `experience_level`, `total_questions`, `overall_score`, `status` (`in_progress` / `completed`), `started_at`, and `completed_at`.
- **`InterviewAnswer`** (`interviews.models`): Links `session` and `question` with `question_order`, `user_answer`, `score`, `similarity_score`, `concept_coverage`, `completeness_score`, `keyword_coverage`, `matched_concepts` (JSON), `missing_concepts` (JSON), `strengths`, and `feedback`.

---

## NLP & Machine Learning Methodology

1. **Text Preprocessing (`text_preprocessor.py`):** Converts text to lowercase, strips unnecessary punctuation via regex, normalizes whitespace, tokenizes with NLTK `word_tokenize` (with regex fallback), removes English stopwords, and applies `PorterStemmer` to match morphological variants (e.g., *inheriting* and *inheritance*).
2. **Keyword Extraction (`keyword_extractor.py`):** Extracts high-signal domain terms from expected concepts and reference answers after stopword filtering.
3. **TF-IDF & Cosine Similarity (`answer_evaluator.py`):** Uses Scikit-learn's `TfidfVectorizer(ngram_range=(1, 2))` and `cosine_similarity` to measure textual alignment between the preprocessed candidate response and reference answer.

### Explainable Answer Scoring Formula (0–100)

$$\text{Score} = 0.40 \times \text{Concept Coverage} + 0.30 \times \text{TF-IDF Similarity} + 0.20 \times \text{Answer Completeness} + 0.10 \times \text{Keyword Coverage}$$

- **Empty or stopword-only answers** receive `0.0`.
- **Filler guard:** Long repetitive responses without matched concepts or meaningful similarity are capped (`<= 30.0`).
- **Automated feedback disclaimer:** TF-IDF cosine similarity measures lexical overlap rather than full semantic reasoning; scores represent practice guidance rather than a formal hiring decision.

---

## Windows Installation & Run Commands

Open PowerShell inside the `prepwise_ai` directory and run:

```powershell
# 1. Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download NLTK datasets (recommended for first setup)
python -c "import nltk; nltk.download('stopwords'); nltk.download('punkt'); nltk.download('punkt_tab')"

# 4. Run database migrations and seed the 74-question bank
python manage.py makemigrations
python manage.py migrate
python manage.py seed_questions

# 5. (Optional) Create an admin superuser
python manage.py createsuperuser

# 6. Run automated tests
python manage.py test

# 7. Start the development server
python manage.py runserver
```

Open your browser at: **http://127.0.0.1:8000/**

---

## Limitations

- Evaluates text answers only (no speech-to-text, audio, or video analysis).
- Classical TF-IDF cosine similarity checks lexical overlap and stemmed concept matches rather than deep contextual paraphrasing or code execution.
- SQLite is configured for single-user or small-team local deployment.

## Future Scope

- Optional local sentence-embedding similarity models (e.g., offline Sentence-Transformers) for richer paraphrase matching.
- Timed coding sandbox execution for programming questions.
- Exportable PDF evaluation reports and PostgreSQL support for multi-user cloud hosting.
