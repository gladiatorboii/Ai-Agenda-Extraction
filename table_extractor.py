import re
import os

def parse_markdown_table(table_text):
    # OCR inline tables

    if "|" not in table_text:

        lines = [

            l.strip()

            for l in table_text.splitlines()

            if l.strip()

        ]

        if len(lines) >= 2:

            headers = re.split(

                r'\s{2,}|\t+',

                lines[0]

            )

            rows = []

            for line in lines[1:]:

                m = re.match(

                    r'(\d+)\s+(\d+)\s+(.*)',

                    line

                )

                if m:

                    rows.append([

                        m.group(1),

                        m.group(2),

                        m.group(3)

                    ])

            if rows:

                return {

                    "headers": headers,

                    "rows": rows

                }

    lines = [
        l.rstrip()
        for l in table_text.splitlines()
        if l.strip()
    ]

    parsed_rows = []

    current_row = None

    for line in lines:

        # separator rows
        if re.match(
            r'^\|?[\-\s:|]+\|?$',
            line
        ):
            continue

        if "|" in line:

            cols = [

                c.strip()

                for c in line.strip("|").split("|")
            ]

            # new row begins if first column starts with number
            first = cols[0].strip()

            is_new = bool(

                re.match(

                    r'^(\d+[\.\)]?|Total|[A-Z]\.)$',

                    first.strip()

                )

            )

            if current_row is None:

                current_row = cols

            elif is_new:

                parsed_rows.append(
                    current_row
                )

                current_row = cols

            else:

                # detect if this is actually a NEW row
                # and not continuation text

                first_col = cols[0].strip()

                looks_like_new = bool(

                    re.match(

                        r'^(\d+\.?|\d+\)|total|note:|excess)',

                        first_col.lower()

                    )

                )

                if looks_like_new:

                    parsed_rows.append(
                        current_row
                    )

                    current_row = cols

                else:

                    # multiline continuation

                    while len(current_row) < len(cols):
                        current_row.append("")

                    for i, c in enumerate(cols):

                        if c:

                            current_row[i] += (
                                " " + c
                            )

        else:

            if current_row:

                current_row[-1] += (
                    " " + line.strip()
                )
    if current_row:

        parsed_rows.append(
            current_row
        )

    if len(parsed_rows) < 2:

        return None

    headers = parsed_rows[0]

    rows = parsed_rows[1:]

    return {

        "headers": headers,

        "rows": rows

    }


def is_real_table(parsed):

    if not parsed:
        return False

    headers = parsed.get(
        "headers",
        []
    )

    rows = parsed.get(
        "rows",
        []
    )

    if len(headers) < 2:
        return False

    if len(rows) < 1:
        return False

    score = 0

    table_keywords = [

        "sr",
        "date",
        "amount",
        "regulation",
        "status",
        "website",
        "filing",
        "service request",
        "financial year",
        "complaints",
        "shareholding"

    ]

    joined_headers = " ".join(
        str(h).lower()
        for h in headers
    )

    joined_rows = " ".join(

        " ".join(map(str, r)).lower()

        for r in rows[:5]

    )

    combined = joined_headers + " " + joined_rows

    agenda_patterns = [

        "agenda item",
        "chairman",
        "quorum",
        "agenda for noting",
        "agenda for review"

    ]

    for p in agenda_patterns:

        if p in combined:

            return False

    for k in table_keywords:

        if k in joined_headers:
            score += 1

    numeric_rows = 0

    for row in rows:

        first = str(row[0]).strip()

        if re.match(
            r'^(\d+|[A-Z]\.)',
            first
        ):

            numeric_rows += 1

    if numeric_rows >= 2:
        score += 2
    
    avg_len = sum(

        len(" ".join(row))

        for row in rows

    ) / max(len(rows), 1)

    if avg_len > 120:

        return False

    return score >= 2


def extract_tables(
    text,
    file_path=None
):

    print("TABLE EXTRACTION BYPASSED")

    if not text:
        return ""

    # convert escaped newlines
    text = text.replace(
        "\\n",
        "\n"
    )

    return text