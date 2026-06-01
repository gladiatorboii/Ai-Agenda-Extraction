
import re


def extract_between(text, start_tag, end_tag):

    pattern = rf'{re.escape(start_tag)}(.*?){re.escape(end_tag)}'

    match = re.search(
        pattern,
        text,
        re.S
    )

    if match:
        return match.group(1).strip()

    return ""


def extract_agenda_number(chunk):

    patterns = [

        r'AGENDA\s+NO\.\:\s*(\d+)',

        r'Agenda\s*item\s*no\.?\s*(\d+)',

        r'ITEM\s*NO\.?\s*(\d+)'
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            chunk,
            re.I
        )

        if match:
            return str(int(match.group(1)))

    return ""


def parse_tagged_chunk(chunk):

    item_number = extract_agenda_number(chunk)

    heading_match = re.search(
        r'\|t\d+\|(.*?)\|/t\d+\|',
        chunk,
        re.S
    )

    preamble_match = re.search(
        r'\|p\d+\|(.*?)\|/p\d+\|',
        chunk,
        re.S
    )

    resolution_match = re.search(
        r'\|r\d+\|(.*?)\|/r\d+\|',
        chunk,
        re.S
    )

    heading = (
        heading_match.group(1).strip()
        if heading_match
        else ""
    )

    preamble = (
        preamble_match.group(1).strip()
        if preamble_match
        else ""
    )

    resolution = (
        resolution_match.group(1).strip()
        if resolution_match
        else ""
    )

    # Determine type
    if "RESOLVED THAT" in resolution.upper():
        item_type = "Voting"
    else:
        item_type = "Noting"

    return {
        "item_number": item_number,
        "heading": heading,
        "preamble": preamble,
        "resolution": resolution,
        "type": item_type,
        "preamble_tables": [],
        "resolution_tables": [],
        "tables": []
    }

