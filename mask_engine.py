import fitz  # PyMuPDF
import re
import io
import os
from docx2pdf import convert
from utils import download_file
from concurrent.futures import ThreadPoolExecutor, as_completed

# Patterns for contact detection
EMAIL_PATTERN = r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
PHONE_PATTERN = r'\+?\d[\d\-\s]{8,15}\d'
LINKEDIN_PATTERN = r'linkedin\.com\/[A-Za-z0-9\-_/]+'
GITHUB_PATTERN = r'github\.com\/[A-Za-z0-9\-_/]+'

PATTERNS = [
    EMAIL_PATTERN,
    PHONE_PATTERN,
    LINKEDIN_PATTERN,
    GITHUB_PATTERN
]


def blur_area(page, rect):
    """
    Use PyMuPDF native redaction to remove sensitive info quickly.
    """
    page.add_redact_annot(rect, fill=(1, 1, 1))
    page.apply_redactions()


def find_sensitive_data(text):
    """
    Find emails, phones, LinkedIn, and GitHub URLs.
    """
    matches = []
    for pattern in PATTERNS:
        results = re.findall(pattern, text, re.IGNORECASE)
        for r in results:
            if isinstance(r, tuple):
                r = r[0]
            matches.append(r)
    return list(set(matches))


def mask_pdf_bytes(pdf_path):
    """
    Mask sensitive data in a PDF and return bytes.
    """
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
    """
    Convert DOCX to PDF using docx2pdf.
    """
    pdf_path = docx_path.replace(".docx", ".pdf")
    convert(docx_path, pdf_path)
    return pdf_path


def process_resume(url):
    """
    Full pipeline: download → convert → mask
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
        # Cleanup local files if needed
        try:
            os.remove(local_file)
            if ext == ".docx" and os.path.exists(pdf_file):
                os.remove(pdf_file)
        except Exception:
            pass


def process_multiple_resumes(urls, max_workers=None):
    """
    Process multiple resumes in parallel.
    """
    if max_workers is None:
        max_workers = min(15, len(urls))

    results = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(process_resume, url): url for url in urls}

        for future in as_completed(futures):
            url = futures[future]
            try:
                result = future.result()
                results.append(result)
            except Exception as e:
                print(f"Error processing {url}: {str(e)}")

    return results