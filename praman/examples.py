"""Real answers to a few questions, made when the site is built, so it never opens empty."""

QUESTIONS = [
    "Who designed the Eiffel Tower?",
    "What does photosynthesis need besides water and light?",
    "नॉर्मन लोग फ्रांस में कब आए?",
    "Who won the 2026 football World Cup?",
    "Which gas makes up most of the air we breathe?",
    "वारसॉ में कितने लोग रहते हैं?",
]


def answer_all(praman, describe) -> list[dict]:
    return [{"question": q, **describe(praman.ask(q))} for q in QUESTIONS]
