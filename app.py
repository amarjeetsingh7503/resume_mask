from flask import Flask, request, send_file, jsonify
import io
import zipfile
import logging

from mask_engine import process_multiple_resumes

# Create Flask app
app = Flask(__name__)

logging.basicConfig(level=logging.INFO)

@app.route("/")
def health():
    return {"status": "running"}


@app.route("/mask-cv", methods=["POST"])
def mask_cv():
    """
    Mask multiple resumes from URLs and return a ZIP.
    """
    try:
        data = request.get_json()

        if not data or "files" not in data:
            return jsonify({"error": "files field required"}), 400

        urls = data["files"]

        logging.info(f"Received {len(urls)} resumes")

        # Process all resumes in parallel
        results = process_multiple_resumes(urls, max_workers=min(15, len(urls)))

        # Create ZIP in memory
        memory_zip = io.BytesIO()
        with zipfile.ZipFile(memory_zip, "w", zipfile.ZIP_DEFLATED) as zipf:
            for r in results:
                zipf.writestr(f"masked_{r['filename']}", r["data"])

        memory_zip.seek(0)

        logging.info("ZIP created successfully")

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