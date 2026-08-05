# Setup Guide

Detailed setup instructions for Tischtennis-Training Web-App development and production.

## Prerequisites

- **Python 3.11+**
- **Git**
- **Supabase Account** (free at [supabase.io](https://supabase.io))
- **AI API Keys** (optional, for AI features):
  - Anthropic Claude API: [https://console.anthropic.com](https://console.anthropic.com)
  - OpenAI GPT-4: [https://platform.openai.com](https://platform.openai.com)
  - Google Gemini: [https://ai.google.dev](https://ai.google.dev)

## Step 1: Clone Repository

```bash
git clone https://github.com/moerijo/Tischtennis-Training.git
cd Tischtennis-Training
```

## Step 2: Create Virtual Environment

### macOS/Linux

```bash
python3 -m venv venv
source venv/bin/activate
```

### Windows (PowerShell)

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

### Windows (Command Prompt)

```cmd
python -m venv venv
venv\Scripts\activate
```

## Step 3: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

Verify installation:
```bash
python -c "import flask, sqlalchemy, anthropic; print('✓ Dependencies OK')"
```

## Step 4: Setup Supabase

### 4.1 Create Supabase Account

1. Go to [supabase.io](https://supabase.io)
2. Sign up with GitHub or email
3. Create new project:
   - Project name: `tischtennis-training`
   - Database password: Generate strong password
   - Region: Select closest to you

### 4.2 Get Credentials

In Project Settings → API:
- Copy **Project URL** → `SUPABASE_URL`
- Copy **anon public** key → `SUPABASE_KEY`
- Copy **Service role secret** → `SUPABASE_SERVICE_ROLE_KEY`

### 4.3 Create Tables

Tables are created automatically:
```bash
flask db init
```

This runs `app/models.py` and creates:
- `users` (from Supabase Auth)
- `sessions`
- `session_phases`
- `session_exercises`
- `trainer_api_keys`
- `shared_sessions`
- `session_feedback`

Verify:
```bash
python -c "from app.db import SupabaseDB; db = SupabaseDB(); print('✓ DB Connected' if db.test_connection() else '✗ Failed')"
```

## Step 5: Configure Environment

### 5.1 Create .env File

```bash
cp .env.example .env
```

### 5.2 Generate Encryption Key

For encrypting stored API keys:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Copy the output.

### 5.3 Edit .env

```env
# Flask Configuration
FLASK_ENV=development
FLASK_DEBUG=True
FLASK_SECRET_KEY=your-random-secret-key-here-min-32-chars

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# Encryption
ENCRYPTION_KEY=your-fernet-key-generated-above

# AI Providers (Optional)
ANTHROPIC_API_KEY=sk-ant-v0-...
OPENAI_API_KEY=sk-...
GOOGLE_API_KEY=...

# Session Configuration
SESSION_TIMEOUT_MINUTES=60
```

### 5.4 Generate Flask Secret Key

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Copy output to `FLASK_SECRET_KEY`.

## Step 6: Run Development Server

```bash
python app/app.py
```

Expected output:
```
 * Running on http://127.0.0.1:5000
 * Debug mode: on
```

## Step 7: Access Application

1. Open browser: `http://localhost:5000`
2. Click **Sign Up**
3. Enter email and password
4. Confirm email (check inbox for confirmation link)
5. Login
6. You're on the Dashboard!

## Step 8: Setup AI (Optional)

To use AI-powered session generation:

### Option A: Claude (Recommended)

1. Create account at [console.anthropic.com](https://console.anthropic.com)
2. Navigate to API Keys
3. Create new API key
4. In app, click "Generate with AI" → Select Claude → Paste API key
5. Click "Save Key"

### Option B: GPT-4

1. Go to [platform.openai.com](https://platform.openai.com)
2. Create API key in Account → API Keys
3. Set usage limits (optional but recommended)
4. In app, select GPT-4 and paste key

### Option C: Google Gemini

1. Visit [ai.google.dev](https://ai.google.dev)
2. Click "Get API Key"
3. Create API key for Python
4. In app, select Gemini and paste key

## Step 9: Run Tests

```bash
# All tests
pytest -v

# Specific test file
pytest tests/test_models.py -v

# With coverage
pytest --cov=app --cov-report=html
```

Expected: 193+ tests passing

## Step 10: Load Sample Data (Optional)

The exercise archive is pre-loaded from `data/archive/index.json` (30+ exercises).

To verify exercises are loaded:

```bash
python -c "
from app.services.exercise_loader import ExerciseLoader
loader = ExerciseLoader()
exercises = loader.load_all()
print(f'✓ Loaded {len(exercises)} exercises')
for ex in exercises[:3]:
    print(f'  - {ex[\"title\"]}')
"
```

## Production Deployment

### Environment Setup

```env
FLASK_ENV=production
FLASK_DEBUG=False
SESSION_COOKIE_SECURE=True
SESSION_COOKIE_HTTPONLY=True
CORS_ORIGINS=https://your-domain.com
```

### Database Backup

Supabase includes automatic daily backups. Enable:
1. Project Settings → Backups
2. Select "Weekly" backup frequency

### SSL Certificate

Use Supabase with HTTPS automatically. If self-hosting:

```bash
# Using Let's Encrypt + Certbot
certbot certonly --standalone -d your-domain.com
```

### Scaling

Supabase Free Tier handles:
- Up to 500MB database
- 2GB bandwidth/month
- Concurrent connections: 100

For larger deployments, upgrade to Pro or use PostgreSQL hosting.

### Monitoring

1. Supabase Dashboard → Database → Monitor
   - Monitor: Queries, connections, errors
2. Logs: Dashboard → Logs → Filter by type
3. Performance: Analyze slow queries

### Recommended Additions

For production, add:

1. **Rate Limiting:**
   ```python
   from flask_limiter import Limiter
   limiter = Limiter(app, key_func=lambda: g.user_id)
   
   @app.route('/api/sessions/generate-ai', methods=['POST'])
   @limiter.limit("10 per minute")
   def generate_ai():
       pass
   ```

2. **Request Logging:**
   ```python
   import logging
   logging.basicConfig(
       filename='app.log',
       level=logging.INFO,
       format='%(asctime)s %(message)s'
   )
   ```

3. **Error Tracking:**
   ```bash
   pip install sentry-sdk
   ```

4. **Database Monitoring:**
   ```bash
   # Supabase includes built-in monitoring
   # Enable alerts in Dashboard → Notifications
   ```

## Troubleshooting

### "ENCRYPTION_KEY environment variable is required"

**Problem:** App won't start without ENCRYPTION_KEY.

**Solution:**
```bash
# Generate key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# Add to .env
ENCRYPTION_KEY=<paste-here>

# Restart app
python app/app.py
```

### "Supabase connection failed"

**Problem:** Cannot connect to database.

**Checklist:**
1. Verify SUPABASE_URL is correct (should start with `https://`)
2. Verify SUPABASE_KEY is the **anon public** key (not service role)
3. Check network connection (can you ping supabase.io?)
4. Try: `python -c "from app.db import SupabaseDB; db = SupabaseDB(); print(db.test_connection())"`

### "Email confirmation not received"

**Problem:** Signup email not in inbox.

**Solution:**
1. Check spam folder
2. In Supabase Dashboard → Authentication → Users:
   - Find user
   - Click "Confirm" button manually

### "AI API key not working"

**Problem:** "Invalid API key" error when generating.

**Solution:**
1. Verify key format:
   - Claude: starts with `sk-ant-`
   - OpenAI: starts with `sk-`
   - Gemini: alphanumeric string
2. Check key is active (not revoked)
3. Verify key has necessary permissions
4. Try re-saving key in app

### "Database tables not created"

**Problem:** `flask db init` fails.

**Solution:**
```bash
# Check connection
python -c "from app.db import SupabaseDB; db = SupabaseDB(); print(db.test_connection())"

# Run migrations manually
python -c "
from app import create_app
from app.db import SupabaseDB
app = create_app()
with app.app_context():
    db = SupabaseDB()
    db.init_db()
    print('✓ Tables created')
"
```

### "Port 5000 already in use"

**Problem:** Another process is using port 5000.

**Solution:**
```bash
# Find process using port 5000
lsof -i :5000  # macOS/Linux
netstat -ano | findstr :5000  # Windows

# Kill process or use different port
python app/app.py --port 5001
```

## Getting Help

1. **Check Logs:**
   ```bash
   tail -f app.log
   ```

2. **Test Components:**
   ```bash
   # Test auth
   pytest tests/test_auth.py -v
   
   # Test database
   pytest tests/test_db.py -v
   
   # Test API
   pytest tests/test_sessions_api.py -v
   ```

3. **Enable Debug Mode:**
   ```python
   # In app/app.py
   app.run(debug=True, host='0.0.0.0')
   ```

4. **GitHub Issues:**
   - [Report bug](https://github.com/moerijo/Tischtennis-Training/issues)

---

**Setup Version:** 1.0.0  
**Last Updated:** 2026-08-05
