import re


def is_toc_chunk(chunk):

    if not chunk:
        return False

    chunk = chunk.strip()

    chunk_upper = chunk.upper()

    # -------------------------------------------------
    # REAL AGENDA CONTENT SIGNALS
    # NEVER classify these as TOC
    # -------------------------------------------------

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
    # REAL TOC DETECTION
    # -------------------------------------------------

    lines = [
        line.strip()
        for line in chunk.splitlines()
        if line.strip()
    ]

    short_agenda_lines = 0

    for line in lines:

        if re.match(
            r'^\d+\.\s+TO\s+',
            line,
            re.I
        ):

            short_agenda_lines += 1

    # Strong TOC signature:
    # many short agenda summary rows
    if (
        short_agenda_lines >= 5
        and len(chunk) < 4000
    ):
        return True

    # -------------------------------------------------
    # Markdown table fragments only
    # -------------------------------------------------

    if (
        chunk.startswith("|")
        and chunk.count("\n") <= 2
    ):
        return True

    return False