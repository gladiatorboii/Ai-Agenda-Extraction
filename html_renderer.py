import os
import re
import html


# =========================================================
# FIX BROKEN TABLE CELLS (OCR / LLM newlines inside cells)
# =========================================================

def fix_broken_table_cells(text: str) -> str:
    """
    The LLM sometimes stores cell content with embedded literal \\n inside
    a markdown table row, e.g.:

        | MGT – 6\\nReturn to the Registrar in respect of declaration u/s 89 | 05/04/2024\\nF94282704 |

    After splitlines() that becomes:

        Line A:  | MGT – 6
        Line B:  Return to the Registrar in respect of declaration u/s 89 | 05/04/2024
        Line C:  F94282704 |

    This function re-joins those fragments back into a single pipe-row.

    Detection rules for a "continuation" line (must merge into previous):
      • Previous line contains '|' (it is part of a table)
      • Current line does NOT start with '|'  (not a new table row)
      • Current line is not a separator-only line (--- | ---)
      • Current line is not empty
    """
    lines = text.split('\n')
    result = []
    i = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Is this line part of a table context?
        is_table_line = '|' in line

        if is_table_line:
            # Greedily consume continuation lines ONLY when the current
            # row is still incomplete.  A row is complete when it ends
            # with | AND the next non-empty, non-pipe line does NOT end
            # with | (which would make it a continuation fragment).
            # We stop early only when the current line already ends with |
            # AND the next line itself ends with | (meaning it's a new row
            # that happens to be missing its leading pipe — already handled
            # by the ocr_table_fix step) OR the next line starts with |.
            while i + 1 < len(lines):
                nxt = lines[i + 1]
                nxt_stripped = nxt.strip()

                # Stop conditions: empty, starts with |, or pure separator
                if (not nxt_stripped
                        or nxt_stripped.startswith('|')
                        or re.match(r'^[\-:\s|]+$', nxt_stripped)):
                    break

                # Extra stop: if current line is already a complete row
                # (ends with |) and the next line has NO pipe character,
                # it's prose after the table — not a cell continuation.
                if line.rstrip().endswith('|') and '|' not in nxt_stripped:
                    break

                # It's a continuation fragment — merge into current line
                line = line.rstrip()
                if line.endswith('|'):
                    # Insert before the trailing pipe of the last cell
                    line = line[:-1].rstrip() + ' ' + nxt_stripped
                    # Re-add trailing pipe only if fragment doesn't have one
                    if not nxt_stripped.endswith('|'):
                        line += ' |'
                else:
                    line = line + ' ' + nxt_stripped
                i += 1

            result.append(line)
        else:
            result.append(line)

        i += 1

    return '\n'.join(result)


# =========================================================
# STRIP TRAILING PROSE FROM TABLE ROWS
# =========================================================

def strip_trailing_prose_from_rows(rows: list) -> list:
    """
    The LLM sometimes appends prose text after the closing | of the last
    cell in a row, e.g.:

        | 5,90,362 | The Board of Directors are requested to approve...

    When the row already has enough cells, anything after the expected
    column count becomes a spurious extra column.  This function detects
    that pattern and clips the offending tail from the last cell.

    Strategy: after we know the header column count, any data row whose
    last cell looks like a long prose sentence (>80 chars and starts with
    a capital letter after stripping digits / currency symbols) is trimmed
    to remove the prose and its column is set to just the numeric/short
    part.
    """
    if len(rows) < 2:
        return rows

    expected_cols = len(rows[0])
    cleaned = [rows[0]]

    for row in rows[1:]:
        if len(row) > expected_cols:
            # Extra columns — try to merge extras back into the last
            # expected cell (they are fragments of one cell).
            head = row[:expected_cols - 1]
            tail_parts = row[expected_cols - 1:]
            merged_last = ' '.join(p for p in tail_parts if p)
            cleaned.append(head + [merged_last])
        else:
            cleaned.append(row)

    return cleaned


# =========================================================
# SPLIT A TABLE ROW CORRECTLY
# =========================================================

def split_table_row(row_str: str) -> list:
    """
    Split a markdown table row on '|', strip each cell, and drop
    the empty strings that result from leading/trailing pipes.
    """
    # Strip outer pipes and whitespace, then split
    inner = row_str.strip()
    if inner.startswith('|'):
        inner = inner[1:]
    if inner.endswith('|'):
        inner = inner[:-1]
    return [c.strip() for c in inner.split('|')]


# =========================================================
# EXTRACT INLINE TABLES FROM PROSE LINES
# =========================================================

def extract_inline_tables(text: str) -> str:
    """
    The LLM sometimes stores a paragraph + table all on one line:

        'Some prose text. | Col A | Col B | | --- | --- | | val1 | val2 |'

    splitlines() gives us one line, which the renderer then treats as a
    single table row with the prose as the first "column".

    This function detects that pattern and separates the prose from the
    table by inserting newlines at the right places.

    Detection: a line contains '|' AND the content between pipes forms
    a recognisable column-separated structure (at least 2 columns).
    """
    lines = text.splitlines()
    result = []

    for line in lines:
        stripped = line.strip()
        if '|' not in stripped:
            result.append(line)
            continue

        # Check if there's prose text before the first | that looks like
        # a sentence (not just whitespace or part of a normal table row)
        first_pipe = stripped.find('|')

        # If line starts with |, it's a normal table row — keep as-is
        if first_pipe == 0:
            result.append(line)
            continue

        # There's a prose prefix before the first pipe
        prose_prefix = stripped[:first_pipe].strip()
        table_part = stripped[first_pipe:]

        # Only split if the table_part looks like a real table
        # (has at least 3 pipes = at least 2 columns with delimiters)
        if table_part.count('|') < 3:
            result.append(line)
            continue

        # The table_part may have multiple rows joined with spaces.
        # Reconstruct them: split on ' | --- ' pattern (separator rows)
        # and re-insert newlines.
        # Strategy: replace ' | ' with '\n| ' but only at row boundaries.
        # A row boundary is: ends with |  followed by  | starts new row.
        # Simplest reliable approach: split on separator pattern.
        table_lines = _split_inline_table_to_lines(table_part)

        if prose_prefix:
            result.append(prose_prefix)
        result.extend(table_lines)

    return '\n'.join(result)


def _split_inline_table_to_lines(table_str: str) -> list:
    """
    Given a table stored as a single string like:
        '| A | B | | --- | --- | | v1 | v2 | | v3 | v4 |'

    Split it back into individual row strings.

    Strategy: the separator row pattern '| --- | --- |' is our anchor.
    Split around it, then re-split the data portions.
    """
    # Normalise multiple spaces
    s = re.sub(r' {2,}', ' ', table_str.strip())

    # Use the separator row as a split point
    sep_pattern = re.compile(r'(\|\s*[-:]+(?:\s*\|\s*[-:]+)+\s*\|?)')
    parts = sep_pattern.split(s)

    lines = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if sep_pattern.match(part):
            # It's a separator row
            lines.append(part if part.startswith('|') else '| ' + part)
        else:
            # It's one or more data/header rows joined together.
            # Split on '| ' when the preceding content ends with '|'
            row_lines = _split_joined_rows(part)
            lines.extend(row_lines)

    return lines


def _split_joined_rows(s: str) -> list:
    """
    Split a string like '| A | B | | C | D |' into:
        ['| A | B |', '| C | D |']

    We find positions where a pipe is followed by a space and then
    another pipe (i.e. '| |') — that's the row boundary.
    """
    # Insert newlines at '| |' boundaries
    # Be careful: don't split on | inside cell content.
    # The pattern '| |' is unambiguous because a real cell would be '| text |'
    rows = re.split(r'\|\s+(?=\|)', s)
    result = []
    for row in rows:
        row = row.strip()
        if row:
            if not row.startswith('|'):
                row = '| ' + row
            if not row.endswith('|'):
                row = row + ' |'
            result.append(row)
    return result


# =========================================================
# SPLIT ADJACENT TABLES STORED IN ONE BLOCK
# =========================================================

def is_separator_row(row_str: str) -> bool:
    return bool(re.match(r'^\|?[\s\-|:]+\|?$', row_str.strip()))


def get_col_count(row_str: str) -> int:
    return len(split_table_row(sanitise_table_row_string(row_str)))


def split_table_blocks(rows: list) -> list:
    """
    When the LLM stores two adjacent tables with no blank line between them,
    they end up in one `rows` list.  Detect the boundary by noticing that a
    new separator row appears after data rows (i.e. after a separator has
    already been seen once), and split at that point.

    Returns a list of row-lists, each representing one table.
    """
    blocks = []
    current = []
    seen_separator = False
    header_col_count = None

    for row in rows:
        sanitised = sanitise_table_row_string(row)
        is_sep = is_separator_row(sanitised)

        if is_sep:
            if seen_separator and current:
                # A second separator has appeared.  We need to decide:
                # (A) Page-break artefact — same table continues on the next
                #     page and the OCR inserted a duplicate header+separator.
                #     Signal: the last non-separator row looks like a data row
                #     (its first cell is a serial number or empty).
                # (B) Genuinely new table — the last row is the new header
                #     (its first cell is a column label, not a number).
                last_data_row = None
                for r in reversed(current):
                    if not is_separator_row(sanitise_table_row_string(r)):
                        last_data_row = r
                        break

                is_page_break = False
                if last_data_row is not None:
                    cells = split_table_row(sanitise_table_row_string(last_data_row))
                    first_cell = cells[0].strip() if cells else ""
                    # Data row: first cell is a digit, empty, or known data token
                    if re.match(r'^\d+[\.\)]?$|^$', first_cell):
                        is_page_break = True

                if not is_page_break and len(current) > 1:
                    # Genuinely new table — pop the last row as new header
                    new_header = current.pop()
                    blocks.append(current)
                    current = [new_header]
                    header_col_count = get_col_count(new_header)
                # else: page-break separator — just skip it (don't add to current)
                else:
                    # Skip the duplicate separator row; don't add to current
                    seen_separator = True
                    continue
            seen_separator = True
            current.append(row)
        else:
            if not current:
                # First row — it's the header
                header_col_count = get_col_count(sanitised)
            current.append(row)

    if current:
        blocks.append(current)

    return blocks if blocks else [rows]


# =========================================================
# MARKDOWN TABLE → HTML
# =========================================================

def markdown_tables_to_html(text: str) -> str:

    if not text:
        return ""

    text = re.sub(r"<<PAGE_START>>|<<PAGE_END>>", "", text)
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text)
    text = re.sub(r'\n{3,}', '\n\n', text)

    # Fix OCR / LLM broken table cells BEFORE processing
    text = fix_broken_table_cells(text)

    # Extract tables that are embedded inline within prose lines
    text = extract_inline_tables(text)

    lines = text.splitlines()
    result = []
    table_rows = []

    def flush_table():
        if table_rows:
            # Split into sub-tables if a new header appears mid-stream
            for block in split_table_blocks(table_rows):
                result.append(render_markdown_table(block))
            table_rows.clear()

    # Accumulate consecutive prose lines so render_numbered_lists can
    # see a full numbered sequence (e.g. "1. ... 2. ... 3. ...") rather
    # than one line at a time.
    prose_buffer = []

    def flush_prose():
        if not prose_buffer:
            return
        block = "\n".join(prose_buffer)
        prose_buffer.clear()
        # Apply numbered-list rendering to this prose block only.
        # render_numbered_lists is safe here because the block contains
        # NO table rows (those were already routed to table_rows).
        rendered = render_numbered_lists(block)
        for rendered_line in rendered.splitlines():
            rs = rendered_line.strip()
            if not rs:
                continue
            if rs.startswith(("<ol>", "</ol>", "<li>", "</li>")):
                result.append(rendered_line)
            else:
                result.append(f"<p>{html.escape(rendered_line)}</p>")

    for line in lines:
        stripped = line.strip()

        if "|" in stripped:
            # A table row — flush any pending prose first, then accumulate.
            flush_prose()
            table_rows.append(stripped)

        elif stripped == "" and table_rows:
            # Blank line inside table context — keep accumulating
            continue

        else:
            flush_table()

            if stripped:
                prose_buffer.append(line)

    flush_table()
    flush_prose()

    return "\n".join(result)


# =========================================================
# SANITISE A RAW TABLE ROW STRING
# =========================================================

def sanitise_table_row_string(row_str: str) -> str:
    """
    The LLM sometimes generates a table row where a prose sentence is
    prepended before the first pipe, e.g.:

        'Following are Directorships ... Ms. Apurva P. Joshi: | Sr. No | Name |...'

    This function detects that pattern and strips everything before the
    first pipe so the row is a clean markdown table row.
    """
    stripped = row_str.strip()
    # If the row doesn't start with | but contains |, there may be a
    # prose prefix. Find the first | and check if what follows looks
    # like a table row (i.e. has at least one more |).
    if not stripped.startswith('|') and '|' in stripped:
        first_pipe = stripped.index('|')
        remainder = stripped[first_pipe:]
        # Only strip the prefix if remainder looks like a proper table row
        if remainder.count('|') >= 2:
            return remainder
    return stripped


def strip_trailing_prose_from_last_cell(cell_value: str) -> str:
    """
    The LLM sometimes appends prose instructions after the last numeric/
    short value in the last cell of a table, separated by a space, e.g.:

        '5,90,362 The Board of Directors are requested to approve...'

    We want to keep only the short data portion and drop the prose tail.
    Heuristic: if the cell contains a number/currency value followed by
    a sentence starting with a capital letter, truncate at that boundary.
    """
    # Pattern: short data value, then whitespace, then capital-letter sentence
    match = re.match(
        r'^([\d,₹\.\-/\s]+?)\s+([A-Z][a-z])',
        cell_value
    )
    if match:
        return match.group(1).strip()
    return cell_value


# =========================================================
# RENDER A SINGLE MARKDOWN TABLE
# =========================================================

def render_markdown_table(rows: list) -> str:
    """
    Convert a list of raw markdown table row strings into an HTML table.

    Key fixes vs. the original:
      1. sanitise_table_row_string() strips prose prefixes before the first |.
      2. Uses split_table_row() which correctly handles leading/trailing pipes.
      3. Determines header column count FIRST, then normalises all data rows
         to that count (merging extras rather than promoting them to header).
      4. strip_trailing_prose_from_last_cell() cleans trailing prose from
         the last cell of data rows.
      5. Separator rows are skipped (same as before).
    """

    # ── Step 1: Parse all non-separator rows ─────────────────────────
    parsed = []
    for r in rows:
        r = sanitise_table_row_string(r)
        # Skip separator lines like | --- | --- |
        if re.match(r'^\|?[\s\-|:]+\|?$', r):
            continue
        cols = split_table_row(r)
        if cols:  # ignore rows that become empty after stripping
            parsed.append(cols)

    if not parsed:
        return ""

    # ── Step 2: Determine authoritative column count from header ──────
    header_cols = len(parsed[0])

    # ── Step 3: Fix over/under-width data rows ────────────────────────
    normalised = [parsed[0]]  # header stays as-is
    for row in parsed[1:]:
        if len(row) > header_cols:
            # Merge excess columns into the last cell
            head = row[:header_cols - 1]
            tail_parts = row[header_cols - 1:]
            merged_last = ' '.join(p for p in tail_parts if p)
            # Clean trailing prose from merged last cell
            merged_last = strip_trailing_prose_from_last_cell(merged_last)
            normalised.append(head + [merged_last])
        elif len(row) < header_cols:
            # Pad short rows with empty strings
            normalised.append(row + [''] * (header_cols - len(row)))
        else:
            # Clean trailing prose from last cell of normal rows too
            cleaned = row[:-1] + [strip_trailing_prose_from_last_cell(row[-1])]
            normalised.append(cleaned)

    # ── Step 4: Build HTML ────────────────────────────────────────────
    html_parts = []
    html_parts.append('<table style="border-collapse:collapse;width:100%;margin:12px 0;">')

    # Header row
    html_parts.append("<thead><tr>")
    for col in normalised[0]:
        html_parts.append(
            f'<th style="border:1px solid #999;padding:8px;'
            f'background:#d9e8f5;text-align:left;">'
            f'{html.escape(col)}</th>'
        )
    html_parts.append("</tr></thead>")

    # Body rows
    html_parts.append("<tbody>")
    for row in normalised[1:]:
        html_parts.append("<tr>")
        for col in row:
            html_parts.append(
                f'<td style="border:1px solid #999;padding:8px;'
                f'vertical-align:top;">'
                f'{html.escape(col)}</td>'
            )
        html_parts.append("</tr>")
    html_parts.append("</tbody></table>")

    return "".join(html_parts)


# =========================================================
# STRUCTURED TABLE RENDERER
# =========================================================

def render_structured_table(table: dict) -> str:

    headers = table.get("headers", [])
    rows = table.get("rows", [])

    if not headers:
        return ""

    output = []
    output.append("<table>")
    output.append("<thead><tr>")
    for header in headers:
        output.append(f"<th>{html.escape(str(header))}</th>")
    output.append("</tr></thead>")
    output.append("<tbody>")
    for row in rows:
        output.append("<tr>")
        for cell in row:
            output.append(f"<td>{html.escape(str(cell))}</td>")
        output.append("</tr>")
    output.append("</tbody>")
    output.append("</table>")

    return "".join(output)


# =========================================================
# NUMBERED LIST RENDERER
# =========================================================

def render_numbered_lists(text: str) -> str:

    if not text:
        return text

    if "<table" in text.lower():
        return text

    if not re.search(r'(?:^|\n)\s*\d+[\.\)]\s+[A-Z]', text, re.M):
        return text

    lines = text.splitlines()
    rendered = []
    inside_list = False

    for line in lines:
        stripped = line.strip()
        match = re.match(r'^\s*(\d+[\.\)])\s+([A-Za-z].+)', stripped)

        if match:
            content = match.group(2)
            if not inside_list:
                rendered.append("<ol>")
                inside_list = True
            rendered.append(f"<li>{content}</li>")
        else:
            if inside_list:
                rendered.append("</ol>")
                inside_list = False
            rendered.append(line)

    if inside_list:
        rendered.append("</ol>")

    return "\n".join(rendered)


# =========================================================
# RESOLUTION CLEANUP
# =========================================================

def beautify_resolution_text(text: str) -> str:

    if not text:
        return ""

    text = re.sub(r'\s*(RESOLVED FURTHER THAT)', r'\n\n\1', text)
    text = re.sub(r'\n{3,}', '\n\n', text)

    return text.strip()


# =========================================================
# MAIN REPORT GENERATOR
# =========================================================

def generate_html_report(results: list, output_dir: str) -> None:

    html_sections = []

    for item in results:

        preamble_text = (
            item.get("preamble", "").strip() or "Not Available"
        )

        resolution_text = (
            item.get("resolution", "").strip() or "Not Available"
        )

        resolution_text = beautify_resolution_text(resolution_text)

        section = f"""
        <div class="agenda-item">
            <div class="item-number">Item Number: {item.get("item_number","")}</div>
            <div class="type-badge">Type: {item.get("type","")}</div>
            <h2>{item.get("heading","")}</h2>
            <h3>Preamble</h3>
            <div class="preamble">
            {markdown_tables_to_html(preamble_text)}
            </div>
            <h3>Resolution</h3>
            <div class="resolution">
            {markdown_tables_to_html(resolution_text)}
            </div>
        </div>
        """

        html_sections.append(section)

    html_content = f"""
    <html>
    <head>
    <title>Extracted Agenda Report</title>
    <style>
    body {{ font-family: Arial; padding: 30px; background: #f4f6f9; line-height: 1.8; }}
    p {{ margin: 8px 0; }}
    .agenda-item {{
        background: white; padding: 25px; margin-bottom: 40px;
        border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.08);
    }}
    .item-number {{ font-weight: bold; margin-bottom: 10px; color: #1f4e79; }}
    .type-badge {{
        display:inline-block; background:#e8f0fe;
        padding:8px 12px; border-radius:8px; margin-bottom:15px;
    }}
    table {{ border-collapse: collapse; width: 100%; margin-top: 15px; margin-bottom: 15px; }}
    th, td {{ border:1px solid #999; padding:8px; text-align:left; vertical-align:top; }}
    th {{ background:#d9e8f5; }}
    h2 {{ color: #1a1a2e; }}
    h3 {{ color: #444; border-bottom: 1px solid #eee; padding-bottom: 4px; }}
    .preamble, .resolution {{ white-space: normal; line-height: 1.6; }}
    </style>
    </head>
    <body>
    <h1>Extracted Agenda Report</h1>
    {"".join(html_sections)}
    </body>
    </html>
    """

    html_path = os.path.join(output_dir, "extracted_output.html")

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"HTML output saved: {html_path}")