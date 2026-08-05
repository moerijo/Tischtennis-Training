# User Guide for Tischtennis Trainers

A complete guide to using the Tischtennis-Training Web-App.

## Table of Contents

1. [Getting Started](#getting-started)
2. [Creating Sessions](#creating-sessions)
3. [Managing Sessions](#managing-sessions)
4. [AI Features](#ai-features)
5. [Best Practices](#best-practices)
6. [FAQ](#faq)

## Getting Started

### Sign Up

1. Go to `http://your-app-domain.com`
2. Click **"Sign Up"**
3. Enter your email and password
4. Click **"Create Account"**
5. Check your email for confirmation link
6. Click link to confirm email
7. Login with your email/password
8. You're ready to go!

### Your Dashboard

After login, you'll see:

- **"Generate Training (Rule-Based)"** button — Quick session creation
- **"Generate with AI"** button — AI-powered sessions (Claude, GPT-4, Gemini)
- **Your Sessions** list showing all created sessions
- **Filters**: Level (Beginner/Advanced) and Focus Techniques

## Creating Sessions

### Method 1: Rule-Based Generation (No AI)

**Fastest & Simplest:**

1. Select **Level**:
   - "Beginner" (Anfänger)
   - "Advanced" (Fortgeschrittene)

2. (Optional) Enter **Focus Techniques**:
   - Separate by comma: `Aufschlag, Rückhand, Topspinloop`
   - Leave blank for random exercises

3. Click **"Generate Training (Rule-Based)"**

4. Session created in ~1 second! ✓

**What happens:**
- App selects random exercises from archive
- Distributes across 4 phases (10/25/20/5 minutes)
- Saves to your session list

### Method 2: AI-Powered Generation

**Most Intelligent:**

1. Select **Level** and (optional) **Focus Techniques**

2. Click **"Generate with AI"**

3. **AI Provider Modal** opens:
   - Select provider: Claude, GPT-4, or Gemini
   - Provider info shows context window and model name

4. **API Key Section**:
   - **If key is saved**: Shows "✓ Key is saved" (green badge)
   - **If key is NOT saved**: Input field appears
   
5. **To save a new API key**:
   - Click input field
   - Paste your API key (from provider's website)
   - Click **"Save Key"**
   - Shows success message (green)
   - Key is encrypted and stored securely

6. Click **"Generate Session"**

7. AI processes your request (~10-30 seconds)

8. Session created with AI-optimized exercises ✓

**AI Provider Comparison:**

| Provider | Speed | Cost | Context | Best For |
|----------|-------|------|---------|----------|
| **Claude** | Medium | $$ | 200K | Detailed sessions |
| **GPT-4** | Slow | $$$ | 128K | Creative variations |
| **Gemini** | Fast | $ | 1M | Large focus areas |

**Pro Tip:** Use Claude for consistent, well-structured sessions.

## Managing Sessions

### View Session Details

1. Find session in list
2. Click **"View"** button
3. See:
   - All 4 phases (warmup/technique/systems/cooldown)
   - Exercises per phase with durations
   - Exercise sources (from archive)
   - Total time (always 60 minutes)

### Edit Session

1. Click **"Edit"** (pencil icon)
2. Change:
   - Title
   - Notes/description
   - Individual exercises (coming soon)
3. Click **"Save Changes"**

### Delete Session

1. Click **"Delete"** (trash icon)
2. Confirm deletion
3. Session removed from list

**Note:** Deletion is permanent. No recovery possible.

### Print Session

1. Open session details
2. Press `Ctrl+P` (or `Cmd+P` on Mac)
3. Select **"Print to PDF"**
4. Choose save location

**Pro Tip:** Print before training for reference sheet.

## AI Features

### Setting Up API Keys

**Get Your API Keys:**

#### Claude (Recommended)
1. Go to [https://console.anthropic.com](https://console.anthropic.com)
2. Sign up or login
3. Navigate to **API Keys**
4. Click **"Create Key"**
5. Name it "Tischtennis Training"
6. Copy the key (`sk-ant-...`)
7. Paste in app, click "Save Key"

#### GPT-4
1. Go to [https://platform.openai.com](https://platform.openai.com)
2. Click **"API Keys"** in left menu
3. Click **"Create new secret key"**
4. Name it
5. Copy and paste in app

#### Google Gemini
1. Go to [https://ai.google.dev](https://ai.google.dev)
2. Click **"Get API Key"**
3. Select your Google account
4. Click **"Create API key"**
5. Copy and paste in app

### Understanding AI Output

**What the AI generates:**

1. **Smart Exercise Selection**: AI chooses exercises matching your focus techniques
2. **Progressive Structure**: Exercises progress from basic to advanced
3. **Time Distribution**: AI optimizes exercise duration based on difficulty
4. **Proper Transitions**: Smooth flow between phases

**Example - AI Session for "Advanced/Topspinloop":**
- Warmup: Ball control + footwork
- Technique: Topspin fundamentals → Loop drive practice
- Systems: Topspin vs. chopped returns → Game scenarios
- Cooldown: Stretching

### When AI Fails (Fallback)

**If AI timeout or error:**

1. System automatically falls back to Rule-Based
2. You still get a valid 60-minute session
3. Session marked as "Rule-Based" (not "AI Generated")
4. No extra charges for failed AI attempts

**Reasons for timeout:**
- Network connection slow
- API provider overloaded (rare)
- Uncommon focus technique (no exercises in archive)

## Best Practices

### 1. Session Planning

**Before generating:**
- Decide training level (Beginner vs Advanced)
- Identify 2-3 focus techniques
- Consider trainer experience level

**After generating:**
- Review exercises (ensure appropriate)
- Adjust if needed
- Print or screenshot for reference

### 2. Using Focus Techniques

**Most effective combinations:**
- Beginner: `Aufschlag, Grundschlag`
- Intermediate: `Aufschlag, Rückhand, Netzspiel`
- Advanced: `Topspinloop, Konter, Flip`

**Avoid:**
- Too many techniques (> 5)
- Contradicting techniques (e.g., "Anfänger" with advanced techniques)
- Misspelled technique names

### 3. AI Usage

**Optimal workflow:**
1. Use AI for varied, challenging sessions
2. Use Rule-Based for quick, standard sessions
3. Combine both for comprehensive training plan

**Budget tips:**
- Claude: Best quality (~$0.03 per session)
- Gemini: Most cost-effective (~$0.001 per session)
- GPT-4: Premium quality (~$0.10 per session)

### 4. Session Execution

**During training:**
1. Print session before class
2. Show students phases on screen
3. Time each exercise (use phone timer)
4. Adjust on-the-fly if needed
5. Note which exercises worked well

**After training:**
- Add feedback/notes to session
- Mark exercises that were effective
- Use for future planning

## FAQ

### Q: Can I generate unlimited sessions?

**A:** Yes! No limit on generation. Cost only applies if using AI and paying for API keys.

### Q: What if I run out of AI API credits?

**A:** Sessions fall back to Rule-Based automatically. You'll still get valid sessions.

### Q: Can I share sessions with other trainers?

**A:** Coming in Phase 4! For now, sessions are personal.

### Q: How do I update my API key?

**A:** 
1. Click "Generate with AI"
2. Select provider
3. If key is saved, click "Delete Key"
4. Enter new key, click "Save Key"

### Q: Can I edit individual exercises in a session?

**A:** Coming soon! For now, regenerate if you want different exercises.

### Q: Is my data private/secure?

**A:** Yes!
- ✓ Only you can see your sessions
- ✓ API keys are encrypted
- ✓ Database is hosted on Supabase (ISO 27001 certified)
- ✓ All communication via HTTPS

### Q: How long does AI generation take?

**A:** 
- Claude: 15-30 seconds
- GPT-4: 20-40 seconds
- Gemini: 10-25 seconds

**Timeout:** If takes > 30 seconds, falls back to Rule-Based.

### Q: What if the AI generates weird exercises?

**A:** This is rare. If it happens:
1. Take a screenshot and report it
2. Regenerate with different technique focus
3. Use Rule-Based as alternative
4. Help us improve by sharing feedback

### Q: Can I download my sessions?

**A:** Currently print-to-PDF only. Export feature coming soon.

### Q: How many sessions can I create?

**A:** No limit! Storage is included in your Supabase account.

### Q: What if I forget my password?

**A:** 
1. Click "Forgot Password" on login
2. Enter email
3. Check inbox for reset link
4. Click link and create new password

### Q: Can I delete my account?

**A:** Contact support at mkmusic.art@googlemail.com to delete.

### Q: Which AI is best for beginners?

**A:** Claude or Gemini.
- Claude: Most structured, best transitions
- Gemini: Fastest, most cost-effective

### Q: Can I use this offline?

**A:** No, app requires internet connection (cloud-based).

### Q: What browsers are supported?

**A:** All modern browsers:
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

### Q: Is there a mobile app?

**A:** Web app is mobile-responsive. Download PWA:
1. In browser, click "Install App" (if prompted)
2. App runs on home screen like native app
3. Works offline for previously loaded sessions (coming soon)

## Tips & Tricks

### 💡 Pro Tip #1: Session Templates

Create "template" sessions for repeated training:
1. Generate perfect session
2. Save name/notes
3. Reuse same exercises weekly
4. Adjust as needed

### 💡 Pro Tip #2: Progressive Training

Build progression across sessions:
- Week 1: Basic techniques (Beginner)
- Week 2: Intermediate focus (Advanced/Grundschlag)
- Week 3: Advanced focus (Advanced/Topspinloop)

### 💡 Pro Tip #3: AI Variety

Use different AI providers for variety:
- Monday: Claude (detailed)
- Wednesday: Gemini (quick)
- Friday: GPT-4 (creative)

### 💡 Pro Tip #4: Combination Technique

Mix rule-based and AI:
- Rule-Based: Fundamentals (Montag-Mittwoch)
- AI-Powered: Advanced variations (Freitag-Sonntag)

### 💡 Pro Tip #5: Backup Sessions

Print important sessions as PDF:
1. Open session
2. Press Ctrl+P
3. Save as PDF
4. Store locally for backup

## Support & Feedback

**Need help?**
- 📧 Email: mkmusic.art@googlemail.com
- 🐛 Report bug: [GitHub Issues](https://github.com/moerijo/Tischtennis-Training/issues)
- 💬 Feature request: GitHub Issues or email

**Share feedback!**
We'd love to hear:
- What you like about the app
- What could be improved
- New features you want
- Bugs you found

---

**Happy Training! 🏓**

**User Guide Version:** 1.0.0  
**Last Updated:** 2026-08-05
