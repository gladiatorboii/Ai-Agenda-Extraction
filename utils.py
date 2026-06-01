import re

import re


def normalize_heading(heading):

    if not heading:
        return ""

    heading = str(heading)

    # -----------------------------------------
    # REMOVE AGENDA ITEM PREFIX
    # -----------------------------------------

    heading = re.sub(
        r'^AGENDA\s*ITEM\s*[-:]?\s*\d+\s*',
        '',
        heading,
        flags=re.I
    )

    heading = re.sub(
        r'^ITEM\s*NO\.?\s*\d+\s*',
        '',
        heading,
        flags=re.I
    )

    # -----------------------------------------
    # REMOVE RESOLUTION LEAKAGE
    # -----------------------------------------

    resolution_patterns = [

        r'RESOLVED\s+THAT',

        r'The\s+Board\s+is\s+requested',

        r'The\s+Board\s+Members\s+are\s+requested',

        r'The\s+Board\s+is\s+requested\s+to',

        r'pass\s+the\s+following\s+resolution',
    ]

    for pattern in resolution_patterns:

        split_text = re.split(
            pattern,
            heading,
            maxsplit=1,
            flags=re.I
        )

        if len(split_text) > 1:

            heading = split_text[0]

            break

    # -----------------------------------------
    # REMOVE PREAMBLE LEAKAGE
    # -----------------------------------------

    preamble_patterns = [

        r'\.\s+Pursuant\s+',

        r'\.\s+A\s+Statement\s+',

        r'\.\s+Report\s+',

        r'\.\s+The\s+Company\s+',

        r'\.\s+The\s+Board\s+',

        r'\.\s+Compliance\s+',

        r'\.\s+Secretarial\s+Audit',

        r'\.\s+The\s+certificate',

        r'\.\s+Mr\.',

        r'\.\s+Mrs\.',

        r'\.\s+M/s\.',
    ]

    for pattern in preamble_patterns:

        split_text = re.split(
            pattern,
            heading,
            maxsplit=1,
            flags=re.I
        )

        if len(split_text) > 1:

            heading = split_text[0]

            break

    # -----------------------------------------
    # CLEANUP
    # -----------------------------------------

    heading = re.sub(
        r'\s+',
        ' ',
        heading
    ).strip()

    heading = heading.strip(".:- ")

    return heading

def clean_text(text, preserve_tables=False):

    if not text:
        return ""
    
    # Preserve roman subpoints
    text = re.sub(
        r'\s+(\((?:i|ii|iii|iv|v|vi|vii|viii|ix|x)\))',
        r'\n\1',
        text,
        flags=re.I
    )

    # Normalize ordinal spacing
    text = re.sub(
        r"(\d+)\s+(st|nd|rd|th)",
        r"\1\2",
        text
    )
    # Normalize whitespace safely
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Preserve numbered/bulleted formatting
    cleaned_lines = []

    for line in text.splitlines():

        if re.match(r'^\s*(\d+[.)]|[-•])', line):

            cleaned_lines.append(line.rstrip())

        else:

            cleaned_lines.append(
                re.sub(
                    r"[ \t]{2,}",
                    " ",
                    line
                ).rstrip()
            )

    text = "\n".join(cleaned_lines)

    return text.strip()


def remove_footer_bleed(text):
    if not text:
        return ""

    footer_patterns = [

        r'Rudrabhishek\s*Enterprises\s*Limited.*?Ph\.?No\.:.*?(?:\n|$)',

        r'Connaught\s*Place.*?New\s*Delhi-?110001.*?(?:\n|$)',

        r'Fax\s*No\.:.*?(?:\n|$)',
    ]

    for pattern in footer_patterns:

        text = re.sub(
            pattern,
            '',
            text,
            flags=re.I | re.S
        )

    return text