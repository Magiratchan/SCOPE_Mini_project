"""Web entry point for SCOPE. C source is analyzed as text, never executed."""

from flask import Flask, jsonify, render_template, request

from compiler import analyze_source


# Flask serves the existing HTML page and accepts small source-code requests.
app = Flask(__name__)
MAX_SOURCE_CHARACTERS = 1_000_000
app.config["MAX_CONTENT_LENGTH"] = MAX_SOURCE_CHARACTERS


def error_response(message, status_code):
    """Return errors in JSON so the browser can display them consistently."""
    return jsonify({"error": message}), status_code


def get_source_from_request():
    """Read and validate the raw C text sent by the editor."""
    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return None, error_response("Send a JSON object with a 'code' field.", 400)

    source = payload.get("code")
    if not isinstance(source, str):
        return None, error_response("The 'code' field must contain source text.", 400)

    if len(source) > MAX_SOURCE_CHARACTERS:
        return None, error_response("Source exceeds the 1 MB analysis limit.", 413)

    return source, None


@app.get("/")
def home():
    """Show the existing SCOPE frontend."""
    return render_template("index.html")


@app.get("/health")
def health():
    """Let the frontend or developer check that Flask is running."""
    return jsonify({"status": "ok", "message": "SCOPE analysis service is ready"})


@app.post("/analyze")
def analyze():
    """Pass raw source text through the existing compiler analysis stages."""
    source, error = get_source_from_request()
    if error:
        return error

    # The compiler package performs lexing, parsing, semantic and static checks.
    result = analyze_source(source)
    return jsonify(result)


@app.errorhandler(413)
def request_too_large(_error):
    """Return a readable message when the full HTTP request is too large."""
    return error_response("Request exceeds the 1 MB analysis limit.", 413)


if __name__ == "__main__":
    # Run locally on the address and port used by the Windows instructions.
    app.run(host="127.0.0.1", port=5000, debug=False)
