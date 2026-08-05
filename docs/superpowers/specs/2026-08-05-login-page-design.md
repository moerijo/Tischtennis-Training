# Login-Seite & Browser-Auth-Flow

## Kontext

Beim Live-Test der App (siehe Session vom 2026-08-05) wurde festgestellt:

- `/dashboard` ist per `@login_required`-Decorator (aus `app/auth.py`) hinter einem
  `Authorization: Bearer <token>`-Header geschützt. Eine normale Browser-Navigation
  (`GET /dashboard`) kann diesen Header nicht setzen — die Seite ist damit im Browser
  aktuell nicht erreichbar.
- Es existiert keine Login-/Registrierungs-UI. Die Backend-Klasse `SupabaseAuth`
  (`sign_up`, `sign_in`, `get_user`, `sign_out`) ist implementiert, aber über keine
  Route erreichbar.
- `app/static/js/sessions.js` schickt bei keinem seiner `fetch()`-Aufrufe gegen
  `/api/sessions/*` einen `Authorization`-Header mit, obwohl alle diese Endpoints
  `@login_required` sind (`app/routes/sessions.py`). Selbst mit einem gültigen
  Login würden alle API-Calls im Dashboard mit 401 fehlschlagen.

Ziel dieses Features: Eine Login-/Registrierungsseite und den nötigen Client-Code,
damit ein Trainer sich im Browser anmelden und das Dashboard tatsächlich nutzen kann.

## Architektur

Neue Dateien:

- `app/templates/login.html` — Seite mit Umschalter zwischen "Anmelden" und
  "Registrieren", Dark-Theme konsistent mit `dashboard.html`, Alpine.js (wie im
  Rest der App über CDN eingebunden, siehe `dashboard.html:962`).
- `app/static/js/auth.js` — gemeinsames Auth-Modul:
  - Token im `localStorage` speichern/lesen/löschen
  - Seiten-Guard: auf geschützten Seiten kein Token vorhanden → Redirect zu `/login`
  - Globaler `fetch`-Wrapper, der für Same-Origin-Requests automatisch den
    `Authorization: Bearer <token>`-Header ergänzt (siehe Datenfluss unten)
- `app/routes/auth.py` — neue Blueprint:
  - `GET /login` — rendert `login.html` (keine Auth nötig)
  - `POST /api/auth/register` — Wrapper um `SupabaseAuth.sign_up`
  - `POST /api/auth/login` — Wrapper um `SupabaseAuth.sign_in`

Änderungen an bestehenden Dateien:

- `app/__init__.py` — neue Blueprint registrieren (gleiches Try/Except-Pattern wie
  die anderen Blueprints)
- `app/routes/main.py` — `@login_required` von der `/dashboard`-Route entfernen
- `app/templates/dashboard.html` — `auth.js` als erstes Script einbinden (vor
  `ai_modal.js` und `sessions.js`)

## Datenfluss

1. Nutzer ruft `/login` auf → lädt frei (kein Header nötig)
2. Formular sendet `POST /api/auth/login` (oder `/api/auth/register`) mit
   `{email, password[, name]}`
3. Bei Erfolg: Response enthält `access_token` + `user` → Token wird in
   `localStorage` unter einem festen Key gespeichert, Redirect zu `/dashboard`
4. `/dashboard` lädt `auth.js` vor den übrigen Scripts:
   - Kein Token vorhanden → sofortiger Redirect zu `/login`
   - Token vorhanden → `window.fetch` wird überschrieben, sodass alle nachfolgenden
     `fetch()`-Aufrufe aus `sessions.js`/`ai_modal.js` automatisch den
     `Authorization`-Header bekommen, ohne dass diese Dateien geändert werden müssen
5. Antwortet ein beliebiger Fetch mit `401`: Token aus `localStorage` löschen,
   Redirect zu `/login`

## Fehlerbehandlung

- `POST /api/auth/login` mit falschen Zugangsdaten → generische Fehlermeldung
  ("Invalid credentials"), analog zum bestehenden Stil in `app/auth.py` (keine
  User-Enumeration)
- `POST /api/auth/register` mit bereits existierender E-Mail → generische
  Fehlermeldung, kein Leak ob die E-Mail schon registriert ist
- Client zeigt Fehler inline im Formular an (kein Alert/Redirect)
- Läuft der Token ab oder wird ein API-Call mit `401` beantwortet, während der
  Nutzer im Dashboard ist → automatischer Redirect zu `/login`

## Testing

Manueller Browser-Test:

1. `/login` aufrufen, neuen Trainer registrieren
2. Da das Supabase-Projekt aktuell E-Mail-Bestätigung verlangt: Bestätigung über
   das bereits existierende Admin-Testskript durchführen (kein UI-Feature,
   nur für den lokalen Testlauf)
3. Mit den Zugangsdaten einloggen → Redirect zu `/dashboard`
4. Prüfen, dass die Sessions-Liste lädt (`GET /api/sessions` mit Auth-Header)
5. Eine Session erstellen (regelbasiert) und Anzeige im Dashboard verifizieren
6. Logout-Fall (Token manuell aus `localStorage` löschen) → Reload von
   `/dashboard` muss zu `/login` redirecten

## Out of Scope

- Passwort-Reset-Flow
- HttpOnly-Cookie-basierte Server-Session (bewusst gegen entschieden, siehe
  Diskussion in der Brainstorming-Session — client-seitige Prüfung wurde gewählt)
- Deaktivieren der E-Mail-Bestätigung im Supabase-Projekt (bleibt aktiv;
  Bestätigung erfolgt im Testlauf manuell über die Admin-API)
