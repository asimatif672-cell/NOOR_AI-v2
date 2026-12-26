ANGRY = ["gussa", "bakwas", "pagal", "chup", "bewakoof", "nikal", "tang", "गुस्सा", "बकवास", "पागल", "चुप", "बेवकूफ", "तंग"]
SAD = ["udaas", "dukh", "rona", "akela", "thak", "pareshan", "उदास", "दुख", "रोना", "अकेला", "थक", "परेशान"]
HAPPY = ["khush", "mast", "shukriya", "zabardast", "badhiya", "खुश", "मस्त", "शुक्रिया", "बढ़िया", "शानदार"]


def detect_user_mood(text, seconds):
    low = text.lower()
    words = max(len(low.split()), 1)
    speed = words / max(seconds, 0.5)
    if any(w in low for w in ANGRY):
        return "gussa"
    if any(w in low for w in SAD):
        return "udaas"
    if any(w in low for w in HAPPY):
        return "khush"
    if speed > 3.5 and words > 5:
        return "josh ya jaldi mein"
    if speed < 1.2 and words > 3:
        return "dheema, shayad thaka ya udaas"
    return "normal"


# mood ke hisaab se awaaz: (pitch, speed)
VOICE_STYLE = {
    "happy": (1.15, 1.05),
    "cute": (1.35, 1.0),
    "angry": (0.9, 1.3),
    "sad": (0.8, 0.75),
}
