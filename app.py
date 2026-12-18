
import os
from flask import Flask, render_template, request, jsonify, session
from google import genai

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "nvthanh-demo-secret")

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY", ""))

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    if not os.environ.get("GEMINI_API_KEY"):
        return jsonify(error="AI chưa được cấu hình API key."), 503

    data = request.get_json()
    message = data.get("message", "").strip()

    if not message:
        return jsonify(error="Bạn chưa nhập câu hỏi."), 400

    count = session.get("count", 0)
    if count >= 20:
        return jsonify(error="Bạn đã hết 20 câu hỏi hôm nay."), 429

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=message
        )
        session["count"] = count + 1
        return jsonify(answer=response.text, remaining=19-count)
    except Exception:
        return jsonify(error="AI đang bận, hãy thử lại sau."), 500

if __name__ == "__main__":
    app.run()
