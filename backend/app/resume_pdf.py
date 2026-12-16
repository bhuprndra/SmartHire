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
        text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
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
    return Response(row["pdf"], media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=resume.pdf", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
