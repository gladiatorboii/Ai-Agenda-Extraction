import re



# DOCUMENT TYPE DETECTION


def detect_chunking_strategy(text):

    text_lower = text.lower()

    # Tagged DOCX
    if "|t" in text and "|p" in text:
        return "tagged_docx"

    # Structured agenda PDFs
    if (

        "agenda item" in text_lower

        or

        "board meeting agenda" in text_lower

    ):
        return "structured"

    # OCR / numbered agenda fallback
    return "generic"


# =========================================================
# CHUNK PATTERNS
# =========================================================

STRUCTURED_PATTERN = re.compile(
    r"""
    (
        BOARD\s+MEETING\s+AGENDA\s+NO\.?\s*[:\-]?\s*\d+
        |
        AGENDA\s*ITEM\s*
        (?:NO\.?)?
        \s*[-–:]?\s*
        \d+
        |
        ITEM\s*NO\.?\s*\d+
    )
    """,
    re.I | re.X
)


GENERIC_PATTERN = re.compile(
    r"""
    (
        ITEM\s*NO\.?\s*\d+
        |
        AGENDA\s*ITEM\s*NO\.?\s*\d+
        |
        ^\s*\d+\.\s+TO\b
    )
    """,
    re.I | re.X | re.M
)


# =========================================================
# CORE CHUNKER
# =========================================================

def split_by_pattern(text, pattern):

    matches = list(pattern.finditer(text))

    if not matches:
        return []

    chunks = []

    for i, match in enumerate(matches):

        start = match.start()

        end = (
            matches[i + 1].start()
            if i + 1 < len(matches)
            else len(text)
        )

        chunk = text[start:end].strip()

        chunk = text[start:end].strip()

        if len(chunk) < 40:
            continue

        chunks.append(chunk)
        
    return chunks


# =========================================================
# MAIN ENTRY
# =========================================================

def chunk_by_agenda(text):

    if not text:
        return []

    strategy = detect_chunking_strategy(text)

    print(f"[Chunking Strategy] {strategy}")

    if strategy == "tagged_docx":

        chunks = split_by_pattern(
            text,
            STRUCTURED_PATTERN
        )

    elif strategy == "structured":

        chunks = split_by_pattern(
            text,
            STRUCTURED_PATTERN
        )

    else:

        chunks = split_by_pattern(
            text,
            GENERIC_PATTERN
        )

    if not chunks:

        print("⚠️ No chunks detected — fallback mode")

        return [text[:15000]]

    print(f"✅ Chunks detected: {len(chunks)}")

    return chunks

