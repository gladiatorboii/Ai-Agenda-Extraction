import re


def markdown_table_to_html(table_text):

    """
    Convert markdown-style table
    into HTML table.
    """

    lines = []

    for line in table_text.splitlines():

        stripped = line.strip()

        if not stripped:
            continue

        # Skip malformed separator-only rows
        if re.match(
            r'^\|?[\-\s:|]{3,}\|?$',
            stripped
        ):
            continue

        # Skip broken tiny OCR rows
        if stripped.count("|") < 2:
            continue

        lines.append(stripped)

    # Need at least header + separator + row
    if len(lines) < 2:
        return table_text

    try:

        html = []

        html.append("""
        <table border="1" style="
        border-collapse: collapse;
        width: 100%;
        margin: 10px 0;
        font-size: 14px;
        ">
        """)
        

        # HEADER
        header_cols = [
            col.strip()
            for col in lines[0].strip("|").split("|")
        ]
        # Reject fake single-column paragraph tables
        if (
            len(header_cols) == 1
            and len(header_cols[0].split()) > 8
        ):
            return table_text


        html.append("<thead>")
        html.append("<tr>")

        for col in header_cols:

            html.append(f"""
                <th style="
                padding: 8px;
                background-color: #f2f2f2;
                text-align: left;
                ">
                {col}
                </th>
                """)

        html.append("</tr>")
        html.append("</thead>")

        # BODY
        html.append("<tbody>")

        # Skip separator line
        for row in lines[1:]:

            # Skip markdown separator rows
            if re.match(r'^\|?[\-\s|:]+\|?$', row):
                continue

            cols = [
                c.strip()
                for c in re.split(r'\|', row.strip("|"))
            ]

            # Fix OCR artifact: "0 4" → "4", "0 0" → "0" in each cell
            cols = [
                re.sub(r'^\s*0\s+(\d+)\s*$', r'\1', c).strip()
                for c in cols
            ]

            # Item #25 fix: split merged currency values within one cell
            # e.g. "₹. 36,31,004/- ₹. 24,59,091/-" -> two separate cells
            expanded_cols = []
            for c in cols:
                currency_matches = re.findall(
                    r'[₹Rs\.]+\s?[\d,]+(?:\.\d+)?/-',
                    c
                )
                if len(currency_matches) >= 2:
                    for m in currency_matches:
                        expanded_cols.append(m.strip())
                else:
                    expanded_cols.append(c)
            cols = expanded_cols

            # pad missing cols
            while len(cols) < len(header_cols):
                cols.append("")

            # trim extra cols
            # Merge overflow columns into last column
            if len(cols) > len(header_cols):

                overflow = cols[len(header_cols)-1:]

                cols = (
                    cols[:len(header_cols)-1]
                    + [" ".join(overflow)]
                )

            # skip fully empty rows
            if not any(c.strip() for c in cols):
                continue

            html.append("<tr>")

            for col in cols:

                html.append(f"""
                <td style="
                    padding: 8px;
                    border: 1px solid #999;
                    vertical-align: top;
                ">
                    {col}
                </td>
                """)

            html.append("</tr>")

        html.append("</tbody>")
        html.append("</table>")

        return "\n".join(html)

    except Exception:
        return table_text


def detect_table_blocks(text):
    
    """
    Smarter table block detector.

    Handles:
    - multiline rows
    - OCR table noise
    - broken markdown tables
    - wrapped financial rows
    """

 

    blocks = []
    current_block = []
    inside_table = False

    # NEW
    non_table_tolerance = 0
    MAX_NON_TABLE_LINES = 8

    lines = text.splitlines()
    # Merge multiline OCR/table rows
    lines = merge_multiline_agenda_rows(lines)
    for line in lines:

        stripped = line.strip()

        numeric_columns = len(
            re.findall(r'\d+', stripped)
        )

        # Detect strong table indicators
        table_like = (

            # Proper markdown row
            ("|" in stripped and stripped.count("|") >= 2)

            # OCR financial rows
            or (
                ("₹" in stripped or "Total" in stripped)
                and (
                    "|" in stripped
                    or re.search(r'\d+\s+\w+', stripped)
                )
            )

            # Table header indicators
            or re.search(
                r'(Sr\.?\s*No|Quarter ended|Amount \(Rs\.\)|Budget for FY)',
                stripped,
                re.IGNORECASE
            )
        )

        # Additional OCR numeric table detection
        if (
            numeric_columns >= 3
            and stripped.count("|") >= 3
        ):
            table_like = True
        

        # START TABLE
        if table_like:

            inside_table = True

            # Prevent repeated OCR rows
            if (
                current_block
                and stripped == current_block[-1]
            ):
                continue

            current_block.append(stripped)

        else:

            if inside_table:

                continuation_like = (

                    ("|" in stripped and stripped.count("|") >= 2)

                    or ("₹" in stripped)

                    or ("Total" in stripped)

                    or re.match(r'^\d+', stripped)

                    or re.search(
                        r'(Healthcare|Education|Sustainability|Social Issues|Quarter)',
                        stripped,
                        re.I
                    )
                )

                if continuation_like:

                    non_table_tolerance = 0

                    if (
                        current_block
                        and stripped == current_block[-1]
                    ):
                        continue

                    current_block.append(stripped)

                else:

                    non_table_tolerance += 1

                    # Allow small OCR/chart interruptions
                    if non_table_tolerance <= MAX_NON_TABLE_LINES:

                        current_block.append(stripped)

                    else:

                        if len(current_block) >= 2:

                            blocks.append(
                                "\n".join(current_block)
                            )

                        current_block = []

                        inside_table = False

                        non_table_tolerance = 0

            else:

                # END TABLE
                if len(current_block) >= 2:

                    blocks.append(
                        "\n".join(current_block)
                    )

                current_block = []
                inside_table = False

    # Final pending block
    if len(current_block) >= 2:

        blocks.append(
            "\n".join(current_block)
        )

    return blocks


def normalize_markdown_table(table_text):

    lines = [
        line.strip()
        for line in table_text.splitlines()
        if line.strip()
    ]

    if len(lines) < 2:
        return table_text

    normalized = []

    # Normalize each line to ensure leading/trailing pipes
    for line in lines:

        line = line.strip()

        if not line.startswith("|"):
            line = "| " + line

        if not line.endswith("|"):
            line = line + " |"

        normalized.append(line)

    header = normalized[0]

    # Count columns safely
    cols = len([
        c for c in header.split("|")
        if c.strip()
    ])

    separator = "|" + "|".join(["---"] * cols) + "|"

    # Replace malformed separator row
    if len(normalized) > 1 and "---" in normalized[1]:
        normalized[1] = separator
    else:
        normalized.insert(1, separator)

    return "\n".join(normalized)

def extract_tables_with_ocr(text, prefix="TABLE"):

    """
    OCR table enhancement layer.
    ONLY extracts structured table blocks.
    Does NOT modify semantic text.
    """

    extracted_tables = []

    try:

        # Detect markdown-style tables
        table_blocks = re.findall(
            r'((?:\|[^\n]+\|[ \t]*\n?)+)',
            text,
            re.MULTILINE
        )

        for block in table_blocks:

            # Skip tiny fake tables
            if block.count("|") < 6:
                continue

            # Inline OCR table repair
            if block.count("\n") < 1:

                block = re.sub(
                    r'\s*(\|[\-\s|:]+\|)\s*',
                    r'\n\1\n',
                    block
                ).strip()

            if block.count("\n") < 1:
                continue

            normalized = normalize_markdown_table(
                block.strip()
            )

            placeholder = f"[[{prefix}_{len(extracted_tables)}]]"

            # Replace markdown table directly
            table_pattern = re.escape(normalized)

            text = re.sub(
                table_pattern,
                f"\n{placeholder}\n",
                text,
                flags=re.S
            )

            # Fallback replacement using raw block
            raw_pattern = re.escape(block.strip())

            text = re.sub(
                raw_pattern,
                f"\n{placeholder}\n",
                text,
                flags=re.S
            )

            extracted_tables.append({
                "type": "markdown_table",
                "content": normalized
            })

    except Exception as e:

        print("OCR table extraction failed:", e)

    return text, extracted_tables

def format_detected_tables(lines):

    formatted = []
    i = 0

    while i < len(lines):

        line = lines[i].strip()

        # Detect likely table headers
        if (
            ("Sr" in line or "No." in line)
            and len(line.split()) >= 3
        ):

            table_block = [line]
            i += 1

            # Capture consecutive table rows
            while i < len(lines):

                row = lines[i].strip()

                if not row:
                    break

                # Likely table row
                if (
                    re.match(r'^\d+', row)
                    or "Total" in row
                    or "₹" in row
                ):
                    table_block.append(row)
                    i += 1
                else:
                    break

            # Convert to markdown table
            markdown_table = convert_to_markdown_table(table_block)

            formatted.extend(markdown_table.splitlines())
            continue

        formatted.append(lines[i])
        i += 1

    return formatted

def convert_to_markdown_table(table_lines):
    def fix_col(col):
        # Strip any stray pipe characters first (OCR artifact)
        col = col.strip().strip("|").strip()
        # "0 4" → "4", "0 0" → "0"
        col = re.sub(r'^\s*0\s+(\d+)\s*$', r'\1', col)
        return col

    if not table_lines:
        return ""

    header = re.split(r'\s{2,}', table_lines[0].strip())

    if len(header) < 2:
        return "\n".join(table_lines)

    md = []

    md.append("| " + " | ".join(header) + " |")
    md.append("| " + " | ".join(["---"] * len(header)) + " |")

    for row in table_lines[1:]:

        # Prefer pipe split if available
        if "|" in row:

            cols = [
                c.strip()
                for c in row.strip("|").split("|")
            ]

        else:

            cols = re.split(
                r'\s{2,}|\t',
                row.strip()
            )

        # Single pass: fix OCR "0 N" artifacts and split merged currency values
        fixed_cols = []

        for col in cols:

            col = fix_col(col)

            # Preserve OCR merged financial values
            # without changing column count

            col = re.sub(
                r'(?<=/-)\s+(?=₹)',
                ' | ',
                col
            )

            fixed_cols.append(col)

        cols = fixed_cols

        # Pad missing cols / trim extra cols to match header width
        if len(cols) < len(header):
            cols += [""] * (len(header) - len(cols))

        cols = cols[:len(header)]

        md.append("| " + " | ".join(cols) + " |")

    return "\n".join(md)



def merge_multiline_agenda_rows(lines):

    """
    Safely merge OCR wrapped rows
    while preserving tables.
    """

    merged = []

    current = ""

    for line in lines:

        clean = line.strip()

        if not clean:
            continue

        # ------------------------------------------------
        # Preserve markdown table rows exactly
        # ------------------------------------------------
        if "|" in clean and clean.count("|") >= 2:

            if current:
                merged.append(current.strip())

            merged.append(clean)

            current = ""

            continue

        # ------------------------------------------------
        # New numbered agenda row
        # ------------------------------------------------
        if re.match(r'^\d+[\.\)]', clean):

            if current:
                merged.append(current.strip())

            current = clean

            continue

        # ------------------------------------------------
        # Roman subpoints
        # ------------------------------------------------
        if re.match(
            r'^\((i|ii|iii|iv|v|vi|vii|viii|ix|x)\)',
            clean,
            re.I
        ):

            current += "\n" + clean

            continue

        # ------------------------------------------------
        # Continuation line
        # ------------------------------------------------
        if current:

            # Preserve sentence boundaries
            if clean.endswith(":"):

                current += "\n" + clean

            elif re.match(r'^\d{4}\.?$', clean):
                current += " " + clean

            elif len(clean.split()) <= 2 and clean.endswith("."):
                current += " " + clean

            else:

                current += "\n" + clean

        else:

            current = clean

    if current:
        merged.append(current.strip())

    return merged

def merge_multiline_agenda_text(text):

    """
    Merge wrapped OCR lines BEFORE chunk splitting.

    Prevents:
    - missing 2018.
    - lost (ii)/(iii)
    - broken multiline agenda rows
    """

    lines = text.splitlines()

    merged = []
    current = ""

    for line in lines:

        clean = line.strip()

        if not clean:
            continue
        # 🔥 Preserve markdown table rows completely
        if "|" in clean and clean.count("|") >= 2:

            if current:
                merged.append(current)

            current = clean
            continue

        # New agenda item
        if re.match(r'^\d+\.', clean):

            if current:
                merged.append(current)

            current = clean
            continue

    

        # Preserve structured roman subpoints
        if re.match(
            r'^\((i|ii|iii|iv|v|vi|vii|viii|ix|x)\)',
            clean,
            re.I
        ):
            current += "\n" + clean
            continue

        # Preserve numbered bullets inside same agenda
        if (
            re.match(r'^\d+\.', clean)
            or re.match(r'^\|\s*\d+\.', clean)
        ):

            current += "\n" + clean
            continue

        # Normal wrapped continuation line
        if current:
            # Preserve paragraph boundaries
            if re.match(
                r'^(RESOLVED THAT|RESOLVED FURTHER THAT)',
                clean,
                re.I
            ):
                current += "\n" + clean

            elif re.match(r'^\d{4}\.?$', clean):
                current += " " + clean

            elif len(clean.split()) <= 2 and clean.endswith("."):
                current += " " + clean

            else:
                current += "\n" + clean



        else:
            current = clean

    if current:
        merged.append(current)

    # Restore line breaks before roman subpoints
    final_text = "\n".join(merged)

    final_text = re.sub(
        r'\s+(\((?:i|ii|iii|iv|v|vi|vii|viii|ix|x)\))',
        r'\n\1',
        final_text,
        flags=re.I
    )

    return final_text



def preserve_structure(text):
    """
    Centralized structure preservation layer.

    Goals:
    - Preserve markdown table formatting
    - Preserve bullets/lists
    - Preserve heading hierarchy markers
    - Keep backward compatibility with V1–V6
    - Avoid aggressive transformations
    """

    if not text:
        return text

    lines = text.splitlines()
    lines = format_detected_tables(lines)
    processed = []

    inside_table = False

    for line in lines:

        original_line = line
        clean = line.strip()

        # 1. TABLE PRESERVATION
        # Detect markdown-like table rows
        if "|" in clean and len(clean.split("|")) >= 3:

            inside_table = True

            # Normalize table spacing safely
            line = re.sub(r'\|\s+', '| ', line)
            line = re.sub(r'\s+\|', ' |', line)

            processed.append(line)
            continue

        else:
            inside_table = False

   
        # 2. BULLET / LIST PRESERVATION
        # Normalize bullet symbols
        line = re.sub(r'^\s*[•●▪◦]\s*', '- ', line)

        # Normalize numbered lists
        line = re.sub(r'^\s*(\d+)\)\s*', r'\1. ', line)

        # Normalize alphabetic lists
        line = re.sub(r'^\s*([a-zA-Z])\)\s*', r'\1. ', line)


        # 3. SAFE DEFAULT
        processed.append(line)

   
    # 4. FINAL SAFE NORMALIZATION
    final_text = "\n".join(processed)

    # Preserve spacing safely
    final_text = re.sub(r'\n{3,}', '\n\n', final_text)

    return final_text

def enhance_tables_inline(text):

    """
    Replace detected markdown-style tables
    with rendered HTML tables inline.
    """

    if not text:
        return text
    table_blocks = detect_table_blocks(text)

    for table in table_blocks:

        # Skip tiny/fake tables
        if table.count("\n") < 1:
            continue

        html_table = markdown_table_to_html(table)

        text = re.sub(
            re.escape(table.strip()),
            f"\n\n{html_table}\n\n",
            text,
            count=1,
            flags=re.S
        )

    return text