import re
from ocr_table_fix import fix_ocr_table_rows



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
    r'''
    (
        (?:^|\n)\s*
        (?:\#{1,6}\s*)?
        (?:
            (?:[A-Z0-9][A-Z0-9 &]*\s+)?  # optional company-name prefix (e.g. CARTRADE TECH)
            BOARD\s+MEETING\s+AGENDA\s+NO\.?\s*[:\-]?\s*\d+
            |
            AGENDA\s+ITEM
            \s*
            (?:NO\.?)?
            \s*
            [-–:]?
            \s*
            \d+
            |
            ITEM\s*NO\.?\s*\d+
        )
    )
    ''',
    re.I | re.X | re.M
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

def is_inside_table(match, text):
    """Return True if the match keyword (not its leading newline) falls on a table row."""
    # STRUCTURED_PATTERN starts with (?:^|\n)\s* so match.start() may point to the \n
    # *before* the actual keyword. We must skip leading whitespace/newlines to find
    # the real line the keyword is on.
    keyword_start = match.start()
    while keyword_start < len(text) and text[keyword_start] in ('\n', '\r', ' ', '\t'):
        keyword_start += 1
    line_start = text.rfind('\n', 0, keyword_start) + 1
    line_end = text.find('\n', keyword_start)
    if line_end == -1:
        line_end = len(text)
    line = text[line_start:line_end]
    return line.strip().startswith('|')


def split_by_pattern(text, pattern):

    matches = list(pattern.finditer(text))

    if not matches:
        return []

    # Filter out matches that are inside markdown table rows (TOC tables)
    matches = [m for m in matches if not is_inside_table(m, text)]

    if not matches:
        return []

    chunks = []

    # ── Universal pre-chunk capture ──
    # Anything before the first pattern match may itself be Item 1 (or
    # contain it) — especially when the document starts directly with a
    # heading rather than a labelled "AGENDA ITEM 1 / ITEM NO. 1" marker.
    # We use a broad set of item-1 anchors so we don't miss any format:
    #   • AGENDA ITEM [-:] 1        (structured PDFs)
    #   • ITEM NO. 1 / ITEM 1       (generic PDFs)
    #   • Sr. No. 1 / 1.            (table-style agendas)
    #   • plain leading content      (fallback: any non-trivial pre-text)
    pre_text = text[:matches[0].start()]

    _item1_pat = (
        'AGENDA\\s+ITEM\\s*[-–:]?\\s*1\\b'
        '|ITEM\\s+NO\\.?\\s*1\\b'
        '|(?m:^\\s*1[.)]\\s+TO\\b)'
    )
    ITEM1_ANCHORS = re.compile('(?:(?:#+\\s*)?(?:' + _item1_pat + '))', re.I | re.M)

    # Find first anchor NOT inside a markdown table row
    anchor = None
    for m in ITEM1_ANCHORS.finditer(pre_text):
        if not is_inside_table(m, pre_text):
            anchor = m
            break

    if anchor:
        item1_chunk = pre_text[anchor.start():].strip()
        if item1_chunk:
            chunks.append(item1_chunk)
            print("CHUNK PREVIEW (item 1 recovered via anchor):", item1_chunk[:250])
            print("----------------")
    elif pre_text.strip():
        # Fallback: leading content with a TO ... or ALL-CAPS heading line
        leading = pre_text.strip()
        if re.search(
            r'(?m)^(?:TO\s+[A-Z]|[A-Z][A-Z\s,]{10,}$)',
            leading
        ):
            chunks.append(leading)
            print("CHUNK PREVIEW (item 1 recovered via leading content):", leading[:250])
            print("----------------")
    # ── End universal pre-chunk capture ──

    for i, match in enumerate(matches):

        start = match.start()

        end = (
            matches[i + 1].start()
            if i + 1 < len(matches)
            else len(text)
        )

        candidate = text[start:end]

        chunk = candidate.strip()

        if len(chunk.strip()) < 10:
            continue

        chunks.append(chunk)
        print(
            "CHUNK PREVIEW:",
            chunk[:250]
        )
        print("----------------")
        
    return chunks

def split_multi_item_chunks(chunks):
    result = []
    for chunk in chunks:
        splits = list(re.finditer(
            r'(?:^|\n)\s*(?:#{1,6}\s*)?AGENDA\s+ITEM\s*[-–:]?\s*\d+',
            chunk,
            re.I | re.M
        ))
        if len(splits) <= 1:
            result.append(chunk)
        else:
            for i, match in enumerate(splits):
                start = match.start()
                end = splits[i+1].start() if i+1 < len(splits) else len(chunk)
                sub = chunk[start:end].strip()
                if sub:
                    result.append(sub)
    return result


# =========================================================
# MAIN ENTRY
# =========================================================

def chunk_by_agenda(text):

    if not text:
        return []

    # Fix broken table rows from OCR before splitting into chunks.
    # Must run here so every chunk the LLM receives has clean tables.
    text = fix_ocr_table_rows(text)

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

        chunks = [

            text[i:i+8000]

            for i in range(
                0,
                len(text),
                8000
            )

        ]

    filtered = []

    for chunk in chunks:

        stripped = chunk.strip()

        if re.fullmatch(
            r'^(?:\[\[TABLE_\d+\]\]\s*)+$',
            stripped
        ):

            continue

        filtered.append(
            chunk
        )

    chunks = filtered
    chunks = split_multi_item_chunks(chunks)

    print(
        f"✅ Chunks detected: {len(chunks)}"
    )
    print("\n===== CHUNK DEBUG =====")

    for i, c in enumerate(chunks[:20]):

        items = re.findall(
            r'AGENDA\s+ITEM\s*[-–:]?\s*(\d+)',
            c,
            flags=re.I
        )

        print(
            f"CHUNK {i+1}:",
            items[:10]
        )

    import os
    os.makedirs(
        "logs",
        exist_ok=True
    )

    with open(

        "logs/chunks.txt",

        "w",

        encoding="utf-8"

    ) as f:

        for chunk in chunks:

            f.write(
                "\n=====CHUNK=====\n"
            )

            f.write(chunk)

    return chunks