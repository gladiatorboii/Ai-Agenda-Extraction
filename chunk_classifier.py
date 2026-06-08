import re


def is_toc_chunk(chunk):

    if not chunk:
        return False

    chunk = chunk.strip()
    chunk_upper = chunk.upper()

    # -------------------------------------------------
    # HARD STOP:
    # If actual agenda item content exists,
    # NEVER treat as TOC
    # -------------------------------------------------

    if re.search(
        r'AGENDA\s*ITEM\s*[-–:]?\s*\d+',
        chunk_upper,
        re.I
    ):
        return False

    agenda_signals = [

        "RESOLVED THAT",
        "THE BOARD IS REQUESTED",
        "PURSUANT TO",
        "THE COMPANY",
        "THE DIRECTORS",
        "EXPLANATORY",
        "FINANCIAL YEAR",
        "AUDIT COMMITTEE",
        "BOARD OF DIRECTORS"

    ]

    for signal in agenda_signals:

        if signal in chunk_upper:
            return False

    # -------------------------------------------------
    # TOC DETECTION
    # -------------------------------------------------

    lines = [

        line.strip()

        for line in chunk.splitlines()

        if line.strip()

    ]

    short_agenda_lines = 0

    for line in lines:

        if re.match(
            r'^\|?\s*\d+\s*[\.\|]\s*',
            line
        ):

            short_agenda_lines += 1

    # Require stronger evidence

    if (

        short_agenda_lines >= 10
        and len(chunk) < 2500
        and "PARTICULARS" in chunk_upper

    ):

        return True

    # tiny markdown table only

    if (

        chunk.startswith("|")
        and chunk.count("\n") <= 2

    ):

        return True

    return False