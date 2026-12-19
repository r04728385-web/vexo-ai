
import os
from flask import Flask, request, jsonify, render_template_string
from openai import OpenAI

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>J.A.R.V.I.S.</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    background: #050b18;
    color: #00eaff;
    font-family: Arial, sans-serif;
    text-align: center;
    padding: 20px;
}
h1 {
    font-size: 42px;
    letter-spacing: 5px;
    margin-top: 45px;
    text-shadow: 0 0 20px #00eaff;
}
.subtitle { color: #8adfff; }
.arc {
    width: 150px;
    height: 150px;
    border: 3px solid #00eaff;
    border-radius: 50%;
    margin: 35px auto;
    display: grid;
    place-items: center;
    box-shadow: 0 0 30px #007caa;
    animation: pulse 2s infinite;
}
.arc span { font-size: 48px; }
@keyframes pulse {
    50% { box-shadow: 0 0 55px #00eaff; }
}
#chat {
    background: #101f38;
    border: 1px solid #087baf;
    border-radius: 15px;
    padding: 18px;
    height: 300px;
    overflow-y: auto;
    text-align: left;
    margin: 20px auto;
    max-width: 650px;
    color: white;
}
input {
    width: 100%;
    max-width: 650px;
    padding: 17px;
    border-radius: 12px;
    border: 2px solid #00eaff;
    font-size: 16px;
}
button {
    background: #00bcd4;
    color: #00121c;
    border: none;
    border-radius: 10px;
    padding: 15px 25px;
    margin: 8px;
    font-weight: bold;
    font-size: 16px;
}
button:active { transform: scale(.96); }
</style>
</head>
<body>

<h1>J.A.R.V.I.S.</h1>
<p class="subtitle">JUST A RATHER VERY INTELLIGENT SYSTEM</p>

<div class="arc"><span>◈</span></div>

<div id="chat">
<p><b>JARVIS:</b> Добрый день, сэр. Я готов к работе.</p>
</div>

<input id="msg" placeholder="Сэр, чем могу помочь?">

<br>
<button onclick="send()">ОТПРАВИТЬ</button>
<button onclick="listen()">🎙 ГОВОРИТЬ</button>

<script>
async function send() {
    const input = document.getElementById("msg");
    const chat = document.getElementById("chat");
    const message = input.value.trim();

    if (!message) return;

    chat.innerHTML += "<p><b>Вы:</b> " + escapeHTML(message) + "</p>";
    input.value = "";
    chat.innerHTML += "<p id='loading'>JARVIS: Думаю, сэр...</p>";

    try {
        const response = await fetch("/ask", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({message})
        });

        const data = await response.json();
        document.getElementById("loading")?.remove();

        if (!response.ok) throw new Error(data.error || "Ошибка сервера");

        chat.innerHTML += "<p><b>JARVIS:</b> " + escapeHTML(data.answer) + "</p>";

        if ("speechSynthesis" in window) {
            speechSynthesis.cancel();
            const speech = new SpeechSynthesisUtterance(data.answer);
            speech.lang = "ru-RU";
            speech.rate = 1;
            speechSynthesis.speak(speech);
        }
    } catch (error) {
        document.getElementById("loading")?.remove();
        chat.innerHTML += "<p><b>JARVIS:</b> " + escapeHTML(error.message) + "</p>";
    }

    chat.scrollTop = chat.scrollHeight;
}

function escapeHTML(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

function listen() {
    const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!Speech) {
        alert("Голосовой ввод не поддерживается этим браузером.");
        return;
    }

    const recognition = new Speech();
    recognition.lang = "ru-RU";
    recognition.onresult = event => {
        document.getElementById("msg").value =
            event.results[0][0].transcript;
        send();
    };
    recognition.start();
}
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/ask", methods=["POST"])
def ask():
    try:
        message = request.json.get("message", "").strip()

        if not message:
            return jsonify({"error": "Введите сообщение"}), 400

        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            return jsonify({"error": "API key is missing"}), 500

        client = OpenAI(api_key=api_key)

        response = client.responses.create(
            model="gpt-4.1-mini",
            instructions=(
                "You are JARVIS, a highly intelligent, witty, "
                "polite and helpful personal AI assistant. "
                "Speak Russian unless the user asks otherwise. "
                "Address the user respectfully as сэр. "
                "Be friendly, clever and concise."
            ),
            input=message
        )

        return jsonify({"answer": response.output_text})

    except Exception as e:
        app.logger.exception("JARVIS ERROR")
        return jsonify({"error": str(e)}), 500

@app.route("/health")
def health():
    return jsonify({"status": "JARVIS online"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
