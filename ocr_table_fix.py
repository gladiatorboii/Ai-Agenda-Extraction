"""
ocr_table_fix.py

A single pre-processing step to fix broken markdown table rows
produced by Mistral OCR (or any PDF-to-markdown OCR).

The OCR splits one logical table row across two physical lines
when a cell's content was visually wrapped in the PDF:

    BROKEN (what OCR produces):
        | 1. | Prior intimation | Regulation 29 | 01/02/2024
        Both SE | Yes  |

    FIXED (what we need):
        | 1. | Prior intimation | Regulation 29 | 01/02/2024 Both SE | Yes  |

Call `fix_ocr_table_rows(text)` on the raw OCR string (or the
text_after_placeholders string) before chunking.
"""

import re


# ---------------------------------------------------------------------------
# CORE FIX
# ---------------------------------------------------------------------------

def fix_ocr_table_rows(text: str) -> str:
    """
    Join table rows that were split across two physical lines by OCR.

    Detection pattern:
      Line A: starts with |  AND  does NOT end with |
      Line B: does NOT start with |  AND  ends with |

    These two lines belong to one markdown table row and are joined
    with a single space.

    Also removes duplicate | --- | separator lines that appear at
    PDF page boundaries (a new separator is inserted whenever the
    table continues on the next page).
    """
    lines = text.splitlines(keepends=True)
    result = []
    i = 0

    while i < len(lines):
        raw = lines[i]
        stripped = raw.rstrip('\r\n').rstrip()

        # ── Detect Line A ──────────────────────────────────────────────
        is_line_a = (
            stripped.startswith("|")
            and not stripped.endswith("|")
        )

        if is_line_a and i + 1 < len(lines):
            next_raw = lines[i + 1]
            next_stripped = next_raw.rstrip('\r\n').rstrip()

            # ── Detect Line B ───────────────────────────────────────────
            is_line_b = (
                next_stripped                          # non-empty
                and not next_stripped.startswith("|") # no leading pipe
                and next_stripped.endswith("|")        # has closing pipe
            )

            if is_line_b:
                # Preserve the line ending from line B
                eol = '\n' if next_raw.endswith('\n') else ''
                joined = stripped + " " + next_stripped + eol
                result.append(joined)
                i += 2
                continue

        result.append(raw)
        i += 1

    joined_text = "".join(result)

    # ── Remove duplicate separator lines ──────────────────────────────
    # A separator line looks like:  | --- | --- | --- |
    # They appear twice when a table spans a page break.
    joined_text = _remove_duplicate_separators(joined_text)

    return joined_text


def _remove_duplicate_separators(text: str) -> str:
    """
    Remove consecutive duplicate | --- | ... | separator lines.
    Keeps the first occurrence, drops subsequent identical separators.
    """
    separator_re = re.compile(r'^[\|\s\-:]+$')
    lines = text.splitlines(keepends=True)
    result = []
    prev_was_sep = False

    for line in lines:
        stripped = line.strip()
        is_sep = bool(stripped) and bool(separator_re.match(stripped))

        if is_sep and prev_was_sep:
            # Duplicate separator → drop it
            continue

        result.append(line)
        prev_was_sep = is_sep

    return "".join(result)


# ---------------------------------------------------------------------------
# QUICK SELF-TEST
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    sample = """\
|  Sr. No. | Name | Regulation | Date | Posted |
| --- | --- | --- | --- | --- |
|  1. | Prior intimation of Board Meeting | Regulation 29 | 01/02/2024
Both SE | Yes  |
|  2. | Outcome of Board Meeting | Regulation 30 and 33 | 08/02/2024
Both SE | Yes  |
| --- | --- | --- | --- | --- |
|  3. | Newspaper | Regulation 30 | 14/02/2024
Both SE | Yes  |
|  19. | Initial Disclosure | SEBI/HO/DDHS/CIR/P/2018/144 | 12/04/2024- Stock Exchange Intimation to both exchanges.
Email submission to NSE - 30/04/2024 | NA  |
"""
    fixed = fix_ocr_table_rows(sample)
    print(fixed)
