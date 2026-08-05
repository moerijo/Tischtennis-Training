# REST API Documentation

Complete REST API reference for Tischtennis-Training Web-App.

## Base URL

```
http://localhost:5000/api
```

All endpoints require authentication (JWT token in Authorization header).

## Authentication

### Login

```http
POST /auth/login
Content-Type: application/json

{
  "email": "trainer@example.com",
  "password": "secure-password"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "session": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "user": {
      "id": "uuid",
      "email": "trainer@example.com",
      "name": "Trainer Name"
    }
  }
}
```

### Signup

```http
POST /auth/signup
Content-Type: application/json

{
  "email": "trainer@example.com",
  "password": "secure-password",
  "name": "Trainer Name"
}
```

**Response (201 Created):**
```json
{
  "success": true,
  "user": {
    "id": "uuid",
    "email": "trainer@example.com",
    "name": "Trainer Name"
  }
}
```

## Headers

All requests require:
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

## Responses

### Success (2xx)

```json
{
  "success": true,
  "data": { }
}
```

### Error (4xx/5xx)

```json
{
  "error": "Error message",
  "code": "error_code"
}
```

## Sessions API

### Generate Rule-Based Session

Create a session using rule-based algorithm (no AI).

```http
POST /sessions/generate
Content-Type: application/json

{
  "level": "beginner",
  "focus_techniques": ["Aufschlag", "Rückhand"]
}
```

**Parameters:**
- `level` (required): "beginner" or "advanced"
- `focus_techniques` (optional): Array of technique strings

**Response (201 Created):**
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "trainer_id": "550e8400-e29b-41d4-a716-446655440001",
  "level": "beginner",
  "title": "Anfänger Training - Aufschlag & Rückhand",
  "total_minutes": 60,
  "ai_generated": false,
  "created_at": "2026-08-05T10:00:00Z",
  "phases": [
    {
      "phase_id": "550e8400-e29b-41d4-a716-446655440002",
      "phase_type": "warmup",
      "order_index": 0,
      "duration_minutes": 10,
      "exercises": [
        {
          "exercise_id": "550e8400-e29b-41d4-a716-446655440003",
          "exercise_title": "Ballkontrolle Grundschlag",
          "exercise_source": "archive",
          "duration_minutes": 5,
          "order_index": 0,
          "custom_notes": ""
        }
      ]
    },
    {
      "phase_type": "technique",
      "duration_minutes": 25,
      "exercises": [ ]
    },
    {
      "phase_type": "systems",
      "duration_minutes": 20,
      "exercises": [ ]
    },
    {
      "phase_type": "cooldown",
      "duration_minutes": 5,
      "exercises": [ ]
    }
  ]
}
```

### Generate AI-Powered Session

Create a session using Claude, GPT-4, or Gemini.

```http
POST /sessions/generate-ai
Content-Type: application/json

{
  "provider": "claude",
  "level": "advanced",
  "focus_techniques": ["Topspinloop", "Sidepin"]
}
```

**Parameters:**
- `provider` (required): "claude", "gpt4", or "gemini"
- `level` (required): "beginner" or "advanced"
- `focus_techniques` (optional): Array of technique strings

**Response (201 Created):**
```json
{
  "session_id": "uuid",
  "level": "advanced",
  "ai_generated": true,
  "provider": "claude",
  "total_minutes": 60,
  "phases": [ ]
}
```

**Error Cases:**
- `400 Bad Request`: Invalid provider or level
- `401 Unauthorized`: Missing/invalid JWT
- `422 Unprocessable Entity`: No API key for selected provider

### List Sessions

Get all sessions for authenticated trainer (paginated).

```http
GET /sessions?limit=10&offset=0
```

**Query Parameters:**
- `limit` (optional): Default 10, max 100
- `offset` (optional): Default 0

**Response (200 OK):**
```json
{
  "sessions": [
    {
      "session_id": "uuid",
      "trainer_id": "uuid",
      "title": "Anfänger Training",
      "level": "beginner",
      "ai_generated": false,
      "created_at": "2026-08-05T10:00:00Z",
      "total_minutes": 60
    }
  ],
  "total": 42,
  "limit": 10,
  "offset": 0
}
```

### Get Session Details

Retrieve complete session with all phases and exercises.

```http
GET /sessions/{session_id}
```

**Response (200 OK):**
```json
{
  "session_id": "uuid",
  "level": "beginner",
  "ai_generated": false,
  "total_minutes": 60,
  "phases": [
    {
      "phase_id": "uuid",
      "phase_type": "warmup",
      "duration_minutes": 10,
      "order_index": 0,
      "exercises": [
        {
          "exercise_id": "uuid",
          "exercise_title": "Exercise Name",
          "duration_minutes": 5,
          "order_index": 0,
          "custom_notes": ""
        }
      ]
    }
  ]
}
```

**Error Cases:**
- `404 Not Found`: Session doesn't exist
- `403 Forbidden`: Not session owner

### Update Session

Modify session title, notes, or phases.

```http
PUT /sessions/{session_id}
Content-Type: application/json

{
  "title": "Advanced Topsin Training",
  "notes": "Focus on loop drive technique"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "session": { }
}
```

**Error Cases:**
- `404 Not Found`: Session doesn't exist
- `403 Forbidden`: Not session owner
- `422 Unprocessable Entity`: Invalid data

### Delete Session

Delete a session (cascade deletes phases and exercises).

```http
DELETE /sessions/{session_id}
```

**Response (204 No Content):**
(empty body)

**Error Cases:**
- `404 Not Found`: Session doesn't exist
- `403 Forbidden`: Not session owner

## API Keys API

### List Saved API Keys

Get status of saved API keys (providers with keys stored).

```http
GET /trainer/api-keys
```

**Response (200 OK):**
```json
{
  "claude": true,
  "gpt4": false,
  "gemini": true
}
```

### Save API Key

Save or update API key for provider.

```http
POST /trainer/api-keys
Content-Type: application/json

{
  "provider": "claude",
  "api_key": "sk-ant-v0-..."
}
```

**Parameters:**
- `provider` (required): "claude", "gpt4", or "gemini"
- `api_key` (required): API key string (min 10 chars)

**Response (201 Created):**
```json
{
  "success": true,
  "message": "API key saved for claude"
}
```

**Error Cases:**
- `400 Bad Request`: Invalid provider or key format
- `422 Unprocessable Entity`: Key too short

### Delete API Key

Remove saved API key for provider.

```http
DELETE /trainer/api-keys/{provider}
```

**Response (204 No Content):**
(empty body)

**Error Cases:**
- `404 Not Found`: No key for this provider

## Exercises API

### Search Exercises

Search exercise archive by title or technique.

```http
GET /exercises/search?query=aufschlag&limit=20
```

**Query Parameters:**
- `query` (required): Search term
- `limit` (optional): Default 20, max 100

**Response (200 OK):**
```json
{
  "exercises": [
    {
      "id": "ex-001",
      "title": "Aufschlag Grundtechnik",
      "categories": {
        "schwierigkeit": "Anfänger",
        "technik": ["Aufschlag", "Grundtechnik"]
      },
      "dauer_minuten": 5
    }
  ],
  "total": 5
}
```

### Get Exercise by ID

```http
GET /exercises/{exercise_id}
```

**Response (200 OK):**
```json
{
  "id": "ex-001",
  "title": "Exercise Name",
  "categories": { },
  "dauer_minuten": 5
}
```

## Error Codes

| Code | Status | Description |
|------|--------|-------------|
| 400 | Bad Request | Invalid input or missing required fields |
| 401 | Unauthorized | Missing or invalid JWT token |
| 403 | Forbidden | User doesn't have permission (e.g., not session owner) |
| 404 | Not Found | Resource doesn't exist |
| 422 | Unprocessable Entity | Validation error (e.g., invalid provider) |
| 500 | Internal Server Error | Server error (should not happen) |

## Rate Limiting

Currently no rate limiting. Recommended for production:
- 100 requests/minute per user
- 10 AI generation requests/minute per user

## Timeouts

- AI API calls: 30 seconds maximum
- Database queries: 10 seconds maximum
- Regular requests: 5 seconds default

## Examples

### Complete Workflow

```bash
# 1. Signup
curl -X POST http://localhost:5000/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"trainer@example.com","password":"secure","name":"John Trainer"}'

# 2. Login
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"trainer@example.com","password":"secure"}'

# Extract access_token from response

# 3. Save Claude API Key
curl -X POST http://localhost:5000/api/trainer/api-keys \
  -H "Authorization: Bearer {access_token}" \
  -H "Content-Type: application/json" \
  -d '{"provider":"claude","api_key":"sk-ant-..."}'

# 4. Generate AI Session
curl -X POST http://localhost:5000/api/sessions/generate-ai \
  -H "Authorization: Bearer {access_token}" \
  -H "Content-Type: application/json" \
  -d '{"provider":"claude","level":"beginner","focus_techniques":["Aufschlag"]}'

# 5. List Sessions
curl -X GET "http://localhost:5000/api/sessions?limit=10" \
  -H "Authorization: Bearer {access_token}"
```

---

**API Version:** 1.0.0  
**Last Updated:** 2026-08-05
