import hashlib
import re
from typing import List

def slugify(text: str) -> str:
    """Convert text to URL-safe slug: 'Aufschlag mit Rotation' → 'aufschlag_mit_rotation'"""
    # Normalize whitespace
    text = re.sub(r'\s+', '_', text.strip())
    # Remove non-alphanumeric except underscore
    text = re.sub(r'[^a-zA-Z0-9_-]', '', text)
    # Lowercase
    text = text.lower()
    # Remove multiple underscores
    text = re.sub(r'_+', '_', text)
    return text.strip('_')

def hash_content(text: str) -> str:
    """Generate MD5 hash of normalized content for duplicate detection"""
    # Normalize: lowercase, remove extra whitespace
    normalized = re.sub(r'\s+', ' ', text.lower().strip())
    return hashlib.md5(normalized.encode('utf-8')).hexdigest()

def categorize_technik(text: str) -> List[str]:
    """Extract technik keywords from text (Aufschlag, Rückschlag, etc.)"""
    keywords = {
        "aufschlag": ["aufschlag", "serve", "aufschlagtraining"],
        "rückschlag": ["rückschlag", "return", "return-schlag"],
        "beinarbeit": ["beinarbeit", "footwork", "bewegung"],
        "taktik": ["taktik", "strategie", "spielweise"],
        "toppin": ["toppin", "top-spin", "topspin"],
        "sidespin": ["sidespin", "seitenspin"],
    }

    text_lower = text.lower()
    found = []

    for tech, variations in keywords.items():
        if any(var in text_lower for var in variations):
            found.append(tech.capitalize())

    return found if found else ["Allgemein"]

def estimate_difficulty(text: str) -> str:
    """Estimate difficulty level from text keywords"""
    text_lower = text.lower()

    profi_keywords = ["profi", "fortgeschrittene", "wettkampf", "advanced"]
    if any(kw in text_lower for kw in profi_keywords):
        return "Profi"

    anfaenger_keywords = ["anfänger", "grundlagen", "beginners", "basic"]
    if any(kw in text_lower for kw in anfaenger_keywords):
        return "Anfänger"

    return "Fortgeschrittene"
