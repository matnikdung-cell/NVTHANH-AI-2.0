
import os
from datetime import date
from flask import Flask, render_template, request, jsonify, session
from google import genai
from google.genai import types

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

client = genai.Client(
    api_key=os.environ.get("GEMINI_API_KEY", "")
)

ALLOWED = {
    "image/jpeg", "image/png", "image/webp"
}

def reset_usage():
    today = date.today().isoformat()
    if session.get("usage_date") != today:
        session["usage_date"] = today
        session["questions"] = 0
        session["images"] = 0

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    if not os.environ.get("GEMINI_API_KEY"):
        return jsonify(error="AI chưa được cấu hình API key."), 503

    reset_usage()

    if session.get("questions", 0) >= 50:
        return jsonify(error="Bạn đã hết 50 câu hỏi hôm nay."), 429

    message = request.form.get("message", "").strip()
    image = request.files.get("image")

    if not message and not image:
        return jsonify(error="Hãy nhập câu hỏi hoặc chọn ảnh."), 400

    contents = []

    if message:
        contents.append(message)
    else:
        contents.append(
            "Hãy đọc nội dung ảnh và giúp học sinh giải bài tập bằng tiếng Việt."
        )

    if image:
        if image.mimetype not in ALLOWED:
            return jsonify(error="Chỉ hỗ trợ JPG, PNG và WEBP."), 400

        if session.get("images", 0) >= 10:
            return jsonify(error="Bạn đã hết 10 ảnh hôm nay."), 429

        image_data = image.read()

        if not image_data:
            return jsonify(error="Ảnh trống hoặc không đọc được."), 400

        contents.append(
            types.Part.from_bytes(
                data=image_data,
                mime_type=image.mimetype
            )
        )

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=contents
        )

        session["questions"] = session.get("questions", 0) + 1

        if image:
            session["images"] = session.get("images", 0) + 1

        session.modified = True

        return jsonify(
            answer=response.text or "AI chưa tạo được câu trả lời.",
            questions=session["questions"],
            images=session["images"]
        )

    except Exception as e:
        app.logger.exception("Gemini error")
        return jsonify(error="vanthanh gặp lỗi khi xử lý. Hãy thử lại sau."), 500

@app.errorhandler(413)
def too_large(error):
    return jsonify(error="Ảnh quá lớn. Hãy chọn ảnh nhỏ hơn 60 MB."), 413

if __name__ == "__main__":
    app.run()
