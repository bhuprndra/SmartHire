from io import BytesIO
from fastapi import HTTPException
from fastapi.responses import Response
from pypdf import PdfReader


def extract_resume(data: bytes) -> str:
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(413, "Resume PDF must be at most 5 MB")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(400, "Upload a valid PDF document")
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted or not 1 <= len(reader.pages) <= 15:
            raise HTTPException(400, "PDF must be unencrypted and contain 1–15 pages")
        pages = [page.extract_text() or "" for page in reader.pages]
        if any(len(page.strip()) < 20 for page in pages):
            try:
                import fitz
                import pytesseract
                from PIL import Image
                with fitz.open(stream=data, filetype="pdf") as doc:
                    for index, content in enumerate(pages):
                        if len(content.strip()) >= 20:
                            continue
                        page = doc[index]
                        scale = min(2.0, 1800 / max(page.rect.width, page.rect.height, 1))
                        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False, colorspace=fitz.csRGB)
                        image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                        pages[index] = pytesseract.image_to_string(image, timeout=8)
            except Exception:
                # If OCR is unavailable, do not silently discard a completely scanned resume.
                if not any(page.strip() for page in pages):
                    raise HTTPException(422, "Scanned PDF requires Tesseract OCR. See setup instructions.") from None
        text = "\n".join(pages).strip()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "Could not read this PDF") from None
    if not text:
        raise HTTPException(400, "No readable text in PDF. Upload a text-based resume, not a scan.")
    if len(text) > 50000:
        raise HTTPException(400, "Resume exceeds 50000 characters")
    return text


def pdf_response(db, aid):
    row = db.execute("SELECT pdf FROM application_resumes WHERE application_id=?", (aid,)).fetchone()
    if not row:
        raise HTTPException(404, "No original PDF stored for this application")
    return Response(
        row["pdf"],
         media_type="application/pdf",
         headers={"Content-Disposition": "attachment; filename=resume.pdf", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    )
