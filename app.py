# ============================================================
# app.py — StudyForge Local Backend (No API Keys Required)
# ============================================================
# This version works 100% offline. Instead of sending your
# text to an AI service, it calls local_ai.py which uses
# rule-based text processing to generate the study guide.
#
# To run:
#   1. pip install flask flask-cors PyPDF2 python-docx
#   2. python app.py
#   3. Open http://127.0.0.1:5000
# ============================================================

import os
import json

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from werkzeug.utils import secure_filename

# File-reading libraries
import PyPDF2        # pip install PyPDF2
import docx          # pip install python-docx

# Our local AI engine (no API keys needed!)
from local_ai import generate_study_guide

# ── App Setup ──────────────────────────────────────────────
app = Flask(__name__, template_folder="templates", static_folder="static")
CORS(app)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024   # 16 MB

# ── Helper: Check File Extension ───────────────────────────
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ── Helper: Extract Text from Uploaded File ────────────────
def extract_text_from_file(filepath, filename):
    """Read text out of PDF, DOCX, or TXT files."""
    ext = filename.rsplit(".", 1)[1].lower()

    if ext == "txt":
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    elif ext == "pdf":
        text = ""
        with open(filepath, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text

    elif ext == "docx":
        doc  = docx.Document(filepath)
        text = "\n".join(
            [para.text for para in doc.paragraphs if para.text.strip()]
        )
        return text

    return ""


# ── Route: Homepage ─────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


# ── Route: Generate Study Guide ─────────────────────────────
@app.route("/generate", methods=["POST"])
def generate():
    """
    Receives text (pasted or from a file), runs it through
    local_ai.py, and returns the study guide as JSON.
    No API key or internet connection needed.
    """
    text          = ""
    filename_used = ""

    # ── Case 1: File upload ──
    if "file" in request.files and request.files["file"].filename != "":
        file = request.files["file"]

        if not allowed_file(file.filename):
            return jsonify({"error": "Unsupported file type. Please upload PDF, DOCX, or TXT."}), 400

        filename    = secure_filename(file.filename)
        filepath    = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(filepath)
        filename_used = filename

        text = extract_text_from_file(filepath, filename)
        os.remove(filepath)   # clean up temp file

    # ── Case 2: Pasted text ──
    elif "text" in request.form and request.form["text"].strip():
        text = request.form["text"].strip()

    else:
        return jsonify({"error": "Please provide a file or paste some text."}), 400

    if not text or len(text.strip().split()) < 30:
        return jsonify({"error": "Not enough text. Please provide at least 50 words."}), 400

    # ── Run the local AI engine ──────────────────────────────
    # This is the only line that changed from the original!
    # Instead of: client.messages.create(...)
    # We just call our local function:
    study_guide, error = generate_study_guide(text)

    if error:
        return jsonify({"error": error}), 400

    # Add metadata
    study_guide["source"]     = filename_used if filename_used else "Pasted Text"
    study_guide["word_count"] = len(text.split())

    return jsonify({"success": True, "data": study_guide})


# ── Start the Server ─────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("  StudyForge (Local Mode) is running!")
    print("  No API keys needed — everything runs locally.")
    print("  Open: http://127.0.0.1:5000")
    print("=" * 55)
    app.run(debug=True, port=5000)
