import re
from typing import Tuple
from pipeline.models import RawOpportunity

DROP_TITLE_PATTERN = re.compile(
    r"\b(senior|sr\.?|lead|principal|staff|architect|director|manager|vp|head\s+of|"
    r"accountant|accounting|bookkeeper|telecaller|tele[\s-]?sales|bpo|"
    r"sales|pre[\s-]?sales|inside\s+sales|field\s+sales|business\s+development|business\s+growth|"
    r"bd|bda|bde|sdr|bdr|partnerships?|alliances?|client\s+acquisition|customer\s+acquisition|"
    r"revenue|revops|outreach|founder'?s?\s+office|category\s+management|"
    r"account\s+executive|account\s+manager|relationship\s+manager|lead\s+generation|"
    r"support|customer\s+success|help[\s-]?desk|service\s+desk|call\s+center|contact\s+center|"
    r"voice\s+process|non[\s-]?voice|"
    r"talent\s+acquisition|talent\s+partner|staffing|sourcing|people\s+ops|people\s+operations|"
    r"hr|human\s+resources|recruiter|recruitment|campus\s+relations|"
    r"marketing|growth|seo|sem|social\s+media|brand|public\s+relations|copywriter|copywriting|"
    r"content\s+writer|graphic\s+design|video\s+editor|ui/ux|ux/ui|"
    r"operations|supply\s+chain|logistics|procurement|finance|financial|legal|compliance|audit|tax|"
    r"admin|administration|data\s+entry|back\s+office|receptionist|"
    r"tutor|teacher|faculty|counselor|counsellor|civil|mechanical|electrical|"
    r"conductor|constable|clerk|peon|driver|anganwadi|police|army|navy|sarkari|govt|"
    r"international\s+trade|abap|connexion|login|homepage|welcome\s+to|news)\b",
    re.IGNORECASE,
)

DROP_NON_TECH_PATTERN = re.compile(
    r"\b(tally|quickbooks|zoho\s+books|b\.?\s*com|m\.?\s*com|mba\s+finance|chartered\s+accountant|"
    r"bookkeeping|accounts\s+payable|accounts\s+receivable|financial\s+closing|"
    r"telecalling|cold\s+calling|field\s+sales|inside\s+sales|sales\s+target|sales\s+quota|"
    r"lead\s+generation|business\s+development\s+associate|business\s+growth|sales\s+development\s+representative|"
    r"client\s+acquisition|customer\s+acquisition|cold\s+outreach|b2b\s+sales|b2c\s+sales|"
    r"outbound\s+calls|inbound\s+calls|voice\s+process|non[\s-]?voice\s+process|"
    r"customer\s+support|technical\s+support|tech\s+support|it\s+support|help[\s-]?desk|"
    r"service\s+desk|l1\s+support|l2\s+support|zendesk|freshdesk|customer\s+queries|"
    r"talent\s+acquisition|campus\s+recruitment|candidate\s+sourcing|end[\s-]?to[\s-]?end\s+recruitment|"
    r"digital\s+marketing|performance\s+marketing|email\s+marketing|social\s+media\s+marketing|"
    r"seo\s+optimization|google\s+ads|meta\s+ads|campaign\s+management|"
    r"mot\s+de\s+passe|tiers\s+payant|sarkari|ssc\s+cgl|upsc|railway\s+recruitment|ibps)\b",
    re.IGNORECASE,
)

DROP_EXPERIENCE_PATTERN = re.compile(
    r"(?:"
    r"(?<!0[\s\-–])(?<!0\s{1}to\s)\b([1-9]|[1-4][0-9])\s*\+?\s*(?:[-–to]+\s*[1-9][0-9]?\s*)?(?:years?|yrs?)\s+(?:\w+\s+){0,3}(?:experience|exp)\b"
    r"|\b(?:experience|exp)\s*[:\-–]?\s*(?:of\s+)?(?:min\.?|minimum|at\s+least)?\s*([1-9]|[1-4][0-9])\s*\+?\s*(?:years?|yrs?)\b"
    r"|\b(?:minimum|min\.?|at\s+least|requires?|required|with)\s+(?:of\s+)?([1-9]|[1-4][0-9])\s*\+?\s*(?:years?|yrs?)\b"
    r"|\b([1-9]|[1-4][0-9])\+\s*(?:years?|yrs?)\b"
    r")",
    re.IGNORECASE,
)

DROP_UNPAID_PATTERN = re.compile(
    r"\b(unpaid|no\s+stipend|without\s+stipend|zero\s+stipend|voluntary\s+internship|uncompensated)\b",
    re.IGNORECASE,
)

# Title MUST look like an actual software/engineering/data/tech job or internship
TECH_ROLE_TITLE_PATTERN = re.compile(
    r"\b(software|developer|engineer|sde|programmer|coder|full[\s-]?stack|backend|back[\s-]?end|"
    r"frontend|front[\s-]?end|web\s+dev|web\s+developer|mobile|android|ios|flutter|"
    r"react|node|java|python|spring|data\s+analyst|data\s+engineer|data\s+scientist|"
    r"big\s+data|ml|ai\s+developer|ai\s+engineer|devops|cloud|qa|test|sdet|"
    r"graduate\s+engineer\s+trainee|trainee|associate\s+software|founding\s+engineer|"
    r"off[\s-]?campus\s+drive|walk[\s-]?in\s+drive)\b",
    re.IGNORECASE,
)

KEEP_PATTERN = re.compile(
    r"\b(mca|master\s+of\s+computer\s+applications|b\.?\s*tech|b\.?\s*e\.?|bca|"
    r"cs\s*/\s*it|any\s+graduate|fresher|freshers|intern|internship|trainee|"
    r"walk[\s-]?in|walkin|off[\s-]?campus|pool[\s-]?campus|mass\s+hiring|"
    r"nqt|tcs\s+ninja|tcs\s+digital|tcs\s+prime|genc|elite\s+nth|"
    r"graduate\s+engineer\s+trainee|sde[\s-]?1|associate\s+software\s+engineer|"
    r"founding\s+engineer|seed[\s-]?funded|early[\s-]?stage|junior|new\s+grad|entry\s+level)\b",
    re.IGNORECASE,
)


def passes_stage1_filter(raw: RawOpportunity) -> Tuple[bool, str]:
    """
    Fast local regex pre-filter (Zero Cost).
    Returns (passed: bool, reason: str).
    """
    title = (raw.title or "").strip()
    combined = f"{title}\n{raw.description or ''}"

    if len(title) < 4:
        return False, "Dropped: empty or invalid title"

    if DROP_TITLE_PATTERN.search(title):
        return False, "Dropped: senior/leadership or non-tech title"

    if DROP_NON_TECH_PATTERN.search(combined):
        return False, "Dropped: non-tech / govt / spam domain"

    if DROP_EXPERIENCE_PATTERN.search(combined):
        return False, "Dropped: requires 1+ years experience"

    if DROP_UNPAID_PATTERN.search(combined):
        return False, "Dropped: unpaid role"

    if not TECH_ROLE_TITLE_PATTERN.search(title):
        return False, "Dropped: title is not a software/tech engineering role"

    if KEEP_PATTERN.search(combined):
        return True, "Matched MCA/fresher/tech-intern/walk-in keywords"

    return False, "Dropped: no fresher/MCA/intern/walk-in signal"
