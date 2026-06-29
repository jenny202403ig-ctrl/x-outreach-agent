"""
Bio Scoring Engine for X Outreach Agent

Scores Twitter/X profiles using a 4-signal system to identify
target candidates (e.g., indie founders building products).

Signals:
  A — Identity: founder/maker self-identification
  B — Traction: revenue or growth indicators
  C — Funding: bootstrap/self-funded stance
  D — Product: evidence of active product building
"""

import re


# ── Signal Keywords ──────────────────────────────────────────────────────────

SIGNAL_A_KEYWORDS = [
    'indie founder', 'solo founder', 'solopreneur',
    'indie hacker', 'indie hacking', 'indie maker',
    'independent founder',
]

SIGNAL_B_KEYWORDS = [
    'build in public', 'building in public', 'mrr', 'open metrics',
    'paying customers', 'revenue:',
]
SIGNAL_B_REGEX = re.compile(r'\$\d+[k]?\s*(mrr|arr|revenue)', re.IGNORECASE)

SIGNAL_C_KEYWORDS = [
    'bootstrapped', 'bootstrapping', 'no vc', 'self-funded',
    'vc-free', 'ramen', 'profitable',
]

SIGNAL_D_KEYWORDS = [
    'shipped', 'shipping',
    'launched', 'launching',
    'saas', 'software',
]

SIGNAL_D_WEAK_KEYWORDS = [
    'built', 'building', 'builder',
    'app', 'apps',
    'tool', 'tools',
    'product', 'products',
]

# ── Founder Detection ────────────────────────────────────────────────────────

FOUNDER_POSITIVE_RE = re.compile(
    r'(?:indie|solo|independent|bootstrapped|2x|serial|ai|saas|micro.?saas)\s+founder'
    r'|founder\s+(?:of\s+@|&\s+(?:ceo|cto|dev|maker|builder|hacker))'
    r'|founder\s*[|/·•]\s*(?:build|ship|launch|maker|dev|indie|bootstrap)',
    re.IGNORECASE
)
FOUNDER_STANDALONE_RE = re.compile(r'\bfounder\b', re.IGNORECASE)
FOUNDER_NEGATIVE_RE = re.compile(
    r'founder\s*(?:[-–—]|of)\s*(?:.*(?:capital|ventures|fund|asset|invest|bank|pvt|ltd|political|party|front))',
    re.IGNORECASE
)

# ── Utility ──────────────────────────────────────────────────────────────────

URL_RE = re.compile(r'https?://\S+')
EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}')
EMAIL_BLOCKLIST = {'example.com', 'email.com', 'test.com', 'domain.com'}


def _check_keywords(text, keywords):
    if not text:
        return False
    t = text.lower()
    return any(kw in t for kw in keywords)


def extract_website(bio):
    """Extract the first non-Twitter URL from a bio."""
    if not bio:
        return None
    for u in URL_RE.findall(bio):
        u_clean = u.rstrip('.,;:!?)\'\"')
        if 'twitter.com' not in u_clean and 'x.com' not in u_clean:
            return u_clean
    return None


def extract_email(bio):
    """Extract an email address from a bio, filtering obvious fakes."""
    if not bio:
        return None
    match = EMAIL_RE.search(bio)
    if match:
        email = match.group(0)
        domain = email.split('@')[1].lower()
        if domain not in EMAIL_BLOCKLIST:
            return email
    return None


def score_bio(bio, username=None, website_url=None, display_name=None):
    """
    Score a Twitter bio using 4 signals.

    Returns:
        dict with keys: bio_score (0-4), tier, signal_A/B/C/D (bool)
    """
    b = (bio or '').lower()
    n = (display_name or '').lower()
    bn = b + ' ' + n

    has_founder_positive = bool(FOUNDER_POSITIVE_RE.search(bn))
    has_founder_standalone = bool(FOUNDER_STANDALONE_RE.search(bn))
    has_founder_negative = bool(FOUNDER_NEGATIVE_RE.search(bn))
    founder_signal = has_founder_positive or (has_founder_standalone and not has_founder_negative)

    A = _check_keywords(bn, SIGNAL_A_KEYWORDS) or founder_signal
    B = _check_keywords(bn, SIGNAL_B_KEYWORDS) or bool(SIGNAL_B_REGEX.search(b))
    C = _check_keywords(bn, SIGNAL_C_KEYWORDS)

    has_strong_d = _check_keywords(bn, SIGNAL_D_KEYWORDS)
    has_weak_d = _check_keywords(bn, SIGNAL_D_WEAK_KEYWORDS)
    has_any_abc = A or B or C
    D = bool(website_url) or has_strong_d or (has_weak_d and has_any_abc)

    score = sum([A, B, C, D])
    if score >= 3:
        tier = 'Qualified'
    elif score == 2:
        tier = 'Maybe'
    elif score == 1:
        tier = 'Review'
    else:
        tier = 'Discard'

    return {
        'bio_score': score,
        'tier': tier,
        'signal_A': A,
        'signal_B': B,
        'signal_C': C,
        'signal_D': D,
    }


def compute_priority(score, followers, has_email, is_noise):
    """Compute a 1-5 priority score for outreach ordering."""
    if is_noise:
        return 1
    p = 0
    if score >= 3:
        p += 2
    elif score == 2:
        p += 1
    if 500 <= (followers or 0) <= 50000:
        p += 1
    if has_email:
        p += 1
    if not is_noise:
        p += 1
    return min(p, 5)


# ── CLI ──────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("Usage: python scorer.py 'bio text here'")
        print("Example: python scorer.py 'indie founder | building SaaS tools | $5K MRR | bootstrapped'")
        sys.exit(1)

    bio = ' '.join(sys.argv[1:])
    website = extract_website(bio)
    result = score_bio(bio, website_url=website)

    print(f"\nBio: {bio}")
    print(f"Score: {result['bio_score']}/4 → {result['tier']}")
    print(f"  A (Identity):  {'✓' if result['signal_A'] else '✗'}")
    print(f"  B (Traction):  {'✓' if result['signal_B'] else '✗'}")
    print(f"  C (Funding):   {'✓' if result['signal_C'] else '✗'}")
    print(f"  D (Product):   {'✓' if result['signal_D'] else '✗'}")
    if website:
        print(f"  Website: {website}")
