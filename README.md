# Tischtennis-Training Web-App

Eine KI-gestützte Web-Anwendung für Tischtennis-Trainer zum Erstellen, Verwalten und Ausführen von strukturierten 60-Minuten-Trainingssessions.

## Features

### 🎯 Session-Generierung
- **Rule-Based Generator**: Automatische Generierung von Trainingssessions basierend auf Schwierigkeit und Fokus-Techniken
- **AI-Powered Generator**: Intelligente Session-Generierung mit Claude, GPT-4 oder Google Gemini
- **Multi-Provider Support**: Unterstützt Anthropic Claude, OpenAI GPT-4, und Google Gemini APIs
- **Graceful Fallback**: Automatischer Fallback zu Rule-Based wenn AI fehlschlägt

### 📋 Session Management
- Erstelle, bearbeite, lösche und teile Trainingssessions
- Vollständige CRUD-Operationen über REST API
- Session-Feedback und Durchführungs-Tracking
- Template-Support für wiederholbare Sessions

### 🔐 Sicherheit
- Supabase Authentication mit JWT
- Verschlüsselte API Key Storage (Fernet Encryption)
- Trainer-Isolation (jeder Trainer sieht nur seine eigenen Sessions)
- Keine unverschlüsselten Secrets in Logs

### 🎨 Benutzeroberfläche
- Dark Mode Design (kein Light Mode)
- Responsive Layout (Mobile + Desktop)
- Alpine.js für interaktive Komponenten
- Keine externen CDNs (alles inline)

### 📊 Trainings-Struktur
Alle Sessions folgen einer 60-Minuten-Struktur:
- **Aufwärmen**: 10 Minuten (Kondition, Ballkontrolle)
- **Technik**: 25 Minuten (Schlagtechniken, Aufschlag)
- **Systemübungen**: 20 Minuten (Spielsituationen, Taktik)
- **Abwärmen**: 5 Minuten (Cool-Down, Dehnung)

## Tech Stack

### Backend
- **Framework**: Flask 3.0 (Python 3.11+)
- **Database**: PostgreSQL via Supabase
- **ORM**: SQLAlchemy 2.0
- **Auth**: Supabase JWT + Custom Decorator
- **AI Integration**: Anthropic SDK, OpenAI SDK, Google Generative AI

### Frontend
- **Template Engine**: Jinja2
- **Interactivity**: Alpine.js 3.0
- **Styling**: Inline CSS (Dark Mode)
- **No Build Step**: Direct HTML/CSS/JS delivery

### Deployment
- Python 3.11+
- PostgreSQL Database
- Supabase Hosting (Free Tier Compatible)
- No Docker required

## Quick Start

### 1. Installation

```bash
# Clone repository
git clone https://github.com/moerijo/Tischtennis-Training.git
cd Tischtennis-Training

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Konfiguration

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your values:
# - SUPABASE_URL, SUPABASE_KEY (create free account at supabase.io)
# - ENCRYPTION_KEY (generate: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
# - AI API Keys (optional, for AI features)
```

### 3. Database Setup

```bash
# Create tables
flask db init

# Verify connection
python -c "from app.db import SupabaseDB; db = SupabaseDB(); print('Connected!' if db.test_connection() else 'Failed')"
```

### 4. Run Development Server

```bash
python app/app.py

# Server starts on http://localhost:5000
```

### 5. First Login

1. Navigate to `http://localhost:5000`
2. Sign up with email/password
3. Confirm email (check inbox)
4. Login and access dashboard

## API Documentation

See [docs/API.md](docs/API.md) for complete REST API reference.

### Key Endpoints

```
POST   /api/sessions/generate         Create Rule-Based session
POST   /api/sessions/generate-ai      Create AI-powered session
GET    /api/sessions                  List all sessions
GET    /api/sessions/:id              Get session details
PUT    /api/sessions/:id              Update session
DELETE /api/sessions/:id              Delete session

GET    /api/trainer/api-keys          List saved API keys
POST   /api/trainer/api-keys          Save new API key
DELETE /api/trainer/api-keys/:provider Delete API key
```

## Configuration

### Environment Variables

Required:
```env
FLASK_ENV=production
FLASK_SECRET_KEY=your-secret-key-here
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
ENCRYPTION_KEY=your-fernet-encryption-key
```

Optional (AI Features):
```env
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
GOOGLE_API_KEY=your-google-key
```

### Global Constraints

- **Session Duration**: Always 60 minutes (immutable)
- **AI Timeout**: 30 seconds maximum per API call
- **Archive Read-Only**: Exercise archive is read-only
- **Dark Mode Only**: No light mode support
- **No CDNs**: All resources are inline/local

## Project Structure

```
Tischtennis-Training/
├── app/
│   ├── __init__.py              # Flask factory
│   ├── app.py                   # Entry point
│   ├── config.py                # Configuration (Dev/Prod/Test)
│   ├── models.py                # SQLAlchemy ORM models
│   ├── auth.py                  # Supabase authentication
│   ├── db.py                    # Database connection
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── main.py              # Main routes (dashboard)
│   │   └── sessions.py          # Session API endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── exercise_loader.py   # Load exercises from archive
│   │   ├── generator_service.py # Rule-based session generation
│   │   ├── api_key_manager.py   # Encrypted API key storage
│   │   └── ai_generator.py      # AI-powered session generation
│   ├── templates/
│   │   ├── base.html
│   │   ├── dashboard.html
│   │   └── components/
│   │       └── ai_modal.html
│   ├── static/
│   │   └── js/
│   │       ├── sessions.js
│   │       └── ai_modal.js
│   └── cli.py                   # Flask CLI commands
├── tests/
│   ├── test_auth.py
│   ├── test_models.py
│   ├── test_db.py
│   ├── test_exercise_loader.py
│   ├── test_generator_service.py
│   ├── test_api_key_manager.py
│   ├── test_ai_generator.py
│   └── test_sessions_api.py
├── data/
│   ├── archive/
│   │   └── index.json           # Exercise archive (30+ exercises)
├── docs/
│   ├── API.md                   # REST API documentation
│   ├── SETUP.md                 # Detailed setup guide
│   ├── USER_GUIDE.md            # Trainer user guide
│   └── superpowers/
│       ├── specs/               # Design specification
│       └── plans/               # Implementation plan
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment template
└── README.md                    # This file
```

## Testing

Run all tests:
```bash
pytest -v
```

Run specific test file:
```bash
pytest tests/test_sessions_api.py -v
```

Coverage:
```bash
pytest --cov=app --cov-report=html
```

**Test Coverage**: 193+ tests across 8 test modules
- Auth (20 tests)
- Models (21 tests)
- Database (19 tests)
- Exercise Loader (23 tests)
- Session Generator (20 tests)
- API Key Manager (26 tests)
- AI Generator (32 tests)
- Sessions API (32 tests)

## Development

### Adding New Exercises

Edit `data/archive/index.json`:
```json
{
  "id": "ex-123",
  "title": "Übungsname",
  "categories": {
    "schwierigkeit": "Anfänger",
    "technik": ["Aufschlag", "Rückhand"]
  },
  "dauer_minuten": 5,
  "quelle": "Trainer Name"
}
```

### Adding New AI Provider

1. Install SDK: `pip install provider-sdk`
2. Implement in `app/services/ai_generator.py`:
   ```python
   def _call_newprovider(self, prompt, api_key):
       # Implementation
   ```
3. Add to `PROVIDERS` dict
4. Update tests

### Database Migrations

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migration
alembic upgrade head
```

## Deployment

### Supabase Setup (Free Tier)

1. Create account at [supabase.io](https://supabase.io)
2. Create new project
3. Get credentials from Project Settings → API
4. Create tables: `flask db init`

### Production Environment

```env
FLASK_ENV=production
FLASK_DEBUG=False
SESSION_COOKIE_SECURE=True
CORS_ORIGINS=https://your-domain.com
```

### Docker (Optional)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "app/app.py"]
```

## Troubleshooting

### "ENCRYPTION_KEY environment variable is required"
Generate and set encryption key:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# Copy output to .env ENCRYPTION_KEY
```

### "Trainer does not exist"
API Key Manager requires trainer to have created at least one session first.

### AI Timeout Issues
Default timeout is 30 seconds. Check API rate limits or network.

### Database Connection Failed
Verify SUPABASE_URL and SUPABASE_KEY are correct.

## Performance

- **Session Generation**: < 1 second (rule-based), < 30 seconds (AI)
- **Database Queries**: Optimized with indexes on trainer_id, session_id, provider
- **Frontend**: No build step, instant page loads
- **Caching**: Exercise loader caches at runtime

## Security Considerations

- ✅ API Keys encrypted with Fernet (AES)
- ✅ JWT authentication on all endpoints
- ✅ Trainer isolation enforced at DB/API level
- ✅ No secrets in logs or error messages
- ✅ CORS configured per environment
- ✅ SQL injection prevention via ORM
- ❌ No rate limiting (add if public)
- ❌ No request logging (add for audit trail)

## Contributing

1. Fork repository
2. Create feature branch: `git checkout -b feature/name`
3. Commit changes: `git commit -m "feat: description"`
4. Push to branch: `git push origin feature/name`
5. Open Pull Request

## License

MIT License - see LICENSE file

## Support

For issues, questions, or feature requests:
- 📧 Email: mkmusic.art@googlemail.com
- 🐛 GitHub Issues: [Project Issues](https://github.com/moerijo/Tischtennis-Training/issues)

## Roadmap

### Phase 4+ (Future)
- [ ] Session Sharing & Collaboration
- [ ] Training History & Analytics
- [ ] Video Integration (Übungs-Videos)
- [ ] Mobile App (Flutter/React Native)
- [ ] Advanced Scheduling
- [ ] Trainer Marketplace

---

**Built with ❤️ for Tischtennis Trainers**

Version: 1.0.0  
Last Updated: 2026-08-05
