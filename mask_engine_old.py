import os
import io
import re
import fitz
from PIL import Image, ImageFilter
from docx2pdf import convert
from utils import download_file, safe_delete

# Patterns for contact detection
EMAIL_PATTERN = r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
PHONE_PATTERN = r'\+?\d[\d\-\s]{8,15}\d'
LINKEDIN_PATTERN = r'linkedin\.com\/[A-Za-z0-9\-_/]+'
GITHUB_PATTERN = r'github\.com\/[A-Za-z0-9\-_/]+'

PATTERNS = [EMAIL_PATTERN, PHONE_PATTERN, LINKEDIN_PATTERN, GITHUB_PATTERN]


def blur_area(page, rect):
    """Blur detected sensitive information"""
    pix = page.get_pixmap(clip=rect)
    img = Image.open(io.BytesIO(pix.tobytes()))
    blurred = img.filter(ImageFilter.GaussianBlur(radius=7))
    buffer = io.BytesIO()
    blurred.save(buffer, format="PNG")
    page.insert_image(rect, stream=buffer.getvalue())


def find_sensitive_data(text):
    matches = []
    for pattern in PATTERNS:
        results = re.findall(pattern, text, re.IGNORECASE)
        for r in results:
            if isinstance(r, tuple):
                r = r[0]
            matches.append(r)
    return list(set(matches))


def mask_pdf_bytes(pdf_path):
    doc = fitz.open(pdf_path)
    for page in doc:
        text = page.get_text()
        matches = find_sensitive_data(text)
        for m in matches:
            rects = page.search_for(m)
            for rect in rects:
                blur_area(page, rect)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def convert_docx_to_pdf(docx_path):
    pdf_path = docx_path.replace(".docx", ".pdf")
    convert(docx_path, pdf_path)
    return pdf_path


def process_resume(url):
    """
    Full pipeline: download → convert → mask → cleanup
    """
    local_file = download_file(url)
    ext = os.path.splitext(local_file)[1].lower()

    try:
        if ext == ".docx":
            pdf_file = convert_docx_to_pdf(local_file)
        else:
            pdf_file = local_file

        masked_pdf = mask_pdf_bytes(pdf_file)
        return {
            "filename": os.path.basename(pdf_file),
            "data": masked_pdf
        }

    finally:
        safe_delete(local_file)
        if ext == ".docx":
            safe_delete(pdf_file)