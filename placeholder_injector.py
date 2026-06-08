import re
from ocr_table_fix import fix_ocr_table_rows

def inject_placeholders(
    text,
    table_mapping
):
    # Fix broken table rows produced by OCR before any
    # placeholder matching or chunking happens.
    # Broken pattern (OCR splits one row across two lines):
    #   | 1. | Name | Reg 29 | 01/02/2024       ← no closing |
    #   Both SE | Yes  |                         ← no leading |
    text = fix_ocr_table_rows(text)

    updated_text = text

    sorted_tables = sorted(

        table_mapping.values(),

        key=lambda x: len(

            x.get(
                "raw_text",
                ""
            )

        ),

        reverse=True

    )

    for table in sorted_tables:

        raw_text = table.get(
            "raw_text",
            ""
        )

        table_id = table.get(
            "table_id"
        )

        if not raw_text:
            continue

        normalized_raw = re.sub(

            r'\s+',

            ' ',

            raw_text

        ).strip()

        normalized_updated = re.sub(

            r'\s+',

            ' ',

            updated_text

        )

        if normalized_raw in normalized_updated:

            updated_text = updated_text.replace(

                raw_text,

                f"\n[[{table_id}]]\n",

                1

            )

        else:

            normalized_text = table.get(

                "normalized_text",

                raw_text

            )

            updated_text = updated_text.replace(

                normalized_text,

                f"\n[[{table_id}]]\n",

                1

            )

    updated_text = re.sub(

        r'\n{3,}',

        '\n\n',

        updated_text

    )

    return updated_text