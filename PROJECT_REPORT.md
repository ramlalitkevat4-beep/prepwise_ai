# PROJECT REPORT

## 1. Cover Page Information

- **Project Title:** PrepWise AI — Intelligent Interview Preparation & Performance Analysis Platform
- **Submitted By:** [Student Name] ([Roll Number / University ID])
- **Department:** [Department of Computer Science / Information Technology]
- **Institution:** [College / University Name]
- **Guided By:** [Faculty Guide Name, Designation]
- **Academic Year:** [2026–2027]

---

## 2. Abstract

PrepWise AI is a full-stack web application developed using Python, Django, Natural Language Processing (NLTK), Machine Learning (Scikit-learn TF-IDF & Cosine Similarity), and SQLite to assist students and job seekers in preparing for technical, HR, and behavioral interviews. Users can register, configure their target job role and experience level, practice curated mock interviews in a distraction-free workspace, and receive immediate, explainable evaluation reports. Unlike opaque cloud-API wrappers, PrepWise AI computes answer scores transparently using a weighted combination of Concept Coverage (40%), TF-IDF Textual Similarity (30%), Answer Completeness (20%), and Relevant Keyword Coverage (10%), while maintaining full user-isolated session history and Chart.js performance analytics.

---

## 3. Introduction

Technical and HR interviews require not only theoretical knowledge but also clear, structured articulation of core concepts. Many candidates prepare by passively reading question-and-answer blogs, leaving them uncertain about whether their own explanations cover essential ideas. PrepWise AI bridges this gap by simulating realistic mock interviews and analyzing written responses locally using classical NLP and Machine Learning techniques.

---

## 4. Problem Statement

Candidates preparing for campus placements and software engineering interviews face three recurring challenges:
1. Lack of structured, role-specific mock interview workflows.
2. Absence of immediate, concept-level feedback explaining *which* expected terms were covered or omitted.
3. Difficulty tracking improvement across categories and difficulty levels over time.

---

## 5. Existing System

Conventional preparation relies on static PDF sheets, generic quiz apps with multiple-choice questions only, or paid AI services requiring external API keys. Multiple-choice quizzes fail to test open-ended explanation skills, while black-box generative AI tools often return arbitrary scores without clear evaluation criteria and introduce privacy or cost constraints.

---

## 6. Proposed System

PrepWise AI provides a self-contained, zero-API-cost Django platform that:
- Organizes a 74-question bank across Python, Java, Web Development, Database, Machine Learning, HR, and Behavioral (STAR) categories.
- Runs an end-to-end mock interview workflow (Setup → Workspace → Review → Atomic Submission → Report).
- Evaluates written answers locally using NLTK preprocessing and Scikit-learn TF-IDF cosine similarity.
- Computes data-driven recommendations and Chart.js analytics strictly from SQLite records.

---

## 7. Objectives

1. Implement secure user authentication, onboarding, and role-based profile management.
2. Design normalized relational database models for questions, sessions, and evaluated answers.
3. Build a modular NLP preprocessing and keyword extraction pipeline.
4. Implement an explainable weighted scoring formula that penalizes empty or repetitive filler answers.
5. Deliver a clean, responsive SaaS-grade frontend with interactive charts and filtered history.

---

## 8. Scope of the Project

The platform covers account management, onboarding, question browsing, configurable mock interviews (5, 10, or 15 questions across Easy/Medium/Hard), automated text answer evaluation, personalized study recommendations, session history, and longitudinal analytics. It focuses strictly on text-based interview preparation and does not include audio, video, or live code compilation.

---

## 9. Software and Hardware Requirements

### Software Requirements
- **Operating System:** Windows 10 / 11
- **Language:** Python 3.10+ (tested on Python 3.14.2)
- **Web Framework:** Django 5.2
- **Libraries:** NLTK, Scikit-learn, Pandas, NumPy, python-dotenv
- **Frontend:** HTML5, CSS3, Bootstrap 5.3, Bootstrap Icons, Chart.js 4.4
- **Database:** SQLite 3

### Hardware Requirements
- **Processor:** Dual-core CPU or higher
- **RAM:** Minimum 4 GB (8 GB recommended)
- **Storage:** 500 MB free disk space

---

## 10. System Architecture

PrepWise AI follows Django's Model-View-Template (MVT) pattern separated into a clean service layer:
- **Presentation Layer:** Server-rendered Django templates styled with custom CSS tokens (`style.css`, `dashboard.css`), Bootstrap 5, and Chart.js.
- **Application Layer (`accounts` and `interviews`):** Views and server-side forms enforcing authentication, ownership checks, and atomic interview submission.
- **Service Layer (`interviews/services/`):** Isolated modules for text preprocessing, keyword extraction, answer evaluation, question selection, recommendations, and Pandas analytics.
- **Data Layer:** SQLite relational database accessed through Django ORM with indexes and unique constraints.

---

## 11. Module Descriptions

1. **`accounts` Module:** Handles registration, login, POST logout, onboarding configuration, profile editing, daily goals, and password updates.
2. **`question_service.py`:** Selects unique questions prioritized by category, target role, difficulty, weak areas, and unpracticed status.
3. **`text_preprocessor.py`:** Lowercases text, removes punctuation via regular expressions, normalizes whitespace, tokenizes with NLTK `word_tokenize`, removes stopwords, and stems with `PorterStemmer`.
4. **`keyword_extractor.py`:** Extracts ranked content terms from reference answers and expected concepts.
5. **`answer_evaluator.py`:** Computes concept coverage, TF-IDF cosine similarity, completeness, keyword coverage, strengths, and missing-concept feedback.
6. **`recommendation_engine.py`:** Identifies weak categories, frequently missed concepts, next recommended difficulty, and target practice questions from real user history.
7. **`analytics_service.py`:** Aggregates session and answer metrics using Pandas to supply KPI strips and four Chart.js datasets.

---

## 12. Database Design

| Model | Purpose | Key Fields |
|---|---|---|
| `UserProfile` | Candidate preferences | `user` (1:1), `full_name`, `target_role`, `experience_level`, `preferred_category`, `skills`, `preparation_goals`, `daily_question_goal`, `onboarding_completed` |
| `InterviewQuestion` | Structured question bank | `question_text`, `category`, `job_role`, `difficulty`, `relevant_skills` (JSON), `expected_concepts` (JSON), `reference_answer`, `explanation` |
| `InterviewSession` | Mock interview instance | `user` (FK), `job_role`, `category`, `difficulty`, `experience_level`, `total_questions`, `overall_score`, `status`, `started_at`, `completed_at` |
| `InterviewAnswer` | Per-question response & scores | `session` (FK), `question` (FK), `question_order`, `user_answer`, `score`, `similarity_score`, `concept_coverage`, `completeness_score`, `keyword_coverage`, `matched_concepts` (JSON), `missing_concepts` (JSON), `strengths`, `feedback` |

---

## 13. NLP Methodology

Each candidate response and reference answer passes through:
1. **Regex Cleaning:** Lowercasing and removal of non-alphanumeric symbols.
2. **Tokenization:** NLTK `word_tokenize` (with regex fallback).
3. **Stop-word Filtering:** Removal of English stopwords and single-character noise tokens.
4. **Stemming:** `PorterStemmer` normalization so morphological forms (e.g., *inherit*, *inheriting*, *inheritance*) match reliably during concept and keyword evaluation.

---

## 14. Machine Learning Methodology

Textual similarity is computed using Scikit-learn's `TfidfVectorizer(ngram_range=(1, 2), min_df=1)` fitted over the preprocessed reference answer and candidate response, followed by `cosine_similarity` between the two TF-IDF vectors. Using unigrams and bigrams captures both individual domain terms and short technical phrases. Note that TF-IDF cosine similarity measures lexical overlap rather than deep semantic understanding and does not employ deep learning.

---

## 15. Evaluation Algorithm

The answer score is normalized to a `0–100` scale using an explicit weighted linear formula:

```text
Final Score = 0.40 * Concept Coverage
            + 0.30 * TF-IDF Cosine Similarity
            + 0.20 * Answer Completeness
            + 0.10 * Relevant Keyword Coverage
```

Edge-case rules:
- Empty or stopword-only answers immediately receive `0.0`.
- Answer completeness blends unique domain vocabulary breadth, vocabulary diversity (penalizing repetitive words), and concept coverage.
- If zero expected concepts match and TF-IDF similarity is below `20%`, the total score is capped at `30.0` so long off-topic or filler answers cannot game the score.

---

## 16. Implementation Details

- **Question Bank Seeding:** Implemented as an idempotent Django management command (`python manage.py seed_questions`) populating 74 curated questions across 7 categories.
- **Duplicate Submission Guard:** `interview_submit_view` uses `transaction.atomic()` with `select_for_update()` and checks `session.status == "completed"` before evaluating, alongside frontend submit-button locking in `interview.js`.
- **Access Control:** Every session, workspace, review, report, and delete view queries `get_object_or_404(InterviewSession, id=session_id, user=request.user)` to isolate user data strictly.

---

## 17. Testing

Automated tests were implemented across `accounts/tests.py` (4 test cases) and `interviews/tests.py` (8 test cases) and executed via `python manage.py test -v 2`.

| Test Suite | Coverage | Observed Result |
|---|---|---|
| `AuthenticationAndProfileTests` | Registration, onboarding redirect, login/logout, protected dashboard, profile & settings updates | 4/4 Passed |
| `NLPEvaluationEngineTests` | Text preprocessing, keyword extraction, TF-IDF cosine similarity, concept coverage, empty/filler/strong answer handling | 4/4 Passed |
| `InterviewWorkflowAndSecurityTests` | Unique question selection, end-to-end mock workflow, duplicate submission safety, analytics, recommendations, history filters, cross-user access denial (404), rendering of all pages | 4/4 Passed |
| **Total** | **All 12 automated tests** | **12/12 Passed (5.594s)** |

---

## 18. Results and Discussion

`python manage.py check` completed with 0 issues. All 15 application pages rendered HTTP 200 for authorized requests, cross-user session access attempts returned HTTP 404, and the NLP evaluation engine consistently differentiated strong technical answers (>70%) from repetitive filler responses (<=30%) and empty submissions (0%).

---

## 19. Limitations

1. Evaluates written text responses only (no speech recognition or code compiler).
2. Lexical TF-IDF similarity may under-score valid answers phrased with uncommon synonyms not covered by expected concept stems.
3. Designed for local single-node execution with SQLite.

---

## 20. Conclusion

PrepWise AI successfully delivers a practical, locally runnable, full-stack interview preparation platform combining Django web engineering, explainable NLP evaluation, TF-IDF similarity scoring, personalized recommendations, and real-time analytics.

---

## 21. Future Scope

- Integrate offline sentence-transformer embeddings for semantic similarity alongside TF-IDF.
- Add sandboxed coding challenges with unit-test execution.
- Support PDF report exports and PostgreSQL deployment.

---

## 22. References

1. Django Software Foundation, *Django 5.2 Documentation*, https://docs.djangoproject.com/
2. Bird, S., Klein, E., & Loper, E., *Natural Language Processing with Python (NLTK)*, O'Reilly Media.
3. Pedregosa et al., *Scikit-learn: Machine Learning in Python*, Journal of Machine Learning Research.
4. McKinney, W., *Pandas: Data Structures for Statistical Computing in Python*.
5. Chart.js Documentation, https://www.chartjs.org/
