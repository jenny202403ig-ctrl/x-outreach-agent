"""
Noise Detection for X Outreach Agent

Identifies accounts that are NOT individual founders/builders:
podcasts, communities, agencies, VC firms, coaching businesses, etc.
"""

import re

from .scorer import _check_keywords


NOISE_KEYWORDS_EXACT = [
    'podcast', 'official account', 'venture capital',
    'vc firm', 'our team', 'join our',
    'discord server', 'live events',
    'investment banking', 'pvt ltd', 'crypto influencer',
    'apparel', 'clothing',
    'pr agency', 'marketing agency',
]

NOISE_KEYWORDS_WORD = re.compile(
    r'\b(?:' + '|'.join([
        'community', 'news', 'media', 'agency', 'studio',
        'conference', 'event', 'coach', 'mentor', 'course',
        'academy', 'newsletter', 'magazine', 'club',
        'recording', 'streaming', 'fashion',
    ]) + r')\b',
    re.IGNORECASE
)

NOISE_WE_RE = re.compile(r"\bwe(?:'re| are| help| assist| bring)\b", re.IGNORECASE)

NOISE_PLATFORM_ACCOUNTS = {
    'indiehackers', 'saastr', 'bootstrappers',
}


def detect_noise(bio, display_name, username=None, followers=0):
    """
    Check if an account is noise (not an individual founder).

    Returns:
        (is_noise: bool, reason: str or None)
    """
    combined = ((bio or '') + ' ' + (display_name or '')).lower()

    for kw in NOISE_KEYWORDS_EXACT:
        if kw in combined:
            return True, kw

    m = NOISE_KEYWORDS_WORD.search(combined)
    if m:
        return True, m.group(0)

    if NOISE_WE_RE.search(combined):
        return True, 'group/org'

    if username and username.lower() in NOISE_PLATFORM_ACCOUNTS:
        return True, 'platform account'

    if followers and followers > 200000:
        has_indie = _check_keywords(combined, [
            'indie', 'bootstrapped', 'solo founder', 'solopreneur',
            'build in public', 'micro-saas', 'micro saas',
        ])
        if not has_indie:
            return True, 'high-follower non-indie'

    return False, None
