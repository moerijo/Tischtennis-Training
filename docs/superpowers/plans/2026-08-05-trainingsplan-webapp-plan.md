# Tischtennis-Trainingsplan Web-App Implementation Plan (Updated with AI Integration)

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a multi-trainer web app to create (AI-powered or rule-based), edit, share, and log 60-minute training sessions using existing exercise archive.

**Architecture:** Flask backend with Supabase (PostgreSQL + Auth) handles data persistence and API. Frontend uses server-rendered HTML with htmx (dynamic updates) and Alpine.js (client interactivity). **Session generation now AI-powered** (Claude, GPT-4, or Gemini) with fallback to rule-based generator. User API keys stored encrypted in database.

**Tech Stack:** Flask 3.0, Supabase SDK 2.0, SQLAlchemy 2.0, htmx 1.9, Alpine.js 3, PostgreSQL (Supabase), Python 3.11+, anthropic SDK, openai SDK, google-generativeai SDK

## Global Constraints

- Python 3.11+
- No frontend build step (plain HTML/CSS/JS)
- Dark mode only (Tailwind-inspired custom CSS)
- Supabase free tier compatible
- Sessions always 60 minutes
- Archive is read-only (only Exercise references stored in DB)
- No external CDNs (inline all CSS/JS)
- API keys stored encrypted (users choose to save or use per-session)
- AI generation timeout: 30 seconds max

---

## Key Changes from Original Plan

1. **Task 7 (Session Generator)** - Now includes both AI and rule-based generation
2. **New Task 7a** - API Key Manager Service
3. **New Task 7b** - AI Session Generator Service (integrations)
4. **New Task 8a** - API Key Storage & Routes
5. **Task 8-9 renumbered** accordingly

---

## Phase 1: Backend Foundation (4 Tasks) - UNCHANGED

[Same as previous plan - Flask Setup, Supabase Auth, Models, Database]

---

## Phase 2: Exercise System (3 Tasks) - UNCHANGED

[Same as previous plan - Exercise Loader, Search API]

---

## Phase 3: Session Management (4 Tasks) - PARTIALLY CHANGED

### Task 9: Session Generator Service (Rule-Based)

[Same as before - for fallback when no AI available]

---

### Task 10: API Key Manager Service (NEW)

**Files:**
- Create: `app/services/key_manager.py`

**Interfaces:**
- Produces:
  - `APIKeyManager` class with methods: `encrypt_key(key)`, `decrypt_key(encrypted_key)`, `validate_key(provider, key)`

- [ ] **Step 1: Create app/services/key_manager.py**

```python
from cryptography.fernet import Fernet
from functools import lru_cache
import os

class APIKeyManager:
    """Manages encryption/decryption of API keys"""
    
    def __init__(self):
        # Get encryption key from env (in production: from Supabase vault)
        cipher_key = os.getenv('CIPHER_KEY', Fernet.generate_key())
        self.cipher = Fernet(cipher_key)
    
    def encrypt_key(self, raw_key: str) -> str:
        """Encrypt API key"""
        encrypted = self.cipher.encrypt(raw_key.encode())
        return encrypted.decode()
    
    def decrypt_key(self, encrypted_key: str) -> str:
        """Decrypt API key"""
        decrypted = self.cipher.decrypt(encrypted_key.encode())
        return decrypted.decode()
    
    def validate_key(self, provider: str, key: str) -> bool:
        """Validate API key format (basic check)"""
        if provider == 'claude':
            return key.startswith('sk-ant-')
        elif provider == 'gpt4':
            return key.startswith('sk-')
        elif provider == 'gemini':
            return len(key) > 20  # Basic check
        return False
```

- [ ] **Step 2: Write tests**

```python
# tests/test_key_manager.py
from app.services.key_manager import APIKeyManager

def test_encrypt_decrypt():
    manager = APIKeyManager()
    original = "sk-test-key-12345"
    
    encrypted = manager.encrypt_key(original)
    decrypted = manager.decrypt_key(encrypted)
    
    assert encrypted != original
    assert decrypted == original

def test_validate_claude_key():
    manager = APIKeyManager()
    assert manager.validate_key('claude', 'sk-ant-test-key') == True
    assert manager.validate_key('claude', 'invalid') == False
```

- [ ] **Step 3: Commit**

```bash
git add app/services/key_manager.py tests/test_key_manager.py
git commit -m "feat: add API key encryption/decryption service"
```

---

### Task 11: AI Session Generator Service (NEW)

**Files:**
- Create: `app/services/ai_generator_service.py`

**Interfaces:**
- Consumes: `ExerciseLoader`, `APIKeyManager`
- Produces: `AISessionGenerator` class with method `generate_session_with_ai(level, prompt, provider, api_key) -> dict`

- [ ] **Step 1: Create app/services/ai_generator_service.py**

```python
from anthropic import Anthropic
from openai import OpenAI
import google.generativeai as genai
import json
import re
from app.services.exercise_loader import ExerciseLoader
from app.services.key_manager import APIKeyManager

class AISessionGenerator:
    """Generates training sessions using AI models"""
    
    def __init__(self, exercise_loader: ExerciseLoader = None):
        self.loader = exercise_loader or ExerciseLoader()
        self.key_manager = APIKeyManager()
    
    def generate_session_with_ai(self, level: str, prompt: str, provider: str, api_key: str) -> dict:
        """Generate session using AI
        
        Args:
            level: 'beginner' or 'advanced'
            prompt: User's natural language request
            provider: 'claude', 'gpt4', or 'gemini'
            api_key: User's API key
        
        Returns:
            dict with phases and exercises (same format as rule-based generator)
        """
        
        # Build exercise context
        exercises = self.loader.filter_by_level(level)
        if not exercises:
            exercises = self.loader.load_all()
        
        exercise_context = self._build_exercise_context(exercises)
        
        # Call appropriate AI provider
        if provider == 'claude':
            response = self._call_claude(level, prompt, exercise_context, api_key)
        elif provider == 'gpt4':
            response = self._call_gpt4(level, prompt, exercise_context, api_key)
        elif provider == 'gemini':
            response = self._call_gemini(level, prompt, exercise_context, api_key)
        else:
            raise ValueError(f"Unknown provider: {provider}")
        
        # Parse and validate response
        session = self._parse_ai_response(response)
        
        return session
    
    def _build_exercise_context(self, exercises: list) -> str:
        """Build exercise list for AI prompt"""
        lines = ["Available Exercises:\n"]
        for ex in exercises[:20]:  # Limit to 20 to avoid token overflow
            lines.append(f"- ID: {ex.get('id')}, Title: {ex.get('title')}, Source: {ex.get('source')}")
        return "\n".join(lines)
    
    def _call_claude(self, level: str, prompt: str, exercise_context: str, api_key: str) -> str:
        """Call Claude API"""
        client = Anthropic(api_key=api_key)
        
        system_prompt = f"""You are a professional table tennis coach specializing in training program design.
Generate a {level} training session (60 minutes) based on the user's request.

{exercise_context}

Return ONLY a valid JSON response with this exact structure:
{{
  "phases": [
    {{
      "phase_type": "warmup|technique|systems|cooldown",
      "duration_minutes": number,
      "exercises": [
        {{
          "exercise_id": "from provided list",
          "exercise_title": "title",
          "duration_minutes": number
        }}
      ]
    }}
  ]
}}

Constraints:
- Total duration exactly 60 minutes (warmup: 10, technique: 25, systems: 20, cooldown: 5)
- Only use exercise_ids from the provided list
- Return ONLY JSON, no other text"""
        
        message = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            system=system_prompt,
            messages=[
                {"role": "user", "content": f"Create a training session for my request: {prompt}"}
            ]
        )
        
        return message.content[0].text
    
    def _call_gpt4(self, level: str, prompt: str, exercise_context: str, api_key: str) -> str:
        """Call GPT-4 API"""
        client = OpenAI(api_key=api_key)
        
        system_prompt = f"""You are a professional table tennis coach.
Generate a {level} training session (60 minutes).

{exercise_context}

Return ONLY valid JSON with this structure:
{{
  "phases": [
    {{
      "phase_type": "warmup|technique|systems|cooldown",
      "duration_minutes": number,
      "exercises": [
        {{
          "exercise_id": "from list",
          "exercise_title": "title",
          "duration_minutes": number
        }}
      ]
    }}
  ]
}}

Constraints: 60 min total, only use provided exercise_ids"""
        
        response = client.chat.completions.create(
            model="gpt-4",
            max_tokens=1024,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"User request: {prompt}"}
            ]
        )
        
        return response.choices[0].message.content
    
    def _call_gemini(self, level: str, prompt: str, exercise_context: str, api_key: str) -> str:
        """Call Gemini API"""
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.0-flash")
        
        full_prompt = f"""You are a professional table tennis coach.
Generate a {level} training session (60 minutes).

{exercise_context}

User request: {prompt}

Return ONLY valid JSON:
{{
  "phases": [
    {{
      "phase_type": "warmup|technique|systems|cooldown",
      "duration_minutes": number,
      "exercises": [
        {{
          "exercise_id": "from list",
          "exercise_title": "title",
          "duration_minutes": number
        }}
      ]
    }}
  ]
}}

Constraints: 60 min total, only use provided exercise_ids, return ONLY JSON"""
        
        response = model.generate_content(full_prompt)
        return response.text
    
    def _parse_ai_response(self, response: str) -> dict:
        """Parse and validate AI response"""
        try:
            # Extract JSON from response (in case AI adds extra text)
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if not json_match:
                raise ValueError("No JSON found in response")
            
            json_str = json_match.group(0)
            session = json.loads(json_str)
            
            # Validate structure
            if 'phases' not in session:
                raise ValueError("Missing phases in response")
            
            # Calculate total duration
            total = sum(p.get('duration_minutes', 0) for p in session['phases'])
            if total != 60:
                raise ValueError(f"Total duration is {total}, expected 60")
            
            return session
        
        except (json.JSONDecodeError, ValueError) as e:
            raise ValueError(f"Failed to parse AI response: {str(e)}")
```

- [ ] **Step 2: Write tests**

```python
# tests/test_ai_generator_service.py
import json
from unittest.mock import Mock, patch
from app.services.ai_generator_service import AISessionGenerator

def test_ai_generator_parses_claude_response():
    generator = AISessionGenerator()
    
    response = '''{
      "phases": [
        {"phase_type": "warmup", "duration_minutes": 10, "exercises": []},
        {"phase_type": "technique", "duration_minutes": 25, "exercises": []},
        {"phase_type": "systems", "duration_minutes": 20, "exercises": []},
        {"phase_type": "cooldown", "duration_minutes": 5, "exercises": []}
      ]
    }'''
    
    session = generator._parse_ai_response(response)
    assert session['phases'][0]['phase_type'] == 'warmup'
    assert sum(p['duration_minutes'] for p in session['phases']) == 60

def test_ai_generator_rejects_invalid_duration():
    generator = AISessionGenerator()
    
    response = '''{
      "phases": [
        {"phase_type": "warmup", "duration_minutes": 15, "exercises": []},
        {"phase_type": "technique", "duration_minutes": 25, "exercises": []}
      ]
    }'''
    
    try:
        generator._parse_ai_response(response)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "Total duration" in str(e)
```

- [ ] **Step 3: Update requirements.txt**

```text
anthropic>=0.18.0
openai>=1.3.0
google-generativeai>=0.3.0
```

- [ ] **Step 4: Commit**

```bash
git add app/services/ai_generator_service.py tests/test_ai_generator_service.py requirements.txt
git commit -m "feat: add AI-powered session generation (Claude, GPT-4, Gemini)"
```

---

### Task 12: Session Models Update (API Keys Table)

**Files:**
- Modify: `app/models.py` (add TrainerAPIKey model)

- [ ] **Step 1: Add to app/models.py**

```python
class TrainerAPIKey(Base):
    __tablename__ = 'trainer_api_keys'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    trainer_id = Column(String(36), nullable=False)
    provider = Column(String(20), nullable=False)  # 'claude', 'gpt4', 'gemini'
    api_key_encrypted = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    last_used = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self, include_key=False):
        return {
            'id': self.id,
            'provider': self.provider,
            'is_active': self.is_active,
            'last_used': self.last_used.isoformat() if self.last_used else None,
            'api_key': self.api_key_encrypted if include_key else '***MASKED***'
        }
```

- [ ] **Step 2: Commit**

```bash
git add app/models.py
git commit -m "feat: add TrainerAPIKey model for storing encrypted API keys"
```

---

### Task 13: AI Generator API Endpoints (NEW)

**Files:**
- Modify: `app/routes/generator.py` (add AI endpoint)
- Create: `app/routes/api_keys.py` (key management)

- [ ] **Step 1: Add to app/routes/generator.py**

```python
@generator_bp.route('/ai-suggest', methods=['POST'])
@login_required
def suggest_session_with_ai():
    """AI-powered session generation
    
    Body:
    {
        "level": "beginner" or "advanced",
        "prompt": "User's natural language request",
        "provider": "claude", "gpt4", or "gemini",
        "api_key": "user's API key (optional if stored)",
        "save_key": true/false
    }
    """
    
    data = request.get_json() or {}
    level = data.get('level', '').strip()
    prompt = data.get('prompt', '').strip()
    provider = data.get('provider', '').strip()
    api_key = data.get('api_key', '').strip()
    save_key = data.get('save_key', False)
    
    if not all([level, prompt, provider]):
        return jsonify({'error': 'level, prompt, and provider required'}), 400
    
    if level not in ['beginner', 'advanced']:
        return jsonify({'error': 'Invalid level'}), 400
    
    if provider not in ['claude', 'gpt4', 'gemini']:
        return jsonify({'error': 'Invalid provider'}), 400
    
    # Check if user stored a key
    if not api_key:
        stored_key = get_user_api_key(g.user_id, provider)
        if not stored_key:
            return jsonify({'error': 'API key required. Provide api_key or save one first.'}), 400
        api_key = stored_key
    
    try:
        loader = ExerciseLoader()
        generator = AISessionGenerator(loader)
        suggested = generator.generate_session_with_ai(level, prompt, provider, api_key)
        
        # Save key if requested
        if save_key and api_key:
            save_user_api_key(g.user_id, provider, api_key)
        
        # Track last_used
        update_api_key_last_used(g.user_id, provider)
        
        return jsonify({
            'suggested_session': suggested,
            'provider': provider,
            'message': f'Generated {level} session using {provider}'
        }), 200
    
    except ValueError as e:
        return jsonify({'error': f'AI generation failed: {str(e)}'}), 400
    except Exception as e:
        return jsonify({'error': 'Internal error during AI generation'}), 500

def get_user_api_key(trainer_id: str, provider: str) -> str:
    """Retrieve and decrypt user's stored API key"""
    key_record = db.session.query(TrainerAPIKey).filter_by(
        trainer_id=trainer_id,
        provider=provider,
        is_active=True
    ).first()
    
    if not key_record:
        return None
    
    from app.services.key_manager import APIKeyManager
    manager = APIKeyManager()
    return manager.decrypt_key(key_record.api_key_encrypted)

def save_user_api_key(trainer_id: str, provider: str, api_key: str):
    """Encrypt and save user's API key"""
    from app.services.key_manager import APIKeyManager
    manager = APIKeyManager()
    
    # Check if key already exists
    existing = db.session.query(TrainerAPIKey).filter_by(
        trainer_id=trainer_id,
        provider=provider
    ).first()
    
    encrypted = manager.encrypt_key(api_key)
    
    if existing:
        existing.api_key_encrypted = encrypted
        existing.is_active = True
    else:
        new_key = TrainerAPIKey(
            trainer_id=trainer_id,
            provider=provider,
            api_key_encrypted=encrypted
        )
        db.session.add(new_key)
    
    db.session.commit()

def update_api_key_last_used(trainer_id: str, provider: str):
    """Update last_used timestamp"""
    key_record = db.session.query(TrainerAPIKey).filter_by(
        trainer_id=trainer_id,
        provider=provider
    ).first()
    
    if key_record:
        key_record.last_used = datetime.utcnow()
        db.session.commit()
```

- [ ] **Step 2: Create app/routes/api_keys.py**

```python
from flask import request, jsonify, g
from flask import Blueprint
from app.auth import login_required
from app.db import db
from app.models import TrainerAPIKey
from app.services.key_manager import APIKeyManager
from datetime import datetime

api_keys_bp = Blueprint('api_keys', __name__, url_prefix='/api/ai/keys')

@api_keys_bp.route('', methods=['POST'])
@login_required
def save_api_key():
    """Save/update API key for trainer"""
    
    data = request.get_json() or {}
    provider = data.get('provider', '').strip()
    api_key = data.get('api_key', '').strip()
    
    if not provider or not api_key:
        return jsonify({'error': 'provider and api_key required'}), 400
    
    if provider not in ['claude', 'gpt4', 'gemini']:
        return jsonify({'error': 'Invalid provider'}), 400
    
    # Validate key format
    manager = APIKeyManager()
    if not manager.validate_key(provider, api_key):
        return jsonify({'error': f'Invalid {provider} API key format'}), 400
    
    # Encrypt and save
    encrypted = manager.encrypt_key(api_key)
    
    existing = db.session.query(TrainerAPIKey).filter_by(
        trainer_id=g.user_id,
        provider=provider
    ).first()
    
    if existing:
        existing.api_key_encrypted = encrypted
        existing.is_active = True
    else:
        new_key = TrainerAPIKey(
            trainer_id=g.user_id,
            provider=provider,
            api_key_encrypted=encrypted
        )
        db.session.add(new_key)
    
    db.session.commit()
    
    return jsonify({'success': True, 'provider': provider}), 201

@api_keys_bp.route('', methods=['GET'])
@login_required
def list_api_keys():
    """List stored API keys (masked)"""
    
    keys = db.session.query(TrainerAPIKey).filter_by(trainer_id=g.user_id).all()
    
    return jsonify({
        'keys': [k.to_dict(include_key=False) for k in keys],
        'count': len(keys)
    }), 200

@api_keys_bp.route('/<provider>', methods=['DELETE'])
@login_required
def delete_api_key(provider):
    """Delete stored API key"""
    
    key = db.session.query(TrainerAPIKey).filter_by(
        trainer_id=g.user_id,
        provider=provider
    ).first()
    
    if not key:
        return jsonify({'error': 'Key not found'}), 404
    
    db.session.delete(key)
    db.session.commit()
    
    return jsonify({'success': True}), 200
```

- [ ] **Step 3: Register blueprint in app/__init__.py**

```python
from app.routes import api_keys_bp
app.register_blueprint(api_keys_bp)
```

- [ ] **Step 4: Commit**

```bash
git add app/routes/generator.py app/routes/api_keys.py
git commit -m "feat: add AI generator API and API key management endpoints"
```

---

## Phase 4: Frontend AI Dialog (NEW - 2 Tasks)

### Task 14: AI Model Selection Modal

**Files:**
- Create: `app/templates/partials/ai_model_dialog.html`

- [ ] **Step 1: Create HTML template**

```html
<!-- app/templates/partials/ai_model_dialog.html -->

<div id="ai-model-dialog" x-show="showAIDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
  <div class="bg-secondary-900 rounded-lg border border-gray-700 w-full max-w-2xl mx-4 p-6">
    <h2 class="text-2xl font-bold mb-6">Generate Session with AI</h2>
    
    <form @submit.prevent="generateWithAI()">
      <!-- Model Selection -->
      <div class="mb-6">
        <label class="block text-sm font-semibold mb-3">Choose AI Model</label>
        <div class="grid grid-cols-3 gap-4">
          <label class="relative">
            <input type="radio" x-model="aiConfig.provider" value="claude" class="sr-only">
            <div class="border-2 rounded-lg p-4 cursor-pointer transition"
                 :class="aiConfig.provider === 'claude' ? 'border-accent bg-blue-900/30' : 'border-gray-600 hover:border-gray-500'">
              <div class="font-semibold">Claude</div>
              <div class="text-xs text-gray-400">Anthropic</div>
            </div>
          </label>
          
          <label class="relative">
            <input type="radio" x-model="aiConfig.provider" value="gpt4" class="sr-only">
            <div class="border-2 rounded-lg p-4 cursor-pointer transition"
                 :class="aiConfig.provider === 'gpt4' ? 'border-accent bg-blue-900/30' : 'border-gray-600 hover:border-gray-500'">
              <div class="font-semibold">GPT-4</div>
              <div class="text-xs text-gray-400">OpenAI</div>
            </div>
          </label>
          
          <label class="relative">
            <input type="radio" x-model="aiConfig.provider" value="gemini" class="sr-only">
            <div class="border-2 rounded-lg p-4 cursor-pointer transition"
                 :class="aiConfig.provider === 'gemini' ? 'border-accent bg-blue-900/30' : 'border-gray-600 hover:border-gray-500'">
              <div class="font-semibold">Gemini</div>
              <div class="text-xs text-gray-400">Google</div>
            </div>
          </label>
        </div>
      </div>

      <!-- API Key Input -->
      <div class="mb-6">
        <label class="block text-sm font-semibold mb-2">API Key</label>
        <input 
          type="password" 
          x-model="aiConfig.api_key"
          placeholder="Paste your API key here"
          class="w-full bg-primary-900 border border-gray-600 rounded px-4 py-2 text-white focus:border-accent transition"
        >
        <div class="mt-2 text-xs text-gray-400">
          <label class="flex items-center gap-2">
            <input type="checkbox" x-model="aiConfig.save_key" class="w-4 h-4">
            Remember this key for future sessions
          </label>
        </div>
      </div>

      <!-- Prompt -->
      <div class="mb-6">
        <label class="block text-sm font-semibold mb-2">What kind of session do you want?</label>
        <textarea 
          x-model="aiConfig.prompt"
          placeholder="E.g., 'Fokus auf Aufschlag und Beinarbeit mit viel Balleimertraining'"
          class="w-full bg-primary-900 border border-gray-600 rounded px-4 py-3 text-white focus:border-accent transition resize-none placeholder-gray-600"
          rows="3"
        ></textarea>
      </div>

      <!-- Action Buttons -->
      <div class="flex gap-3">
        <button 
          type="submit"
          class="flex-1 px-6 py-3 bg-accent hover:bg-blue-600 text-white rounded-lg font-semibold transition disabled:opacity-50"
          :disabled="!aiConfig.provider || !aiConfig.api_key || !aiConfig.prompt"
        >
          Generate Session
        </button>
        <button 
          type="button"
          @click="showAIDialog = false"
          class="px-6 py-3 border border-gray-600 hover:bg-gray-800 rounded-lg transition"
        >
          Cancel
        </button>
      </div>
    </form>
  </div>
</div>
```

- [ ] **Step 2: Commit**

```bash
git add app/templates/partials/ai_model_dialog.html
git commit -m "ui: add AI model selection dialog template"
```

---

### Task 15: Alpine.js AI Integration

**Files:**
- Modify: `app/static/js/components.js` (add AI functions)

- [ ] **Step 1: Add to app/static/js/components.js**

```javascript
function sessionCreator() {
  return {
    showAIDialog: false,
    aiConfig: {
      provider: 'claude',
      api_key: '',
      prompt: '',
      save_key: false
    },
    
    openAIDialog() {
      this.showAIDialog = true;
    },
    
    async generateWithAI() {
      if (!this.aiConfig.provider || !this.aiConfig.api_key || !this.aiConfig.prompt) {
        alert('Please fill in all fields');
        return;
      }
      
      try {
        const response = await fetch('/api/generator/ai-suggest', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${this.getAuthToken()}`
          },
          body: JSON.stringify({
            level: this.sessionLevel,
            prompt: this.aiConfig.prompt,
            provider: this.aiConfig.provider,
            api_key: this.aiConfig.api_key,
            save_key: this.aiConfig.save_key
          })
        });
        
        if (!response.ok) {
          const error = await response.json();
          alert(`Error: ${error.error}`);
          return;
        }
        
        const data = await response.json();
        this.populateSessionFromAI(data.suggested_session);
        this.showAIDialog = false;
      } catch (error) {
        alert(`Failed to generate session: ${error.message}`);
      }
    },
    
    populateSessionFromAI(session) {
      // Populate session editor with AI-generated content
      this.session = session;
    },
    
    getAuthToken() {
      // Get JWT token from localStorage or session storage
      return localStorage.getItem('auth_token') || '';
    }
  }
}
```

- [ ] **Step 2: Commit**

```bash
git add app/static/js/components.js
git commit -m "feat: add Alpine.js AI session generation functions"
```

---

## Remaining Phases

[Phases 5-6 from original plan remain largely unchanged, but now include AI-generated sessions in the dashboard]

---

## Summary of AI Integration Changes

**New Files:**
- `app/services/key_manager.py` - Encryption service
- `app/services/ai_generator_service.py` - AI API integrations
- `app/routes/api_keys.py` - API key management endpoints
- `app/templates/partials/ai_model_dialog.html` - AI selector UI

**Modified Files:**
- `app/models.py` - Add TrainerAPIKey model
- `app/routes/generator.py` - Add /api/generator/ai-suggest endpoint
- `app/static/js/components.js` - Add AI generation functions
- `requirements.txt` - Add anthropic, openai, google-generativeai SDKs

**New Dependencies:**
- anthropic >= 0.18.0
- openai >= 1.3.0
- google-generativeai >= 0.3.0
- cryptography >= 41.0.0

---

**Plan updated and saved to include AI-powered session generation with support for Claude, GPT-4, and Gemini.**

Which execution approach would you prefer?

1. **Subagent-Driven (recommended)** - Fresh subagent per task
2. **Inline Execution** - Execute tasks in this session