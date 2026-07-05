from flask import Flask, request, jsonify
from mistralai.client import Mistral
import os

app = Flask(__name__)

MISTRAL_API_KEY = os.environ.get("MISTRAL_API_KEY", "")
MISTRAL_AGENT_ID = os.environ.get("MISTRAL_AGENT_ID", "ag_019f31e91bd8714a8cc44c8e6be204f7")
MISTRAL_AGENT_VERSION = int(os.environ.get("MISTRAL_AGENT_VERSION", "0"))

client = Mistral(api_key=MISTRAL_API_KEY)


def extract_reply(response):
    for item in reversed(getattr(response, "outputs", None) or []):
        content = getattr(item, "content", None)
        if isinstance(content, str) and content:
            return content
        if isinstance(content, list):
            text = "".join(getattr(chunk, "text", "") for chunk in content)
            if text:
                return text
    return str(response)


@app.route("/chat", methods=["POST"])
def chat():
    user_message = request.json.get("message", "")
    inputs = [{"role": "user", "content": user_message}]

    try:
        response = client.beta.conversations.start(
            agent_id=MISTRAL_AGENT_ID,
            agent_version=MISTRAL_AGENT_VERSION,
            inputs=inputs,
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 502

    return jsonify({"response": extract_reply(response)})


@app.route("/healthz", methods=["GET"])
def healthz():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
