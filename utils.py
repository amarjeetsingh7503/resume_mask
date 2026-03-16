import os
import requests
import uuid
import logging

TEMP_DIR = "tmp"

# Ensure temp folder exists
os.makedirs(TEMP_DIR, exist_ok=True)

def download_file(url):
    """
    Download file from URL safely and store in temp folder.
    Works with Google Drive and normal URLs.
    """

    try:
        # Create safe random filename
        filename = f"{uuid.uuid4()}.pdf"
        local_path = os.path.join(TEMP_DIR, filename)

        # Streaming download to avoid memory spikes
        with requests.get(url, stream=True, timeout=30) as response:
            response.raise_for_status()
            with open(local_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

        return local_path

    except Exception as e:
        logging.error(f"Download failed: {url} {str(e)}")
        raise