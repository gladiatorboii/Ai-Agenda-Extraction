import json
import os
import re
from datetime import datetime
from boundary_detector import detect_boundaries
from mistral_ocr_client import (extract_text_from_pdf)
from chunking import chunk_by_agenda
from pipeline import process_chunks
from structure_parser import (preserve_structure,merge_multiline_agenda_text)
from utils import (clean_text,remove_footer_bleed)
from html_renderer import generate_html_report
from document_classifier import classify_document
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph   
from fastapi import (FastAPI, UploadFile, File, HTTPException)
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
import uuid
import shutil
from prompt_selector import (select_prompt_version)
from table_extractor import extract_tables



app = FastAPI(
    title="Secretarial AI Agenda Extraction API",
    version="1.0"
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# DOCX EXTRACTION
def extract_text_from_docx(path):

    doc = Document(path)

    text = []
    extracted_tables = []

    def iter_block_items(parent):
        parent_elm = parent.element.body

        for child in parent_elm.iterchildren():

            if isinstance(child, CT_P):
                yield Paragraph(child, parent)

            elif isinstance(child, CT_Tbl):
                yield Table(child, parent)

    for block in iter_block_items(doc):

        # -----------------------------------------
        # PARAGRAPHS
        # -----------------------------------------

        if isinstance(block, Paragraph):

            value = block.text.strip()

            if value:
                text.append(value)

        # -----------------------------------------
        # TABLES
        # -----------------------------------------

        elif isinstance(block, Table):

            rows = []

            for row in block.rows:

                cols = []

                for cell in row.cells:
                    cols.append(cell.text.strip())

                rows.append(cols)

            if rows:

                header = rows[0]

                markdown = []

                markdown.append(
                    "| " + " | ".join(header) + " |"
                )

                markdown.append(
                    "| " + " | ".join(
                        ["---"] * len(header)
                    ) + " |"
                )

                for row in rows[1:]:

                    while len(row) < len(header):
                        row.append("")

                    markdown.append(
                        "| " + " | ".join(
                            row[:len(header)]
                        ) + " |"
                    )

                text.extend(markdown)
                text.append("")

    return {
        "text": "\n\n".join(text),
        "tables": extracted_tables
    }


# =========================================================
# OUTPUT SAVER
# =========================================================

def save_outputs(
    file_path,
    final_output,
    results
):

    file_name = (
        os.path.basename(file_path)
        .replace(".pdf", "")
        .replace(".docx", "")
    )

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    run_output_dir = os.path.join(
        "outputs",
        f"{file_name}_{timestamp}"
    )

    os.makedirs(
        run_output_dir,
        exist_ok=True
    )

    # -----------------------------------------
    # JSON
    # -----------------------------------------

    json_path = os.path.join(
        run_output_dir,
        "extracted_output.json"
    )

    with open(
        json_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            final_output,
            f,
            indent=4,
            ensure_ascii=False
        )

    print(f"JSON output saved: {json_path}")

    # -----------------------------------------
    # HTML
    # -----------------------------------------

    generate_html_report(
        results,
        run_output_dir
    )

    return run_output_dir


# =========================================================
# MAIN PIPELINE
# =========================================================

def run_pipeline(file_path):

    print("STEP 1: Starting pipeline")


    # =====================================================
    # EXTRACTION
    # =====================================================

    if file_path.lower().endswith(".pdf"):

        doc = extract_text_from_pdf(file_path)

    elif file_path.lower().endswith(".docx"):

        doc = extract_text_from_docx(file_path)

    else:

        raise Exception(
            f"Unsupported file format: {file_path}"
        )

    if not doc:
        return {"agenda_items": []}

    print("STEP 2: Text extracted")

    text = doc.get("data") or doc.get("text") or ""
    print("\n===== RAW OCR BEFORE EXTRACTION =====")
    print(text[:5000])
    print("\n===== RAW OCR END =====")

    if not text:
        raise Exception("No text extracted")

    # =====================================================
    # DOCUMENT CLASSIFICATION
    # =====================================================

    document_type = classify_document(
        text,
        file_path
    )

    print(f"[Document Type] {document_type}")

    # =====================================================
    # CLEANING + STRUCTURE
    # =====================================================


    # CLEAN RAW TEXT FIRST

    # -----------------------------------------
    # TABLE EXTRACTION FIRST
    # -----------------------------------------

    print("BEFORE TABLE EXTRACTION")

    # -----------------------------------------
    # TABLE EXTRACTION
    # -----------------------------------------

    text = extract_tables(
        text,
        file_path=file_path
    )

    # -----------------------------------------
    # CLEANING
    # -----------------------------------------

    print("START clean_text")
    
    print("RAW TEXT LENGTH:", len(text))
    print(text[:1000])
    text = clean_text(text)

    print("END clean_text")
    print("TEXT SIZE:", len(text))

    print("START remove_footer_bleed")

    text = remove_footer_bleed(text)

    print("END remove_footer_bleed")
    print("TEXT SIZE:", len(text))

    print("START merge_multiline_agenda_text")

    text = merge_multiline_agenda_text(text)

    print("END merge_multiline_agenda_text")
    print("TEXT SIZE:", len(text))

    # -----------------------------------------
    # DEBUG LOGS
    # -----------------------------------------

    os.makedirs(
        "logs",
        exist_ok=True
    )

    with open(

        "logs/text_after_placeholders.txt",

        "w",

        encoding="utf-8"

    ) as f:

        f.write(text)

    pass


    # =====================================================
    # CHUNKING
    # =====================================================

    chunks = chunk_by_agenda(text)

    print(f"Chunks detected: {len(chunks)}")

    if not chunks:

        print(
            "⚠️ No chunks found — fallback mode"
        )

        chunks = [text[:15000]]

    chunks = [
        c.strip()
        for c in chunks
        if c.strip()
    ]

    # =====================================================
    # DEBUG CHUNKS
    # =====================================================

    for i, c in enumerate(chunks):

        print(f"\\n--- CHUNK {i+1} ---\\n")

        print(c[:2000])

    # =====================================================
    # PROCESSING
    # =====================================================

    results = process_chunks(
        chunks,
        document_type=document_type
    )
    # =====================================================
    # DEDUPLICATION
    # =====================================================

    seen = set()

    deduped = []

    for item in results:

        num = str(
            item.get("item_number", "")
        ).strip()

        if not num:
            continue

        if num in seen:
            continue

        seen.add(num)

        deduped.append(item)

    results = deduped

    # =====================================================
    # FINAL OUTPUT
    # =====================================================

    final_output = {
        "agenda_items": results
    }

    print("STEP 5: Done")

    save_outputs(
        file_path,
        final_output,
        results
    )

    return final_output

@app.get("/health")
def health():

    return {
        "status": "running"
    }


@app.post("/process")
async def process_document(
    file: UploadFile = File(...)
):

    safe_name = os.path.basename(
        file.filename
    )

    temp_path = os.path.join(
        UPLOAD_DIR,
        safe_name
    )

    if os.path.exists(
        temp_path
    ):
        os.remove(
            temp_path
        )

    with open(
        temp_path,
        "wb"
    ) as buffer:

        shutil.copyfileobj(
            file.file,
            buffer
        )

    try:

        result = run_pipeline(
            temp_path
        )

        latest_output = max(
            [
                os.path.join(
                    "outputs",
                    d
                )

                for d in os.listdir(
                    "outputs"
                )
            ],
            key=os.path.getctime
        )

        return {

            "status":
            "success",

            "output_folder":
            latest_output,

            "result":
            result
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:

        if os.path.exists(
            temp_path
        ):

            os.remove(
                temp_path
            )

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )

#http://127.0.0.1:8000/docs