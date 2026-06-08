import requests
import re
import os
import tempfile
import base64
from pypdf import PdfReader
from pypdf import PdfWriter

from config import (
    MISTRAL_API_KEY,
    MISTRAL_OCR_ENDPOINT,
    MISTRAL_MODEL_NAME
)

print(
    "KEY LOADED:",
    bool(MISTRAL_API_KEY)
)

session = requests.Session()


def split_pdf(
    file_path,
    chunk_size=10
):

    reader = PdfReader(file_path)

    chunks = []

    for i in range(
        0,
        len(reader.pages),
        chunk_size
    ):

        writer = PdfWriter()

        for j in range(
            i,
            min(
                i + chunk_size,
                len(reader.pages)
            )
        ):

            writer.add_page(
                reader.pages[j]
            )

        temp = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".pdf"
        )

        writer.write(temp)

        temp.close()

        chunks.append(
            temp.name
        )

    return chunks


def extract_text_from_pdf(
    file_path
):

    all_text = ""

    pdf_chunks = split_pdf(
        file_path,
        chunk_size=10
    )

    for idx, chunk in enumerate(
        pdf_chunks
    ):

        print(
            f"OCR chunk {idx+1}/{len(pdf_chunks)}"
        )

        headers = {
            "Authorization":
            f"Bearer {MISTRAL_API_KEY}"
        }

        data = {
            "model":
            MISTRAL_MODEL_NAME
        }

        with open(
            chunk,
            "rb"
        ) as f:

            encoded_pdf = base64.b64encode(
                f.read()
            ).decode(
                "utf-8"
            )

        payload = {
            "model": MISTRAL_MODEL_NAME,
            "document": {
                "type": "document_url",
                "document_url": f"data:application/pdf;base64,{encoded_pdf}"
            }
        }

        response = session.post(
            MISTRAL_OCR_ENDPOINT,
            headers={
                **headers,
                "Content-Type":
                "application/json"
            },
            json=payload,
            timeout=300
        )

        print(
            "STATUS:",
            response.status_code
        )

        if response.status_code != 200:

            print(
                "RESPONSE:",
                response.text[:500]
            )

            raise Exception(
                "OCR request failed"
            )
        
        result = response.json()

        chunk_text = ""

        if isinstance(result, dict):

            pages = result.get(
                "pages",
                []
            )

            if pages:

                page_parts = []

                for page in pages:

                    page_text = (

                        page.get("text")

                        or page.get("markdown")

                        or ""

                    )
                    print("\n===== PAGE OCR SAMPLE =====")
                    print(page_text[:3000])
                    print("==========================")

                    # add page boundary markers
                    page_parts.append(

                        f"\n<<PAGE_START>>\n"
                        f"{page_text}\n"
                        f"<<PAGE_END>>\n"

                    )

                chunk_text = "\n".join(
                    page_parts
                )

            elif "text" in result:

                chunk_text = result["text"]

            elif "content" in result:

                chunk_text = result["content"]

            elif "data" in result:

                chunk_text = str(
                    result["data"]
                )

        all_text += "\n" + chunk_text
        os.makedirs(
            "logs",
            exist_ok=True
        )

        with open(
            "logs/raw_ocr.txt",
            "a",
            encoding="utf-8"
        ) as f:

            f.write(chunk_text)

            f.write("\n\n<<CHUNK_END>>\n\n")

        os.remove(chunk)

    all_text = re.sub(
        r"\n{3,}",
        "\n\n",
        all_text
    )

    return {
        "text": all_text
    }