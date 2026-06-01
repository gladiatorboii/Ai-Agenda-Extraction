import os
import re
from structure_parser import markdown_table_to_html

TABLE_HTML_CACHE = {}
def render_numbered_lists(text):

    if not text:
        return text

    # Skip tables
    if "<table" in text.lower():
        return text

    # Only process if likely real list exists
    if not re.search(
        r'(?:^|\n)\s*\d+[\.\)]\s+[A-Z]',
        text,
        re.M
    ):
        return text

    # ONLY process genuine line-start lists
    text = re.sub(
        r'(\n|^)\s*(\d+[\.\)])\s+([A-Z])',
        r'\1\2 \3',
        text
    )

    lines = text.splitlines()

    rendered = []

    inside_list = False

    for line in lines:

        stripped = line.strip()

        match = re.match(
            r'^(\d+[\.\)])\s+([A-Z][^\n]{3,})',
            stripped
        )
        if match:

            content = match.group(2).strip()

            # Skip fake items
            if content in {"-", ".", ":"}:
                continue

            # Stop list if sentence-like closure appears
            if (
                "The Board is requested" in content
                or "The Board Members are requested" in content
            ):

                if inside_list:
                    rendered.append("</ol>")
                    inside_list = False

                rendered.append(content)

                continue

            if not inside_list:
                rendered.append("<ol>")
                inside_list = True

            rendered.append(
                f"<li>{content}</li>"
            )

        else:

            if inside_list:
                rendered.append("</ol>")
                inside_list = False

            rendered.append(line)

    if inside_list:
        rendered.append("</ol>")

    return "\n".join(rendered)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalize_for_compare(text: str) -> str:
    """Collapse all whitespace/newlines so we can find table content
    inside preamble/resolution even when spacing differs."""
    return re.sub(r"\s+", " ", text).strip()


def _strip_pipe_tables(text: str) -> str:
    """
    Remove any residual pipe-table blocks (|…|…|) from free-text fields.

    Handles two layouts that trip up the simple .replace() approach:
      • Multi-line markdown tables (the normal case)
      • Single-line "inline" tables where the LLM collapsed all rows onto
        one line (items 49, 59, 60 …)

    In the inline case the table is sandwiched inside a prose paragraph on
    the SAME line, e.g.:
        "...profile here. | Sr. No | Name | … | The Company has obtained…"
    We split on the FIRST pipe-start and LAST pipe-end of each such run and
    remove only the table portion, preserving surrounding prose.
    """
    if not text:
        return text

    # 1. Remove proper multi-line table blocks
    #    A block = 2+ consecutive lines that each contain at least 2 pipes.
    text = re.sub(
        r"(?m)(^[ \t]*\|[^\n]+\n){2,}",
        "\n",
        text,
    )

    # 2. Remove separator-only lines  "|---|---|---|"
    text = re.sub(r"(?m)^[ \t]*\|[\-\s|:]+\|[ \t]*$", "", text)

    # 3. Remove inline table segments embedded within prose lines.
    #    Heuristic: find the first "|" in a run that has 6+ pipes and strip
    #    from there to the last "|" of that run, keeping text before and after.
    '''def _remove_inline_table(line: str) -> str:
        if line.count("|") < 6:
            return line
        # Find first pipe
        start = line.index("|")
        # Find last pipe
        end = line.rindex("|") + 1
        before = line[:start].strip()
        after = line[end:].strip()
        return (before + "\n\n" + after).strip()

    lines = text.splitlines()
    lines = [_remove_inline_table(l) for l in lines]
    text = "\n".join(lines)'''

    # 4. Tidy up resulting blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def _table_has_data_rows(markdown: str) -> bool:
    """
    Return True only when the markdown table has at least one real data row
    (i.e. a row that is NOT the header and NOT a separator like |---|---|).
    """
    lines = [l.strip() for l in markdown.splitlines() if l.strip()]
    data_rows = 0
    for line in lines[1:]:          # skip header
        if re.match(r"^\|?[\-\s|:]+\|?$", line):
            continue                # separator row
        if "|" in line:
            data_rows += 1
    return data_rows > 0

def sanitize_markdown_table(content):

    if not content:
        return content

    cleaned_lines = []

    lines = content.splitlines()

    for line in lines:

        stripped = line.strip()

        if not stripped:
            continue

        # Skip broken separator-only rows
        if re.match(
            r'^\|?[\-\s|:]{3,}\|?$',
            stripped
        ):
            continue

        cleaned_lines.append(stripped)

    return "\n".join(cleaned_lines)


def render_tables(tables):
    if not tables:
        return ""

    html = ""
    for table in tables:
        content = table.get("content", "")
        if "|" in content:
            # Only render tables that actually have data rows
            if content and _table_has_data_rows(content):
                html += markdown_table_to_html(content)
    return html
def render_inline_content(text, tables, table_prefix="TABLE"):

    if not text:
        return ""

    rendered = text

    matches = list(set(re.findall(
        rf"\[\[{table_prefix}_(\d+)\]\]",
        rendered
    )))

    for match in matches:

        placeholder = f"[[{table_prefix}_{match}]]"

        try:
            table_index = int(match)
        except:
            continue

        if not tables:
            continue

        if table_index >= len(tables):
            continue

        table_html = ""

        table = tables[table_index]
        content = table.get("content", "")
        content = sanitize_markdown_table(content)

        if "|" in content:

            if content and _table_has_data_rows(content):

                cache_key = hash(content)

                if cache_key in TABLE_HTML_CACHE:

                    table_html = TABLE_HTML_CACHE[cache_key]

                else:

                    table_html = markdown_table_to_html(content)

                    TABLE_HTML_CACHE[cache_key] = table_html

        rendered = rendered.replace(
            placeholder,
            table_html
        )

    if table_prefix != "RES_TABLE":
        rendered = render_numbered_lists(rendered)

    return rendered


def beautify_resolution_text(text):

    if not text:
        return text

    # Add spacing before major resolution clauses
    text = re.sub(
        r'\s*(RESOLVED FURTHER THAT)',
        r'\n\n\1',
        text
    )

    # Add spacing before sections
    text = re.sub(
        r'(Any one of the following "Inputters":)',
        r'\n\n\1\n',
        text
    )

    text = re.sub(
        r'(Any one of the following "Authorisers":)',
        r'\n\n\1\n',
        text
    )

    # Split inline numbered lists
    text = re.sub(
        r'\s+(\d+[\.\)])\s+',
        r'\n    \1 ',
        text
    )

    # Remove excessive blank lines
    text = re.sub(
        r'\n{3,}',
        r'\n\n',
        text
    )

    return text.strip()

# ---------------------------------------------------------------------------
# Main report generator
# ---------------------------------------------------------------------------

def generate_html_report(results, output_dir):

    html_sections = []

    for item in results:

        # ── Preamble ────────────────────────────────────────────────────────
        preamble_text = item.get("preamble", "").strip() or "Not Available"
        preamble_tables = item.get("tables", [])
        resolution_tables = item.get("resolution_tables", [])

        # Remove unwanted indentation before subpoints
        preamble_text = re.sub(
            r'\n[ \t]+(\()',
            r'\n\1',
            preamble_text
        )

        # ── Resolution ──────────────────────────────────────────────────────
        resolution_text = item.get("resolution", "").strip() or "Not Available"

        # Only strip pipe-tables when there are no [[RES_TABLE_N]] placeholders.
        # If placeholders exist, the table was already extracted in pipeline.py
        # and render_inline_content will substitute it correctly.
        has_res_placeholders = bool(
            re.search(r'\[\[RES_TABLE_\d+\]\]', resolution_text)
        )
        resolution_text = beautify_resolution_text(
            resolution_text
        )

        if not has_res_placeholders:
            # Same two-step clean for resolution (bug in item 49)
            for table in item.get("tables", []):
                raw = table.get("content", "")
                if raw:
                    resolution_text = resolution_text.replace(raw, "")
            resolution_text = _strip_pipe_tables(resolution_text)

        # NOTE: render_numbered_lists is called inside render_inline_content below,
        # so we do NOT call it here to avoid double-processing.

        # ── Build section HTML ───────────────────────────────────────────────
        section = f"""

        <div class="agenda-item">

            <div class="item-number">
                Item Number:
                {item.get("item_number", "")}
            </div>

            <div class="type-badge">
                Type:
                {item.get("type", "")}
            </div>

            <h2>
                {item.get("heading", "")}
            </h2>

            <h3>Preamble</h3>

            <div class="preamble">{render_inline_content(
                preamble_text,
                preamble_tables,
                "TABLE"
            )}</div>

            <h3>Resolution</h3>

            <div class="resolution">{render_inline_content(
                resolution_text,
                resolution_tables,
                "RES_TABLE"
            )}</div>

        </div>

        """

        html_sections.append(section)

    html_content = f"""

    <html>

    <head>

    <title>
    Extracted Agenda Report
    </title>

    <style>

    body {{
        font-family: Arial, sans-serif;
        padding: 30px;
        line-height: 1.8;
        background-color: #f4f6f9;
    }}

    .agenda-item {{
        background: white;
        padding: 25px;
        margin-bottom: 50px;
        border-radius: 10px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.08);
    }}

    .item-number {{
        font-weight: bold;
        color: #1f4e79;
        margin-bottom: 10px;
        font-size: 18px;
    }}

    .type-badge {{
        display: inline-block;
        padding: 8px 14px;
        background: #e8f0fe;
        border-radius: 8px;
        margin-bottom: 20px;
        font-weight: bold;
    }}

    h1 {{
        color: #1f4e79;
    }}

    h2 {{
        color: #222;
        margin-top: 10px;
    }}

    h3 {{
        color: #555;
        margin-top: 25px;
    }}

    table {{
        border-collapse: collapse;
        width: 100%;
        margin-top: 20px;
        margin-bottom: 20px;
        background: white;
    }}

    th {{
        background-color: #d9e8f5;
    }}

    th, td {{
        border: 1px solid #999;
        padding: 10px;
        text-align: left;
        vertical-align: top;
    }}

    .preamble,
    .resolution {{
        white-space: pre-wrap;
    }}

    .resolution ol {{
        margin-top: 6px;
        margin-bottom: 6px;
        padding-left: 28px;
    }}

    .resolution li {{
        margin-bottom: 2px;
        line-height: 1.2;
    }}

    </style>

    </head>

    <body>

    <h1>
    Extracted Agenda Report
    </h1>

    {"".join(html_sections)}

    </body>

    </html>
    """

    html_path = os.path.join(
        output_dir,
        "extracted_output.html"
    )

    with open(
        html_path,
        "w",
        encoding="utf-8"
    ) as f:

        f.write(html_content)

    print(f"HTML output saved: {html_path}")