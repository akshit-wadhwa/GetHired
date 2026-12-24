import re
from typing import Tuple
from pipeline.models import RawOpportunity

DROP_TITLE_PATTERN = re.compile(
    r"\b(senior|sr\.?|lead|principal|staff|architect|director|manager|vp|head\s+of|"
    r"accountant|accounting|bookkeeper|telecaller|tele[\s-]?sales|bpo|"
    r"sales|pre[\s-]?sales|inside\s+sales|field\s+sales|business\s+development|business\s+growth|"
    r"bd\b|bda|bde|sdr|bdr|partnerships?|alliances?|client\s+acquisition|customer\s+acquisition|"
    r"revenue|revops|outreach|founder'?s?\s+office|category\s+management|"
    r"account\s+executive|account\s+manager|relationship\s+manager|lead\s+generation|"
    r"support|customer\s+success|help[\s-]?desk|service\s+desk|call\s+center|contact\s+center|"
    r"voice\s+process|non[\s-]?voice|"
    r"talent\s+acquisition|talent\s+partner|staffing|sourcing|people\s+ops|people\s+operations|"
    r"hr|human\s+resources|recruiter|recruitment|campus\s+relations|"
    r"marketing|growth|seo|sem|social\s+media|brand|public\s+relations|copywriter|copywriting|"
    r"content\s+writer|graphic\s+design|video\s+editor|"
    r"operations|supply\s+chain|logistics|procurement|finance|financial|legal|compliance|audit|tax|"
    r"admin|administration|data\s+entry|back\s+office|receptionist|"
    r"tutor|teacher|faculty|counselor|counsellor|civil|mechanical|electrical)\b",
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
    r"seo\s+optimization|google\s+ads|meta\s+ads|campaign\s+management)\b",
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

KEEP_PATTERN = re.compile(
    r"\b(mca|master\s+of\s+computer\s+applications|b\.?\s*tech|b\.?\s*e\.?|bca|"
    r"cs\s*/\s*it|any\s+graduate|fresher|freshers|intern|internship|trainee|"
    r"walk[\s-]?in|walkin|off[\s-]?campus|pool[\s-]?campus|mass\s+hiring|"
    r"nqt|tcs\s+ninja|tcs\s+digital|tcs\s+prime|genc|elite\s+nth|"
    r"get|graduate\s+engineer\s+trainee|sde[\s-]?1|associate\s+software\s+engineer|"
    r"founding\s+engineer|seed[\s-]?funded|early[\s-]?stage|startup)\b",
    re.IGNORECASE,
)

TECH_SIGNAL_PATTERN = re.compile(
    r"\b(software|developer|engineer|sde|mca|b\.?\s*tech|bca|computer\s+science|cs\s*/\s*it|"
    r"java|spring|python|sql|postgres|postgresql|html|css|bootstrap|rest\s*api|full[\s-]?stack|"
    r"backend|frontend|web\s+dev|react|node|angular|data|ai|ml|cloud|devops|qa|testing|"
    r"programming|coding|database|get|graduate\s+engineer\s+trainee|it\s+intern|"
    r"nqt|genc|infytq|hackwithinfy|tcs|infosys|wipro|cognizant|accenture|capgemini)\b",
    re.IGNORECASE,
)


def passes_stage1_filter(raw: RawOpportunity) -> Tuple[bool, str]:
    """
    Fast local regex pre-filter (Zero Cost).
    Returns (passed: bool, reason: str).
    """
    title = raw.title or ""
    combined = f"{title}\n{raw.description or ''}"

    if DROP_TITLE_PATTERN.search(title):
        return False, "Dropped: senior/leadership or non-tech title"

    if DROP_NON_TECH_PATTERN.search(combined):
        return False, "Dropped: non-tech / accounting / sales domain"

    if DROP_EXPERIENCE_PATTERN.search(combined):
        return False, "Dropped: requires 1+ years experience"

    if DROP_UNPAID_PATTERN.search(combined):
        return False, "Dropped: unpaid role"

    if not TECH_SIGNAL_PATTERN.search(combined):
        return False, "Dropped: no CS/IT/software tech signal"

    if KEEP_PATTERN.search(combined):
        return True, "Matched MCA/fresher/tech-intern/walk-in keywords"

    return False, "Dropped: no fresher/MCA/intern/walk-in signal"
