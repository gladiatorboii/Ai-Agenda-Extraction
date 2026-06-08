import re


# ---------------------------------------------------------
# CELL CLEANING
# ---------------------------------------------------------

# Patterns that appear as visual sub-rows in the PDF but
# get merged into cell text by the markdown extractor.
# These should be normalised, not treated as separate data.
_EXCHANGE_SUFFIX_RE = re.compile(
    r'\n(Both\s+SE|Both|NSE|BSE)',
    re.IGNORECASE
)

# Matches cells that look like a date optionally followed
# by exchange labels, e.g. "01/02/2024\nBoth SE"
_DATE_CELL_RE = re.compile(
    r'(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})',
)


def clean_cell(cell: str) -> str:
    """
    Normalise a single table cell value.

    - Collapse exchange-label sub-rows into the date cell:
        "01/02/2024\\nBoth SE"  →  "01/02/2024 (Both SE)"
    - Strip leading/trailing whitespace.
    """
    cell = cell.strip()

    # Replace newline + exchange label with inline form
    cell = _EXCHANGE_SUFFIX_RE.sub(
        lambda m: f' ({m.group(1).strip()})',
        cell
    )

    return cell


def clean_row(row: list) -> list:
    return [clean_cell(str(c)) for c in row]


# ---------------------------------------------------------
# CONTINUATION ROW DETECTION
# ---------------------------------------------------------

# A row is a *new* data row if its first non-empty cell
# looks like a serial number or is empty (meaning the
# row is truly a continuation / sub-row).
_SERIAL_RE = re.compile(r'^\d+[\.\)]?$')

# These first-cell values are known continuation markers
# produced by the PDF-to-markdown step.
_CONTINUATION_FIRST_CELLS = {
    "both se", "both", "nse", "bse",
    "email submission to nse", "required to be updated only to nse as per their email",
    "stock exchange intimation to both exchanges.",
}


def _is_continuation(first_cell: str, pending) -> bool:
    """
    Return True when the current row is a continuation of
    the previous row (pending), not an independent data row.

    Rules:
      1. There must be a pending row.
      2. The first cell must be non-empty.
      3. The first cell must NOT look like a serial number.
      4. OR the first cell is a known continuation label.
    """
    if pending is None:
        return False

    fc = first_cell.strip().lower()

    if not fc:
        # Empty first cell → always a continuation
        return True

    if fc in _CONTINUATION_FIRST_CELLS:
        return True

    if _SERIAL_RE.match(fc):
        # Starts with a number → new row
        return False

    # Non-numeric, non-empty, unknown label → continuation
    return True


# ---------------------------------------------------------
# ROW NORMALISATION
# ---------------------------------------------------------

def normalize_rows(table: dict) -> dict:
    """
    Repair a table whose rows may have:
      - Wrong column count (too few or too many)
      - Continuation sub-rows from PDF page splits
      - Multi-line cell content from the markdown extractor
    """
    headers = table.get("headers", [])
    expected_cols = len(headers)

    if expected_cols == 0:
        return table

    repaired_rows = []
    pending = None

    for raw_row in table.get("rows", []):

        row = clean_row(raw_row)

        # ── Trim or pad to expected column count ──────────
        if len(row) > expected_cols:
            row = row[:expected_cols]

        while len(row) < expected_cols:
            row.append("")

        # ── Decide: new row or continuation? ──────────────
        first_cell = row[0].strip()

        if _is_continuation(first_cell, pending):
            # Merge non-empty cells into the pending row
            for i in range(expected_cols):
                if row[i]:
                    sep = "\n" if pending[i] else ""
                    pending[i] = pending[i].rstrip() + sep + row[i]
        else:
            # Flush previous pending row and start a new one
            if pending is not None:
                repaired_rows.append(pending)
            pending = row

    # Flush the last pending row
    if pending is not None:
        repaired_rows.append(pending)

    table["rows"] = repaired_rows
    return table


# ---------------------------------------------------------
# MARKDOWN TABLE PARSING
# ---------------------------------------------------------

def _is_separator_line(line: str) -> bool:
    """True for lines like | --- | --- | --- |"""
    stripped = line.strip()
    if not stripped.startswith("|"):
        return False
    return bool(re.match(r'^[\|\s\-:]+$', stripped))


def _join_broken_rows(lines: list[str]) -> list[str]:
    """
    The PDF-to-markdown step sometimes breaks a single table
    row across two physical lines when the content was
    visually split in the PDF (e.g. a date on one line,
    "Both SE" on the next).

    Pattern:
        Line A:  "| 1. | Name | Reg 29 | 01/02/2024"  ← no closing |
        Line B:  "Both SE | Yes |"                     ← no leading |

    We detect Line A by: starts with | but does NOT end with |
    We detect Line B by: does NOT start with | but ends with |
    and join them as one row.
    """
    joined = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Incomplete row: starts with | but doesn't end with |
        if (
            stripped.startswith("|")
            and not stripped.endswith("|")
            and i + 1 < len(lines)
        ):
            next_stripped = lines[i + 1].strip()
            # Continuation: doesn't start with | but ends with |
            if not next_stripped.startswith("|") and next_stripped.endswith("|"):
                joined.append(stripped + " " + next_stripped)
                i += 2
                continue

        joined.append(line)
        i += 1

    return joined


def parse_markdown_table(md_text: str) -> dict | None:
    """
    Parse a markdown table string into a dict with keys:
      headers: list[str]
      rows:    list[list[str]]

    Handles:
      - Rows split across two physical lines (PDF page-break artefact)
      - Duplicate separator rows from chunk re-stitching
      - Multi-line cells
    """
    lines = md_text.splitlines()

    # First pass: join broken rows
    lines = _join_broken_rows(lines)

    headers = []
    rows = []
    header_found = False
    prev_was_separator = False

    for line in lines:
        if not line.strip().startswith("|"):
            continue

        if _is_separator_line(line):
            if prev_was_separator:
                # Duplicate separator → skip (page-break artefact)
                continue
            prev_was_separator = True
            if not header_found and headers:
                header_found = True
            continue

        prev_was_separator = False

        # Parse cells
        cells = [c.strip() for c in line.strip().strip("|").split("|")]

        if not header_found:
            headers = cells
        else:
            rows.append(cells)

    if not headers:
        return None

    return {"headers": headers, "rows": rows}


# ---------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------

def reconstruct_tables(table_mapping: dict) -> dict:
    """
    Reconstruct and repair all tables in table_mapping.
    Each value must be a dict with 'headers' and 'rows'.
    """
    repaired = {}

    for key, table in table_mapping.items():
        repaired[key] = normalize_rows(table)

    return repaired


def reconstruct_markdown_tables(md_text: str) -> str:
    """
    Find all markdown tables in *md_text*, parse + repair
    each one, and return the text with corrected tables.

    This is the entry point when you have raw markdown from
    the LLM/OCR step and want to fix table alignment before
    further processing.

    Handles the case where a table row is split across two
    physical lines (common PDF-to-markdown artefact):
        Line A: "| 1. | Name | Reg 29 | 01/02/2024"   ← no closing |
        Line B: "Both SE | Yes |"                      ← no leading |
    """
    # ── Step 1: join broken rows across the whole text ────
    md_text = _pre_join_broken_rows(md_text)

    # ── Step 2: find and repair each table block ──────────
    table_block_re = re.compile(
        r'((?:[ \t]*\|[^\n]*\n?)+)',
        re.MULTILINE
    )

    def replace_table(match):
        block = match.group(1)
        parsed = parse_markdown_table(block)
        if parsed is None:
            return block
        repaired = normalize_rows(parsed)
        return _render_markdown_table(repaired)

    return table_block_re.sub(replace_table, md_text)


def _pre_join_broken_rows(text: str) -> str:
    """
    Pre-process raw markdown text to join table rows that
    were split across two physical lines by the PDF extractor.

    Pattern detected:
        A:  "| 1. | col2 | col3 | 01/02/2024"   starts with |, no closing |
        B:  "Both SE | Yes |"                    no leading |, ends with |

    After joining:
        "| 1. | col2 | col3 | 01/02/2024 Both SE | Yes |"
    """
    lines = text.splitlines(keepends=True)
    result = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.rstrip('\n').strip()

        if (
            stripped.startswith("|")
            and not stripped.endswith("|")
            and i + 1 < len(lines)
        ):
            next_line = lines[i + 1]
            next_stripped = next_line.rstrip('\n').strip()

            # Continuation: doesn't start with |, ends with |, not empty
            if (
                next_stripped
                and not next_stripped.startswith("|")
                and next_stripped.endswith("|")
            ):
                # Join: preserve trailing newline from next line
                eol = '\n' if lines[i + 1].endswith('\n') else ''
                joined = stripped + " " + next_stripped + eol
                result.append(joined)
                i += 2
                continue

        result.append(line)
        i += 1

    return "".join(result)


def _render_markdown_table(table: dict) -> str:
    """Render a repaired table dict back to markdown."""
    headers = table.get("headers", [])
    rows = table.get("rows", [])

    if not headers:
        return ""

    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(col_widths):
                # Use first line width for column sizing
                first_line = cell.split("\n")[0]
                col_widths[i] = max(col_widths[i], len(first_line))

    def fmt(cell, width):
        first_line = cell.split("\n")[0]
        return first_line.ljust(width)

    header_line = "| " + " | ".join(
        fmt(h, col_widths[i]) for i, h in enumerate(headers)
    ) + " |"

    sep_line = "| " + " | ".join(
        "-" * w for w in col_widths
    ) + " |"

    data_lines = []
    for row in rows:
        padded = list(row) + [""] * (len(headers) - len(row))
        data_lines.append(
            "| " + " | ".join(
                fmt(padded[i], col_widths[i])
                for i in range(len(headers))
            ) + " |"
        )

    return "\n".join([header_line, sep_line] + data_lines) + "\n"