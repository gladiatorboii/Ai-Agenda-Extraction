
import re

# OCR GARBAGE DETECTION

def detect_ocr_noise(text):

    if not text:
        return 0

    patterns = [

        r'[A-Z]{10,}[a-z]{1,2}',

        r'[^\x00-\x7F]+',

        r'\b[a-z]{1,2}\d+[a-z]{1,2}\b',

        r'[^\w\s]{5,}',
    ]

    score = 0

    for pattern in patterns:

        matches = re.findall(
            pattern,
            text
        )

        score += len(matches)

    return score

# ITEM CONFIDENCE SCORE


def score_item_confidence(item):

    score = 100

    heading = str(
        item.get("heading", "")
    ).strip()

    preamble = str(
        item.get("preamble", "")
    ).strip()

    resolution = str(
        item.get("resolution", "")
    ).strip()

    item_number = str(
        item.get("item_number", "")
    ).strip()


    # Missing heading

    if not heading:
        score -= 40

    elif len(heading.split()) < 3:
        score -= 15


    # Missing item number


    if not re.fullmatch(r'\d+', item_number):
        score -= 30

    # Tiny preamble


    if len(preamble.split()) < 5:
        score -= 10

    # OCR noise
    noise = detect_ocr_noise(
        heading + " " + preamble
    )

    score -= min(noise * 2, 25)

    # Suspicious resolution
    if resolution:

        if (
            "RESOLVED THAT"
            not in resolution.upper()
        ):

            score -= 10

    return max(score, 0)

# LOW CONFIDENCE DETECTION
def is_low_confidence(
    item,
    threshold=70
):

    score = score_item_confidence(item)

    return score < threshold

