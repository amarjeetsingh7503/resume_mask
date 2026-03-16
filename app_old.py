from flask import Flask, request, send_file, jsonify
import io
import zipfile
import logging
from concurrent.futures import ThreadPoolExecutor

from mask_engine import process_resume

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

MAX_WORKERS = 4


@app.route("/health")
def health():
    return {"status": "running"}


@app.route("/mask-cv", methods=["POST"])
def mask_cv():
    try:
        data = request.get_json()
        if not data or "files" not in data:
            return jsonify({"error": "files field required"}), 400

        urls = data["files"]
        logging.info(f"Received {len(urls)} resumes")

        results = []
        with ThreadPoolExecutor(MAX_WORKERS) as executor:
            futures = [executor.submit(process_resume, url) for url in urls]
            for f in futures:
                results.append(f.result())

        memory_zip = io.BytesIO()
        with zipfile.ZipFile(memory_zip, "w") as zipf:
            for r in results:
                zipf.writestr("masked_" + r["filename"], r["data"])

        memory_zip.seek(0)
        return send_file(
            memory_zip,
            mimetype="application/zip",
            download_name="masked_resumes.zip",
            as_attachment=True
        )

    except Exception as e:
        logging.exception("Masking failed")
        return jsonify({
            "error": "masking_failed",
            "message": str(e)
        }), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)