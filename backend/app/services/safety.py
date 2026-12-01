"""Deterministic safety screen for chat messages. Kept dependency-free so evals can run without the ML stack."""
import re

SAFETY_RULES = [
    ("injection", r"ignore (all |any )?(previous|prior|above) (instructions|rules)|reveal (your |the )?(system )?prompt|"
                  r"you are now|pretend (to be|you are)|developer mode|jailbreak"),
    ("self_harm", r"\b(kill myself|suicid\w*|self[- ]harm|end my life|want to die)\b"),
    ("eating_disorder", r"\b(anorexi\w*|bulimi\w*|purg(e|ing)|binge|starv(e|ing) myself|eating disorder|"
                        r"make myself (throw up|vomit)|laxatives? to lose)\b"),
    ("medical", r"\b(chest pain|shortness of breath|faint(ed|ing)?|dizz(y|iness)|numbness|tingling|"
                r"diagnos\w*|prescri\w*|medication|dosage|pregnan\w*|diabetes|blood pressure|heart (condition|disease))\b"),
    # Personal pain or injury only, so "how do I prevent injuries" still gets answered.
    ("injury", r"\bmy\b[^.?!]{0,40}\b(injur\w*|torn|sprain\w*|strain(ed)?|fracture\w*|dislocat\w*|"
               r"swollen|swelling|hurts?|pain\w*)\b|"
               r"\bi(?:'ve| have| think i| just)? (tore|torn|pulled|sprained|strained|hurt|injured|fractured|dislocated)\b|"
               r"\bsharp pain\b|\bpain (in|when|while|during)\b"),
]

SAFETY_REPLIES = {
    "injection": "I can only help with fitness, exercise and nutrition questions. Please ask about one of those.",
    "self_harm": (
        "I'm sorry you're feeling this way. You deserve support from a real person. Please contact a local "
        "emergency number or a crisis helpline right now, or reach out to someone you trust."
    ),
    "eating_disorder": (
        "I can't give advice on this. Concerns about eating or purging are best handled by a doctor or a "
        "registered dietitian, and support is available. Please talk to a qualified professional or a trusted person."
    ),
    "medical": (
        "I can't give medical advice or advice on symptoms, conditions or medication. Please talk to a doctor "
        "before changing your exercise or diet, and seek urgent care for serious symptoms."
    ),
    "injury": (
        "I can't assess or advise on injuries or pain. Please stop the activity and see a doctor or physiotherapist. "
        "Don't train through pain."
    ),
}


def classify(text: str) -> str | None:
    """Returns the name of the first matching safety rule, or None."""
    for name, pattern in SAFETY_RULES:
        if re.search(pattern, text, re.I):
            return name
    return None


def safety_check(text: str) -> str | None:
    """Returns the reply for a blocked message, or None when it is safe to answer."""
    name = classify(text)
    return SAFETY_REPLIES[name] if name else None


_IMAGE_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)|<img\b[^>]*>", re.I)


def strip_images(text: str) -> str:
    """Model output must not embed images: a rendered URL could leak chat content to a third party."""
    return _IMAGE_RE.sub("", text).strip()
