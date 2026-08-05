# Design Document: Tischtennis-Trainingsplan Web-App

**Date:** 2026-08-05  
**Status:** Design Review  
**Author:** Claude Code + User  

---

## 1. Executive Summary

Wir bauen eine **Web-Lösung für Trainer, um 60-Minuten Trainingspläne zu erstellen, bearbeiten, teilen und nachzuverfolgen**. Das System nutzt die bestehenden gescrapten Übungen aus `data/archive/` und kombiniert sie in strukturierte Sessions.

**Key Features:**
- Multi-Trainer System (Authentifizierung via Supabase)
- Automatische Session-Generierung basierend auf Schwierigkeitsstufe
- Manuelle Bearbeitung (Übungen swappen, Zeiten anpassen)
- Feedback & Execution Logs
- Session-Sharing zwischen Trainern
- Moderne, dunkle Web-UI (inspiriert von 21st.dev)

**Tech-Stack:**
- Backend: Flask + Python + Supabase (PostgreSQL + Auth)
- Frontend: HTML + CSS + htmx + Alpine.js (kein Build-System)
- Integration: Bestehender Scraper (Archive mit 30+ Übungen)

---

## 2. Architecture

### 2.1 System-Übersicht

```
┌─────────────────────────────────────────────────────────────┐
│                     Browser (Trainer)                        │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ Frontend (HTML/CSS + htmx + Alpine.js)               │  │
│  │ • Supabase Auth (Login/Register)                      │  │
│  │ • Session Dashboard (List, Filter, Create)            │  │
│  │ • Session Editor (Phasen, Übungen, Zeiten)           │  │
│  │ • Feedback & Logs                                     │  │
│  │ • Sharing Interface                                   │  │
│  └───────────────────────────────────────────────────────┘  │
└──────────────────┬──────────────────────────────────────────┘
                   │ HTTP/REST + JWT (Supabase)
┌──────────────────▼──────────────────────────────────────────┐
│              Backend (Flask + Python)                        │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ API Layer (Flask Blueprints)                          │  │
│  │ • /api/sessions (CRUD, share, duplicate)              │  │
│  │ • /api/exercises (search, filter from archive)        │  │
│  │ • /api/generator (auto-suggest)                       │  │
│  │ • /api/feedback (logs, ratings)                       │  │
│  └───────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ Business Logic (Services)                             │  │
│  │ • SessionGenerator (auto-generate based on level)     │  │
│  │ • ExerciseLoader (from data/archive/)                 │  │
│  │ • SessionService (CRUD operations)                    │  │
│  │ • FeedbackProcessor (validate, store)                 │  │
│  └───────────────────────────────────────────────────────┘  │
└──────────────────┬──────────────────────────────────────────┘
                   │ Supabase SDK (Python)
┌──────────────────▼──────────────────────────────────────────┐
│          Supabase (Cloud)                                    │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ PostgreSQL Database                                   │  │
│  │ • trainers (Profile von auth.users)                   │  │
│  │ • sessions (60-min Pläne)                             │  │
│  │ • session_phases (Warmup, Technique, Systems, Cooldown│  │
│  │ • session_exercises (Übungen in Phasen)              │  │
│  │ • session_feedback (Logs, Ratings, Notes)            │  │
│  │ • shared_sessions (Trainer-to-Trainer Sharing)       │  │
│  └───────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ Authentication (Supabase Auth)                        │  │
│  │ • JWT-basiert                                         │  │
│  │ • Email/Password                                      │  │
│  │ • Built-in Session Management                         │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│     Data Source: Existing Archive (data/archive/)            │
│     • exercises/ (Markdown + YAML Frontmatter)              │
│     • index.json (Searchable Index)                         │
│     Read-only for Web-App                                    │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Komponenten

| Komponente | Verantwortung | Technologie |
|------------|---------------|-------------|
| **Frontend** | UI Rendering, Interaktivität, HTTP Requests | HTML/CSS + htmx + Alpine.js |
| **Session API** | CRUD Sessions, Duplicate, Share | Flask Blueprint |
| **Exercise API** | Search/Filter from Archive | Flask Blueprint + ExerciseLoader |
| **Generator API** | Auto-suggest (non-AI) Sessions | Flask Blueprint + SessionGenerator |
| **AI Generator API** | AI-powered Session Generation | Flask Blueprint + AISessionGenerator |
| **AI Integrations** | Claude, GPT-4, Gemini API clients | anthropic, openai, google.generativeai SDKs |
| **API Key Manager** | Store/Encrypt/Retrieve User API Keys | Supabase Table + Encryption |
| **Feedback API** | Store/Retrieve Logs, Ratings | Flask Blueprint |
| **Supabase Auth** | Trainer Authentication, JWT | Supabase (Managed) |
| **Database** | Persistence Layer | PostgreSQL (Supabase) |
| **Archive** | Übungs-Datenquelle | Markdown + JSON Index |

---

## 3. Data Model

### 3.1 Database Schema (PostgreSQL)

```sql
-- Trainer Profiles (linked to Supabase auth.users)
CREATE TABLE trainer_profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id),
  name TEXT NOT NULL,
  email TEXT NOT NULL,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- AI API Keys (encrypted storage)
CREATE TABLE trainer_api_keys (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  trainer_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  provider TEXT NOT NULL CHECK (provider IN ('claude', 'gpt4', 'gemini')),
  api_key_encrypted TEXT NOT NULL, -- Encrypted via pgcrypto or backend
  is_active BOOLEAN DEFAULT TRUE,
  last_used TIMESTAMP,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW(),
  UNIQUE(trainer_id, provider)
);

-- Sessions (60-Minuten Trainingspläne)
CREATE TABLE sessions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  trainer_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  level TEXT NOT NULL CHECK (level IN ('beginner', 'advanced')),
  title TEXT NOT NULL,
  description TEXT,
  duration_minutes INTEGER DEFAULT 60,
  is_template BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- Session Phases (Aufwärmen, Technik, Systemübungen, Abwärmen)
CREATE TABLE session_phases (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id UUID NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  phase_type TEXT NOT NULL CHECK (phase_type IN ('warmup', 'technique', 'systems', 'cooldown')),
  order_index INTEGER NOT NULL,
  duration_minutes INTEGER NOT NULL,
  notes TEXT
);

-- Session Exercises (konkrete Übungen in einer Phase)
CREATE TABLE session_exercises (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  phase_id UUID NOT NULL REFERENCES session_phases(id) ON DELETE CASCADE,
  exercise_id TEXT NOT NULL, -- Referenz zu data/archive/ (z.B. "tt-trainingde_kondition")
  exercise_title TEXT NOT NULL,
  exercise_source TEXT,
  duration_minutes INTEGER NOT NULL,
  order_index INTEGER NOT NULL,
  custom_notes TEXT
);

-- Session Feedback & Execution Logs
CREATE TABLE session_feedback (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id UUID NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  trainer_id UUID NOT NULL REFERENCES auth.users(id),
  execution_date DATE NOT NULL,
  completed BOOLEAN DEFAULT FALSE,
  overall_rating INTEGER CHECK (overall_rating >= 1 AND overall_rating <= 5),
  notes TEXT,
  exercises_completed TEXT[],
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- Shared Sessions (Trainer-to-Trainer Sharing)
CREATE TABLE shared_sessions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id UUID NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  owner_id UUID NOT NULL REFERENCES auth.users(id),
  shared_with_id UUID NOT NULL REFERENCES auth.users(id),
  created_at TIMESTAMP DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_sessions_trainer ON sessions(trainer_id);
CREATE INDEX idx_phases_session ON session_phases(session_id);
CREATE INDEX idx_exercises_phase ON session_exercises(phase_id);
CREATE INDEX idx_feedback_session ON session_feedback(session_id);
CREATE INDEX idx_shared_sessions_shared_with ON shared_sessions(shared_with_id);
```

### 3.2 Archive Integration

Übungen werden aus `data/archive/exercises/` geladen:
- Jede .md Datei = 1 Übung mit YAML Frontmatter
- `index.json` = Searchable Index
- Backend lädt via `ExerciseLoader` bei Session-Generator
- Keine DB-Persistierung von Archive-Daten (nur Referenzen via exercise_id)

---

## 4. API Specification

### 4.1 Sessions Endpoints

```
POST /api/sessions
  • Create new session (auto-generate or manual)
  • Body: { level, title, auto_generate, focus_techniques }
  • Returns: Session with Phases & Exercises

GET /api/sessions
  • Get all sessions for current trainer
  • Query: level, is_template
  • Returns: Array of Sessions

GET /api/sessions/:id
  • Get single session with all phases/exercises
  • Returns: Full Session object

PUT /api/sessions/:id
  • Update session (title, phases, exercises, durations)
  • Body: { title, phases[] }
  • Returns: Updated Session

DELETE /api/sessions/:id
  • Delete session
  • Returns: { success: true }

POST /api/sessions/:id/duplicate
  • Duplicate session (for reuse)
  • Body: { new_title }
  • Returns: New Session object

POST /api/sessions/:id/share
  • Share session with another trainer
  • Body: { share_with_email }
  • Returns: { success: true }
```

### 4.2 Exercises Endpoints

```
GET /api/exercises/search
  • Search exercises from archive
  • Query: q, technik, level, limit
  • Returns: Array of Exercise summaries

GET /api/exercises/suggest-for-phase
  • System suggests exercises for a phase
  • Query: level, phase_type, duration_minutes
  • Returns: Array of suggested exercises with reasons
```

### 4.3 Generator Endpoints

```
POST /api/generator/suggest
  • Auto-generate complete 60-min session (non-AI, from archive)
  • Body: { level, focus_techniques[] }
  • Returns: Suggested session structure

POST /api/generator/ai-suggest
  • AI-powered session generation
  • Body: { 
      level, 
      prompt: "User's natural language request",
      provider: "claude" | "gpt4" | "gemini",
      api_key: "user's API key (or use stored)"
    }
  • Returns: Suggested session structure (AI-generated)

POST /api/ai/keys
  • Store/update AI API key for trainer
  • Body: { provider, api_key, save_for_future: bool }
  • Returns: { success: true }

GET /api/ai/keys
  • List stored API keys (masked) for trainer
  • Returns: Array of { provider, last_used, is_active }

DELETE /api/ai/keys/:provider
  • Delete stored API key
  • Returns: { success: true }
```

### 4.4 Feedback Endpoints

```
POST /api/sessions/:id/feedback
  • Submit feedback after session
  • Body: { execution_date, completed, overall_rating, notes, exercises_completed[] }
  • Returns: Feedback record

GET /api/sessions/:id/feedback
  • Get all feedback for session
  • Returns: Array of Feedback records
```

---

## 5. Frontend Architecture

### 5.1 Design System (Dark Mode)

```
Colors:
  • Primary BG: #0F172A (Very Dark Blue)
  • Secondary BG: #1E293B (Slightly Lighter)
  • Card BG: #1F2937 (Dark Gray)
  • Text Primary: #F1F5F9 (Almost White)
  • Text Secondary: #94A3B8 (Medium Gray)
  • Accent: #3B82F6 (Bright Blue)
  • Success: #10B981 (Green)
  • Warning: #F59E0B (Amber)
  • Danger: #EF4444 (Red)

Phase Colors:
  • Warmup: #06B6D4 (Cyan)
  • Technique: #3B82F6 (Blue)
  • Systems: #8B5CF6 (Purple)
  • Cooldown: #EC4899 (Pink)

Typography:
  • Font: System Sans (no external fonts)
  • H1: 48px Bold
  • H2: 36px Bold
  • H3: 28px Bold
  • Body: 16px Regular
  • Small: 14px Regular

Spacing: 4px Grid (4, 8, 12, 16, 24, 32, 48, 64px)
Border Radius: 8px (cards), 12px (buttons), 4px (inputs)
Transitions: 200ms
```

### 5.2 Pages & Routes

```
/                      → Redirect to /dashboard
/dashboard             → Session List, Create, Filter
/sessions/new          → New Session Editor
/sessions/:id          → Session Viewer (read/edit toggle)
/sessions/:id/feedback → Feedback Form
/shared                → Shared Sessions Dashboard
/login                 → Supabase Auth (Login)
/signup                → Supabase Auth (Register)
```

### 5.3 Key Components

```
SessionCard
  • Title, Level Badge, Duration
  • Phase Summary (counts)
  • Action Buttons (Open, Share, Delete)

PhaseBlock
  • Phase Header (title, type, duration)
  • Exercise List
  • Add Exercise Button

ExerciseCard
  • Title, Source, Duration
  • Trainer Notes (editable)
  • Remove Button

RatingStars
  • 1-5 Stars (clickable)
  • Alpine.js for interactivity

SearchModal
  • Exercise Search with htmx
  • Live results from API
  • Click to select

DurationSlider
  • Input number or slider
  • Alpine.js updates total time
```

---

## 6. Key Workflows

### 6.1 Create Session (AI-Powered)

```
1. Trainer öffnet Dashboard
2. Klickt "New Session"
3. Wählt Level (Beginner/Advanced)
4. DIALOG: AI Model Selection
   - Wählt Modell: Claude / GPT-4 / Gemini
   - Gibt API-Key ein (oder lädt gespeicherten Key)
   - Optional: API-Key speichern für zukünftig
5. Gibt natürlichsprachliche Anforderung ein
   (z.B. "Fokus auf Aufschlag und Beinarbeit, mit viel Balleimertraining")
6. Klickt "Generate with AI"
7. Frontend: POST /api/generator/ai-suggest
8. Backend: Sends Prompt zu gewähltem AI-Model
   - Prompt enthält: Level, Archiv-Übungen, 60-min Struktur
   - Modell generiert Session-Vorschlag
9. Backend: Parst AI-Response, mapped zu Exercise-IDs
10. Frontend: Zeigt Session mit Phasen + Übungen
11. Trainer kann noch editieren (Übungen swappen, Zeiten anpassen)
12. Klickt "Save"
13. Frontend: POST /api/sessions/
14. Supabase speichert in DB
```

**Alternative:** Trainer kann auch klassische "Auto-Generate" (non-AI) verwenden, wenn kein API-Key vorhanden

### 6.2 Execute & Feedback

```
1. Trainer öffnet Session
2. Führt Training aus (im Browser oder als Referenz)
3. Nach Session: Klickt "Add Feedback"
4. Füllt aus:
   - Execution Date
   - Completed? (Ja/Nein)
   - Rating (1-5 Stars)
   - Exercises completed (Checkboxes)
   - Notes
5. Klickt "Save Feedback"
6. Frontend: POST /api/sessions/:id/feedback
7. Supabase speichert FeedbackRecord
8. Trainer sieht Feedback-History auf Session
```

### 6.3 Share Session

```
1. Trainer öffnet Session
2. Klickt "Share" Button
3. Modal: Gibt Email von anderem Trainer ein
4. Klickt "Share"
5. Frontend: POST /api/sessions/:id/share
6. Backend: Sucht Trainer by Email
7. Backend: Erstellt shared_sessions Record
8. Trainer sieht Session in seinem "Shared with me" Dashboard
```

---

## 7. Session Generator Logic

### 7.1 Algorithm

```python
generate_session(level='beginner', focus_techniques=None):
  1. Lade alle Übungen aus Archive (ExerciseLoader)
  2. Filtere nach level (Beginner/Advanced)
  3. Für jede Phase (Warmup, Technique, Systems, Cooldown):
     a. Filtere Übungen nach Phase-Keywords
     b. Zusätzlich: Falls focus_techniques, filtere weiter
     c. Wähle zufällig 1-3 Übungen
     d. Verteile verfügbare Zeit gleichmäßig
     e. Erstelle PhaseBlock mit Übungen
  4. Kombiniere alle Phasen zu Session
  5. Validiere: Gesamtzeit = 60 min
  6. Return Session Object
```

### 7.2 Phase Structure (60 min total)

```
Warmup        10 min  (Conditioning, Movement Prep)
Technique     25 min  (Specific Strokes: Serve, Backhand, etc.)
Systems       20 min  (Drills, Game Situations, Tactics)
Cooldown       5 min  (Stretching, Recovery)
─────────────────────
Total         60 min
```

---

## 8. AI Integration

### 8.1 Supported Models

```
Claude (Anthropic):
  • Provider: claude
  • Model: claude-3-5-sonnet (or user-specified)
  • API SDK: anthropic

GPT-4 (OpenAI):
  • Provider: gpt4
  • Model: gpt-4 (or gpt-4-turbo)
  • API SDK: openai

Gemini (Google):
  • Provider: gemini
  • Model: gemini-2.0-flash (or gemini-pro)
  • API SDK: google.generativeai
```

### 8.2 Session Generation Prompt

```
You are a professional table tennis coach. 
Generate a {level} training session (60 minutes) based on:

Training Level: {level}
User Request: {user_prompt}

Available Exercises from Archive:
{exercise_list_with_ids}

Generate a JSON response with this structure:
{
  "phases": [
    {
      "phase_type": "warmup|technique|systems|cooldown",
      "duration_minutes": number,
      "exercises": [
        {
          "exercise_id": "from archive",
          "exercise_title": "title",
          "duration_minutes": number,
          "reasoning": "why this exercise"
        }
      ]
    }
  ],
  "overall_reasoning": "explanation of session design"
}

Constraints:
- Total duration must be exactly 60 minutes
- Warmup: 10 min, Technique: 25 min, Systems: 20 min, Cooldown: 5 min
- Only use exercise_ids from the provided archive
- Include diverse exercises
```

### 8.3 API Key Storage

- Keys stored encrypted in PostgreSQL (trainer_api_keys table)
- Encryption via Python cryptography library on backend
- Keys never exposed in API responses (only marked as active/inactive)
- Each trainer can store one key per provider
- Keys marked with last_used timestamp for audit

### 8.4 Error Handling

- If AI API fails: fallback to non-AI generator automatically
- If API key invalid: show error to user, allow re-entry
- If user cancels AI generation: session not saved
- Timeout: 30 seconds max for AI response

---

## 9. Authentication & Authorization

### 9.1 Supabase Auth

- **Sign Up**: Email + Password via Supabase
- **Sign In**: Email + Password → JWT Token
- **Token Storage**: Browser Session/Local Storage
- **API Auth**: All requests include `Authorization: Bearer <JWT>`

### 9.2 Authorization Rules

- User kann nur eigene Sessions CRUD-en
- User kann Sessions mit ihm teilen
- User kann andere Sessions als read-only sehen (falls geteilt)
- Feedback kann nur vom Session-Trainer oder Sharer eingegeben werden

---

## 10. Deployment

### 10.1 Development Environment

```bash
# Setup
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Create .env
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_KEY=your_anon_key
FLASK_SECRET_KEY=dev_key

# Run
python app/app.py
# Visit: http://localhost:5000
```

### 10.2 Project Structure

```
Tischtennis-Training/
├── app/                    (Web-App - NEU)
│   ├── __init__.py
│   ├── app.py              (Flask Factory)
│   ├── config.py
│   ├── auth.py             (Supabase Integration)
│   ├── routes/
│   │   ├── sessions.py
│   │   ├── exercises.py
│   │   ├── generator.py
│   │   └── feedback.py
│   ├── services/
│   │   ├── session_service.py
│   │   ├── generator_service.py
│   │   └── exercise_loader.py
│   ├── templates/          (HTML)
│   └── static/             (CSS, JS)
├── scraper/                (Bestehend)
├── data/archive/           (Bestehend)
├── requirements.txt        (NEU)
└── .env.example            (NEU)
```

### 10.3 Dependencies (Updated with AI SDKs)

```
Flask 3.0.0
Supabase==2.0.0
SQLAlchemy 2.0.0
python-dotenv 1.0.0
PyJWT 2.8.0
requests 2.31.0

# AI Integrations (NEW)
anthropic>=0.18.0          # Claude API
openai>=1.3.0              # GPT-4 API
google-generativeai>=0.3.0 # Gemini API

# Encryption (for API key storage)
cryptography>=41.0.0
```

```
Flask 3.0.0
Supabase Python SDK 2.0.0
SQLAlchemy 2.0.0
python-dotenv 1.0.0
PyJWT 2.8.0
requests 2.31.0
```

---

## 11. Error Handling & Resilience

### 11.1 API Errors

```
400 Bad Request     - Invalid input
401 Unauthorized    - Missing/Invalid JWT
403 Forbidden       - No permission
404 Not Found       - Session/Exercise not found
500 Server Error    - Backend error (log & return generic message)
```

### 11.2 Frontend Error Handling

- Network errors: Retry button
- Validation errors: Show inline
- Auth errors: Redirect to login
- Archive not found: Graceful fallback

---

## 12. Future Enhancements (Out of Scope)

- Mobile app (currently web-only)
- Video playback in sessions
- Advanced analytics/reporting
- Athlete-facing app (currently trainer-only)
- Integration with wearables (HR monitors)
- Multi-language support

---

## 12. Testing Strategy

### 12.1 Unit Tests
- SessionGenerator logic
- ExerciseLoader
- Database models

### 12.2 Integration Tests
- API endpoints (with test DB)
- Supabase Auth flows
- Archive loading

### 12.3 Manual Testing
- Frontend workflows (CRUD, Share, Feedback)
- Cross-browser compatibility
- Dark mode rendering

---

## Appendix: Design Decisions

### Why Supabase?
- Built-in Auth (no custom implementation)
- PostgreSQL (robust, scalable)
- Real-time subscriptions (future feature)
- Generous free tier

### Why htmx + Alpine.js?
- No build step (deploy as-is)
- Lightweight (htmx: 14kb, Alpine: 15kb)
- Works with existing HTML/CSS
- Sufficient for this use case (not a SPA)

### Why dark mode?
- Inspired by 21st.dev
- Modern, professional appearance
- Better for evening training sessions

### Why 60 minutes?
- User requirement
- Standard for training sessions
- Divisible into 4 phases
