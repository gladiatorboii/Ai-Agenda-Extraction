import re

def select_prompt_version(
    chunk,
    previous_version=None
):

    text = chunk.lower()

    score = {
        "v1": 0,
        "v2": 0,
        "v3": 0,
        "v4": 0
    }

    # ------------------------
    # V1 signals
    # ------------------------

    placeholder_count = chunk.count("{{")

    if placeholder_count >= 2:

        score["v1"] += 20

    elif placeholder_count == 1:

        score["v1"] += 10
        if "additional director" in text:
            score["v1"] += 4

    # ------------------------
    # V2 signals
    # ------------------------

    if "sebi" in text:
        score["v2"] += 6

    if "agenda for noting" in text:
        score["v2"] += 8

    if chunk.count("|") > 20:
        score["v2"] += 4

    # ------------------------
    # V3 signals
    # ------------------------

    if "board meeting agenda no" in text:
        score["v3"] += 10

    if "attachment page no" in text:
        score["v3"] += 4

    # ------------------------
    # V4 signals
    # ------------------------

    if "agenda item no" in text:
        score["v4"] += 10

    if "presenter" in text:
        score["v4"] += 4

    # ------------------------
    # Continuation logic
    # ------------------------

    weak_chunk = (

        len(chunk.split()) < 120

        or

        text.startswith(
            "resolved further that"
        )

        or

        text.startswith(
            "the board is requested"
        )
    )

    if weak_chunk and previous_version:

        return previous_version

    selected = max(
        score,
        key=score.get
    )

    if max(score.values()) == 0:

        return previous_version or "v2"

    return selected