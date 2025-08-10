import re
from typing import List, Optional
from .models import ParsedTrip, StopRequest


def parse_prompt_rule_based(prompt: str) -> ParsedTrip:
    text = prompt.strip().replace("\n", " ")

    date_match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
    date = date_match.group(1) if date_match else None

    time_match = re.search(r"\b(\d{1,2}:\d{2})\b", text)
    if not time_match and re.search(r"\bnoon\b", text, re.IGNORECASE):
        arrival_by_time = "12:00"
    else:
        arrival_by_time = time_match.group(1) if time_match else None

    budget_candidates = []
    patterns = [
        r"(?:no more than|at most|less than|under)\s*\$?(\d+)",
        r"(?:do(?:\s+not|n't)\s+want\s+to\s+spend\s+more\s+than)\s*\$?(\d+)",
        r"spend(?:ing)?\s+up\s+to\s*\$?(\d+)",
    ]
    for pat in patterns:
        for m in re.finditer(pat, text, flags=re.IGNORECASE):
            try:
                budget_candidates.append(int(m.group(1)))
            except ValueError:
                pass
    budget_val: Optional[float] = float(budget_candidates[-1]) if budget_candidates else None

    rating_candidates: List[float] = []
    rating_patterns = [
        r"(?:at\s+least|minimum|min\.?)\s*(\d(?:\.\d)?)\s*(?:stars?|rating)",
        r"(\d(?:\.\d)?)\s*(?:\+|\s*or\s*more)\s*stars?",
        r"rating\s*(?:>=|at\s+least)\s*(\d(?:\.\d)?)",
    ]
    for pat in rating_patterns:
        for m in re.finditer(pat, text, flags=re.IGNORECASE):
            try:
                rating_candidates.append(float(m.group(1)))
            except ValueError:
                pass
    rating_min: Optional[float] = rating_candidates[-1] if rating_candidates else None

    cats: List[str] = []
    if re.search(r"\bbreakfast\b", text, re.IGNORECASE):
        cats.append("breakfast")
    if re.search(r"\blunch\b", text, re.IGNORECASE):
        cats.append("lunch")
    if re.search(r"\bdinner\b", text, re.IGNORECASE):
        cats.append("dinner")
    if re.search(r"\bcoffee\b", text, re.IGNORECASE):
        cats.append("coffee")

    stops = [StopRequest(category=c, budget_max=budget_val, rating_min=rating_min) for c in cats] or [StopRequest(category="poi", budget_max=budget_val, rating_min=rating_min)]

    origin_text = ""
    destination_text = ""

    start_matches = re.findall(r"starting\s+(?:at|in)\s+([^\.]+)", text, re.IGNORECASE)
    live_matches = re.findall(r"living\s+at\s+([^\.]+)", text, re.IGNORECASE)
    from_matches = re.findall(r"from\s+([^\.]+)", text, re.IGNORECASE)
    if start_matches:
        origin_text = start_matches[0].strip()
    elif live_matches:
        origin_text = live_matches[0].strip()
    elif from_matches:
        origin_text = from_matches[0].strip()

    dest_candidates = re.findall(r"(?:travel(?:ing)?|heading|going)\s+to\s+([^\.]+)", text, re.IGNORECASE)
    if dest_candidates:
        destination_text = dest_candidates[-1].strip()
        destination_text = re.split(r"\s+on\s+\d{4}-\d{2}-\d{2}\b", destination_text)[0].strip()
        destination_text = re.split(r"\s+by\s+\b(?:noon|\d{1,2}:\d{2})\b", destination_text, flags=re.IGNORECASE)[0].strip()

    origin_text = origin_text or "777 University Avenue, Madison, WI"
    destination_text = destination_text or "Verona, Wisconsin"

    return ParsedTrip(
        origin_text=origin_text,
        destination_text=destination_text,
        date=date,
        arrival_by_time=arrival_by_time,
        detour_limit_minutes=None,
        stops=stops,
    )
