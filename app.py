import io, os, hmac, subprocess, tempfile
from pathlib import Path

import pytesseract
from fastapi import FastAPI, UploadFile, File, Header, HTTPException, Response
from PIL import Image
from pypdf import PdfReader

app = FastAPI()
API_KEY = os.environ["API_KEY"]
IMAGES = {".jpg", ".jpeg", ".png"}
DOCS = {".docx", ".odt", ".txt", ".pdf"}
MAX_SIZE = 10 * 1024 * 1024

def to_pdf(path: Path) -> Path:
    if path.suffix == ".pdf":
        return path
    out = path.with_suffix(".pdf")
    if path.suffix in IMAGES:
        Image.open(path).convert("RGB").save(out)
    else:
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf",
                        "--outdir", str(path.parent), str(path)],
                       check=True, timeout=60)
    return out

def extract_text(path: Path) -> str:
    if path.suffix in IMAGES:
        return pytesseract.image_to_string(Image.open(path), lang="uzb+rus+eng")
    return "\n".join(p.extract_text() or "" for p in PdfReader(to_pdf(path)).pages)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/process/{action}")
def process(action: str, file: UploadFile = File(...), x_api_key: str = Header("")):
    if not hmac.compare_digest(x_api_key.encode(), API_KEY.encode()):
        raise HTTPException(401, "Kalit noto'g'ri")
    ext = Path(file.filename or "").suffix.lower()
    if action not in {"compress", "pdf", "text"} or ext not in IMAGES | DOCS:
        raise HTTPException(400, "Amal yoki fayl turi qo'llanmaydi")
    if action == "compress" and ext not in IMAGES:
        raise HTTPException(400, "Siqish faqat rasmlar uchun")
    data = file.file.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        raise HTTPException(413, "Fayl 10 MB dan katta")

    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / f"input{ext}"
        src.write_bytes(data)
        if action == "compress":
            buf = io.BytesIO()
            Image.open(src).convert("RGB").save(buf, "JPEG", quality=60, optimize=True)
            result, suffix = buf.getvalue(), ".jpg"
        elif action == "pdf":
            result, suffix = to_pdf(src).read_bytes(), ".pdf"
        else:
            result, suffix = extract_text(src).encode(), ".txt"

    return Response(
        content=result,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="natija{suffix}"'})
