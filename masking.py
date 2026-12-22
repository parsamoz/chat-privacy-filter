import re

AT = r"(?:@|\s*[\[(]at[\])]\s*)"      # @ or [at] or (at)
DOT = r"(?:\.|\s*[\[(]dot[\])]\s*)"   # . or [dot] or (dot)
EMAIL = re.compile(rf"(?<![\w.+-])[\w.+-]+{AT}[\w-]+(?:{DOT}[\w-]+)+", re.IGNORECASE)
FRENCH_ID = re.compile(r"(?<!\d)[12](?:\s?\d{2}){3}(?:\s?\d{3}){2}\s?\d{2}(?!\d)")
PHONE = re.compile(r"(?<!\d)(?:\+33\s?|0)[1-9](?:[\s.-]?\d{2}){4}(?!\d)")


def mask_personal_data(text):
    counts = {}
    text, counts["email"] = EMAIL.subn("[EMAIL]", text)
    text, counts["id"] = FRENCH_ID.subn("[ID]", text)
    text, counts["phone"] = PHONE.subn("[PHONE]", text)
    return text, counts


if __name__ == "__main__":
    tests = [
        "Write to parsa.test@example.com please",
        "Call me at 06 12 34 56 78 or +33 6 12 34 56 78",
        "My ID number is 1 85 05 78 006 084 36",
        "The resistor is 4700 ohms and the capacitor is 10 nF",
        "My number is zero six, 12 34 56 78",
        # Extra test 1: should be masked (no spaces, two items together)
        "Contact Marie: +33612345678 or marie.dupont@example.fr",
        # Extra test 2: tries to fool the regex
        "My email is parsa [at] example [dot] com",
        # Normal messages: should NOT change
        "Meet me at example.com",
        "Explain the (dot) product of two vectors",
    ]
    for message in tests:
        masked, counts = mask_personal_data(message)
        print(masked, counts)
