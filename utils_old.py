import os
import uuid
import re
import requests
import logging

TEMP_DIR = "tmp"
os.makedirs(TEMP_DIR, exist_ok=True)


def safe_delete(file_path):
    """Delete a file safely if exists"""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        logging.warning(f"Failed to delete {file_path}: {e}")


def download_file_from_google_drive(file_id):
    """
    Downloads a Google Drive file given its file_id safely.
    Handles large files with confirmation token.
    """
    URL = "https://docs.google.com/uc?export=download"
    session = requests.Session()

    response = session.get(URL, params={'id': file_id}, stream=True)
    token = _get_confirm_token(response)

    if token:
        response = session.get(URL, params={'id': file_id, 'confirm': token}, stream=True)

    local_filename = f"{uuid.uuid4()}.pdf"
    local_path = os.path.join(TEMP_DIR, local_filename)

    with open(local_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=32768):
            if chunk:
                f.write(chunk)

    return local_path


def _get_confirm_token(response):
    """Extracts Google Drive confirmation token for large files"""
    for key, value in response.cookies.items():
        if key.startswith('download_warning'):
            return value
    return None


def download_file(url):
    """
    Download file safely and store in temp folder.
    Works with Google Drive and normal URLs.
    """
    try:
        if "drive.google.com" in url:
            # extract file ID
            match = re.search(r"id=([a-zA-Z0-9_-]+)", url)
            if match:
                file_id = match.group(1)
                return download_file_from_google_drive(file_id)
            else:
                raise ValueError("Invalid Google Drive URL")
        else:
            # normal URL download
            filename = f"{uuid.uuid4()}.pdf"
            local_path = os.path.join(TEMP_DIR, filename)
            response = requests.get(url, timeout=60, stream=True)
            response.raise_for_status()
            with open(local_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=32768):
                    if chunk:
                        f.write(chunk)
            return local_path

    except Exception as e:
        logging.error(f"Download failed: {url} {e}")
        raise