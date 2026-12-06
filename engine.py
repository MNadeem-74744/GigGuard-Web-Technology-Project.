"""GigGuard risk engine: scores a job offer using the rules stored in MySQL."""
import re

# Terms a safe deal should state clearly (missing ones lower "deal readiness")
NEEDED_TERMS = [
    (r"\$|usd|pkr|rs\.?\s?\d|payment|budget", "Payment amount"),
    (r"deadline|due|within \d+|by (mon|tue|wed|thu|fri|sat|sun|\d)", "Deadline"),
    (r"scope|deliverable|includes?|requirements", "Scope of work"),
    (r"revision", "Revision limit"),
    (r"milestone|instalment|installment|50%|upfront|advance", "Payment schedule"),
]


def risk_level(score):
    if score >= 60:
        return "High"
    if score >= 30:
        return "Medium"
    return "Low"


def analyze_offer(rules, offer_text, payment_terms):
    """rules = rows from admin_rules (rule_id, rule_name, pattern, weight, explanation)."""
    text = f"{offer_text} {payment_terms}"
    risk = 0
    indicators = []   # saved in risk_indicators
    checklist = ['Search the company name plus "scam" or "reviews"']

    for rule in rules:
        try:
            found = re.search(rule["pattern"], text, re.IGNORECASE)
        except re.error:          # a broken pattern in the table must not crash the app
            continue
        if found:
            risk += rule["weight"]
            indicators.append({"rule_id": rule["rule_id"], "label": rule["rule_name"],
                               "explanation": rule["explanation"], "kind": "risk"})
            if "pay first" in rule["rule_name"].lower():
                checklist.append("Never send money to get a job")

    missing = [name for pattern, name in NEEDED_TERMS if not re.search(pattern, text, re.IGNORECASE)]
    for name in missing:
        indicators.append({"rule_id": None, "label": f"{name} is missing",
                           "explanation": "Agree on this in writing before starting.", "kind": "gap"})
        checklist.append(f"Get {name.lower()} confirmed in writing")

    risk = min(100, risk)

    # What looks reassuring, and what this check cannot know (shown next to the warnings)
    positives = [f"{name} is stated" for pattern, name in NEEDED_TERMS
                 if re.search(pattern, text, re.IGNORECASE)]
    if not any(i["kind"] == "risk" for i in indicators):
        positives.insert(0, "No known scam phrases were found in the text")
    if risk >= 60:      # it would be odd to call a high-risk offer reassuring
        positives = []
    unknowns = ["Whether the client is who they say they are (use the Client check tab)",
                "Whether the client will really pay. No tool can confirm that, so keep proof and use milestones"]
    return {
        "risk": risk,
        "ready": max(0, 100 - 20 * len(missing)),
        "level": risk_level(risk),
        "indicators": indicators,
        "checklist": checklist,
        "positives": positives,
        "unknowns": unknowns,
        "intelligence": offer_intelligence(text),
    }


# =====================================================================
# Offer intelligence: reads the text like a person would and reports
#  - which known scam patterns it matches (and why they matter)
#  - the useful details it can find (amounts, payment methods, contact channels, deadline, links, emails)
#  - a one-sentence summary
# It is rule-based (regular expressions), so the result is always explainable and repeatable.
# =====================================================================
PATTERN_TYPES = [
    ("Advance-fee scam", r"registration fee|security deposit|activation fee|processing fee|training (kit|fee)|pay.{0,20}(upfront|in advance)|advance fee",
     "You are asked to pay before you earn anything."),
    ("Fake cheque or overpayment scam", r"cheque|check deposit|overpay|send back the (difference|extra|balance)|refund the (difference|extra|balance)",
     "A payment is sent that later turns out to be fake, and you are asked to return part of it."),
    ("Off-platform move", r"telegram|whatsapp|outside (the )?platform|off[- ]platform",
     "The chat is moved away from the platform, so you lose its protection and the written record."),
    ("Unpaid work trap", r"unpaid (trial|test|sample)|free (sample|test)|test project|pay after approval",
     "Real work is requested for free, or payment depends on the client's approval."),
    ("Identity or account harvesting", r"passport|cnic|national id|id card|\botp\b|one[- ]time (code|password)|card pin|your password|card number|cvv",
     "Sensitive personal or account details are requested, which a real client does not need to hire you."),
    ("Too-good-to-be-true pay", r"guaranteed|easy money|no experience|\$\s?\d{3,}\s*(per|/|a)\s*(day|hour)",
     "The pay is far above what the work normally earns, which is used as bait."),
]
PAYMENT_WORDS = ["paypal", "bank transfer", "wise", "payoneer", "easypaisa", "jazzcash", "western union",
                 "gift card", "crypto", "bitcoin", "cheque", "cash"]
CHANNEL_WORDS = ["telegram", "whatsapp", "skype", "discord", "signal", "email"]
FREE_MAIL = re.compile(r"gmail|yahoo|hotmail|outlook|proton", re.IGNORECASE)
SHORT_LINK = re.compile(r"bit\.ly|tinyurl|cutt\.ly|rb\.gy|goo\.gl|t\.co/", re.IGNORECASE)


def offer_intelligence(text):
    found = [{"name": name, "why": why} for name, pattern, why in PATTERN_TYPES
             if re.search(pattern, text, re.IGNORECASE)]
    details = []
    amounts = list(dict.fromkeys(a.strip() for a in re.findall(
        r"(?:\$|usd\s?|pkr\s?|rs\.?\s?)\s?\d[\d,]*(?:\.\d+)?", text, re.IGNORECASE)))[:4]
    if amounts:
        details.append(["Amounts mentioned", ", ".join(amounts)])
    methods = [w for w in PAYMENT_WORDS if re.search(r"\b" + re.escape(w) + r"\b", text, re.IGNORECASE)]
    if methods:
        details.append(["Payment methods", ", ".join(methods)])
    channels = [w for w in CHANNEL_WORDS if re.search(r"\b" + re.escape(w) + r"\b", text, re.IGNORECASE)]
    if channels:
        details.append(["Contact channels", ", ".join(channels)])
    deadline = re.search(r"(?:within|in|by)\s+\d+\s+(?:hours?|days?|weeks?)|deadline[^.\n]{0,40}", text, re.IGNORECASE)
    if deadline:
        details.append(["Deadline", deadline.group(0).strip()])
    if re.search(r"urgent|immediately|today only|limited slots|asap|right now", text, re.IGNORECASE):
        details.append(["Pressure words", "The text tries to make you hurry"])
    links = re.findall(r"https?://\S+|www\.\S+|(?:bit\.ly|tinyurl\.com|cutt\.ly|rb\.gy|goo\.gl|t\.co)/\S+", text, re.IGNORECASE)
    if links:
        details.append(["Links", f"{len(links)} found" + (", including a shortened link that hides where it goes" if SHORT_LINK.search(text) else "")])
    emails = [d.rstrip(".") for d in re.findall(r"[\w.+-]+@([\w-]+\.[\w.-]+)", text)]
    if emails:
        details.append(["Email domains", ", ".join(dict.fromkeys(emails)) + (" (a free personal address)" if any(FREE_MAIL.search(d) for d in emails) else "")])

    if found:
        names = ", ".join(p["name"] for p in found)
        summary = f"This text matches {len(found)} known scam pattern{'s' if len(found) > 1 else ''}: {names}."
        if len(found) > 1:
            summary += " Several patterns together make it more serious."
    else:
        summary = "No known scam pattern was found in this text. Keep checking the client yourself."
    return {"summary": summary, "patterns": found, "details": details}


# =====================================================================
# Other tools: contract check, scope creep, payment exposure, client check
# Each function takes the form data (a dict) and returns (response, save_info).
#   response  = what the results panel shows
#   save_info = what is stored in MySQL (None for tools that are only calculators)
# Bad input raises ValueError with a message for the user.
# =====================================================================
def _text(data, key, label, required=True, limit=20000):
    value = str(data.get(key) or "").strip()
    if required and not value:
        raise ValueError(f"{label} is required.")
    if len(value) > limit:
        raise ValueError(f"{label} is too long.")
    return value


def _number(data, key, label, low=0, high=None):
    try:
        number = float(data.get(key))
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a number.")
    if number < low or (high is not None and number > high):
        raise ValueError(f"{label} is out of range.")
    return number


def _flag(label, explanation, cls, tag):
    return {"rule_id": None, "label": label, "explanation": explanation, "cls": cls, "tag": tag}


def _flags_for_page(indicators):
    return [[i["label"], i["explanation"], i["cls"], i["tag"]] for i in indicators]


CONTRACT_TERMS = [
    (r"payment|fee|invoice", "Payment amount and schedule"),
    (r"deadline|deliver(y|able)s? date|timeline", "Deadline"),
    (r"scope|deliverable", "Scope of work"),
    (r"revision", "Revision limit"),
    (r"ownership|intellectual property|copyright", "Ownership of work"),
    (r"terminat|cancel", "Termination terms"),
    (r"dispute|arbitrat|governing law", "Dispute handling"),
]


def check_contract(data):
    text = _text(data, "contract_text", "Contract text")
    missing = [name for pattern, name in CONTRACT_TERMS if not re.search(pattern, text, re.IGNORECASE)]
    risk = min(100, 15 * len(missing))
    indicators = [_flag(f"{n} not found", "Add a clause covering this term.", "warn", "Missing") for n in missing]
    checklist = [f"Ask the client to add: {n}" for n in missing]
    response = {"risk": risk, "flags": _flags_for_page(indicators), "list": checklist}
    save = {"title": "Contract check: " + text[:40], "text": text, "risk": risk, "ready": 100 - risk,
            "indicators": indicators, "checklist": checklist}
    return response, save


def check_scope(data):
    original = _text(data, "original", "Original requirements")
    new_request = _text(data, "new_request", "New request")
    original_words = set(re.findall(r"[a-z]{5,}", original.lower()))
    new_words = re.findall(r"[a-z]{5,}", new_request.lower())
    unique_new = list(dict.fromkeys(new_words))
    extra = [w for w in unique_new if w not in original_words]
    percent = round(len(extra) / len(unique_new) * 100) if unique_new else 0
    cls = "bad" if percent > 40 else "warn" if percent > 20 else "ok"
    flags = []
    if extra:
        flags.append(_flag("New topics: " + ", ".join(extra[:8]),
                           "Ask for a change order or extra payment before doing this work.",
                           cls if cls != "ok" else "warn", "Extra"))
    return {"big": [f"{percent}%", cls], "bigl": "of the new request is not in the original scope",
            "flags": _flags_for_page(flags)}, None


def check_exposure(data):
    total = _number(data, "total", "Project value", low=0.01)
    percent = _number(data, "percent", "Work completed", 0, 100)
    paid = _number(data, "paid", "Amount paid")
    unpaid = max(0, round(total * percent / 100 - paid))
    flags = []
    if unpaid > total * 0.3:
        flags.append(_flag("You are carrying a large unpaid balance",
                           "Pause delivery until the next milestone is paid.", "bad", "High"))
    return {"big": [f"${unpaid:,}", "warn" if unpaid > 0 else "ok"], "bigl": "completed but unpaid",
            "flags": _flags_for_page(flags)}, None


FREE_EMAIL = re.compile(r"gmail|yahoo|hotmail|outlook|proton", re.IGNORECASE)


def check_client(data):
    name = _text(data, "name", "Client name", required=False, limit=200)
    company = _text(data, "company", "Company", required=False, limit=200)
    email = _text(data, "email", "Email", required=False, limit=200).lower()
    website = _text(data, "website", "Website", required=False, limit=300)
    age_raw = str(data.get("age_months") if data.get("age_months") is not None else "").strip()
    age = _number(data, "age_months", "Profile age") if age_raw else None
    if not (name or company or email or website or age is not None):
        raise ValueError("Fill in at least one detail about the client.")
    if email and "@" not in email:
        raise ValueError("Enter a valid email address.")

    risk, indicators = 0, []
    domain = email.split("@")[-1] if email else ""
    if email and FREE_EMAIL.search(domain):
        risk += 25
        indicators.append(_flag("Free email address used", "A company usually has a business email.", "warn", "Check"))
    elif email and company:
        company_key = re.sub(r"\W", "", company.lower())[:5]
        if company_key not in re.sub(r"\W", "", domain):
            risk += 30
            indicators.append(_flag("Email domain does not match the company",
                                    "Verify the person works there.", "bad", "Mismatch"))
    if not website:
        risk += 20
        indicators.append(_flag("No company website",
                                "Look for a LinkedIn page or business registration.", "warn", "Check"))
    if age is not None and age < 2:
        risk += 25
        indicators.append(_flag("Very new client profile", "Prefer clients with a payment history.", "warn", "Check"))

    risk = min(100, risk)
    checklist = []
    if indicators:
        checklist = ["Check the client on the company's official website or LinkedIn",
                     "Keep all messages and payments on the freelance platform"]
    summary = (f"Client: {name or '-'}; Company: {company or '-'}; Email: {email or '-'}; "
               f"Website: {website or '-'}; Profile age (months): {age_raw or '-'}")
    response = {"risk": risk, "flags": _flags_for_page(indicators), "list": checklist}
    save = {"title": "Client check: " + (company or name or email)[:100], "text": summary, "risk": risk,
            "ready": 100 - risk, "indicators": indicators, "checklist": checklist}
    return response, save


TOOL_RUNNERS = {
    "contract": check_contract,
    "scope": check_scope,
    "exposure": check_exposure,
    "client": check_client,
}
