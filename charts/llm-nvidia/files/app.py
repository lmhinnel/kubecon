from flask import Flask, request, jsonify
import requests
import os

app = Flask(__name__)

NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY", "")
NVIDIA_MODEL = os.environ.get("NVIDIA_MODEL", "minimaxai/minimax-m3")
NVIDIA_ENDPOINT = os.environ.get("NVIDIA_ENDPOINT", "https://integrate.api.nvidia.com/v1/chat/completions")
NVIDIA_MAX_TOKENS = int(os.environ.get("NVIDIA_MAX_TOKENS", "8192"))
NVIDIA_TEMPERATURE = float(os.environ.get("NVIDIA_TEMPERATURE", "1.00"))
NVIDIA_TOP_P = float(os.environ.get("NVIDIA_TOP_P", "0.95"))


@app.route("/chat", methods=["POST"])
def chat():
    user_message = request.json.get("message", "")

    headers = {
        "Authorization": f"Bearer {NVIDIA_API_KEY}",
        "Accept": "application/json",
    }

    payload = {
        "model": NVIDIA_MODEL,
        "messages": [{"role": "user", "content": user_message}],
        "max_tokens": NVIDIA_MAX_TOKENS,
        "temperature": NVIDIA_TEMPERATURE,
        "top_p": NVIDIA_TOP_P,
        "stream": False,
    }

    try:
        resp = requests.post(NVIDIA_ENDPOINT, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        reply = data["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        return jsonify({"error": str(e)}), 502

    return jsonify({"response": reply})


@app.route("/healthz", methods=["GET"])
def healthz():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
