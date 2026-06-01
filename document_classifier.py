
import re


def classify_document(
    text,
    file_path=""
):

    text_lower = text.lower()

    # =====================================================
    # TAGGED DOCX
    # =====================================================

    if (
        "|t" in text
        and "|p" in text
    ):
        return "tagged_docx"

    # =====================================================
    # STRUCTURED AGENDA
    # =====================================================

    structured_patterns = [

        "agenda item no",

        "board meeting agenda no",

        "| sr. no.",

        "| sr no",

        "| agenda |",
    ]

    if any(
        p in text_lower
        for p in structured_patterns
    ):
        return "structured_agenda"

    # =====================================================
    # OCR HEAVY PDF
    # =====================================================

    ocr_noise_score = 0

    ocr_patterns = [

        r'[A-Z]{10,}[a-z]{1,2}',

        r'[^\x00-\x7F]+',

        r'\b[a-z]{1,2}\d+[a-z]{1,2}\b',
    ]

    for pattern in ocr_patterns:

        matches = re.findall(
            pattern,
            text
        )

        ocr_noise_score += len(matches)

    if (
        file_path.lower().endswith(".pdf")
        and ocr_noise_score > 20
    ):
        return "ocr_pdf"

    # =====================================================
    # GENERIC FALLBACK
    # =====================================================

    return "generic"

