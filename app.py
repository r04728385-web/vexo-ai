
import os
from flask import Flask, request, jsonify, render_template_string
from google import genai

app = Flask(__name__)

HTML = r"""
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>J.A.R.V.I.S.</title>

<style>
* {
    box-sizing: border-box;
}

body {
    margin: 0;
    min-height: 100vh;
    background: #030b18;
    color: #00eaff;
    font-family: Arial, sans-serif;
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 20px;
}

.container {
    width: 100%;
    max-width: 650px;
    text-align: center;
}

h1 {
    font-size: 30px;
    letter-spacing: 7px;
    text-shadow: 0 0 15px #00eaff;
}

.subtitle {
    color: #91cfff;
    font-size: 13px;
    letter-spacing: 3px;
    margin-bottom: 35px;
}

.orb {
    width: 230px;
    height: 230px;
    border: 4px solid #00eaff;
    border-radius: 50%;
    margin: 35px auto 60px;
    display: flex;
    justify-content: center;
    align-items: center;
    box-shadow: 0 0 25px #00eaff,
                inset 0 0 25px #00eaff;
    animation: pulse 3s infinite;
}

.orb span {
    font-size: 55px;
    text-shadow: 0 0 20px #00eaff;
}

@keyframes pulse {
    0%, 100% {
        box-shadow: 0 0 20px #00eaff,
                    inset 0 0 15px #00eaff;
    }
    50% {
        box-shadow: 0 0 55px #00eaff,
                    inset 0 0 35px #00eaff;
    }
}

.chat {
    background: #10213c;
    border: 1px solid #087fae;
    border-radius: 22px;
    padding: 25px;
    min-height: 230px;
    max-height: 350px;
    overflow-y: auto;
    text-align: left;
    color: white;
    box-shadow: 0 0 15px #003b65;
    margin-bottom: 30px;
}

.message {
    margin-bottom: 20px;
    line-height: 1.5;
    overflow-wrap: anywhere;
}

.message strong {
    color: #00eaff;
}

.input {
    width: 100%;
    padding: 20px;
    border: 2px solid #00eaff;
    border-radius: 18px;
    outline: none;
    font-size: 17px;
    background: white;
    color: #111;
}

.buttons {
    display: flex;
    gap: 15px;
    margin-top: 15px;
}

button {
    flex: 1;
    padding: 20px 10px;
    border: none;
    border-radius: 15px;
    background: #00bcd4;
    color: #00121c;
    font-size: 16px;
    font-weight: bold;
    cursor: pointer;
}

button:active {
    background: #00eaff;
    transform: scale(0.97);
}

button:disabled {
    opacity: 0.5;
}

.status {
    margin-top: 25px;
    color: #7abed8;
    font-size: 13px;
}

@media(max-width: 450px) {
    .orb {
        width: 190px;
        height: 190px;
    }
    .buttons {
        gap: 10px;
    }
    button {
        font-size: 13px;
    }
}
</style>
</head>

<body>
<div class="container">

    <h1>J.A.R.V.I.S.</h1>
    <div class="subtitle">
        JUST A RATHER VERY INTELLIGENT SYSTEM
    </div>

    <div class="orb">
        <span>◈</span>
    </div>

    <div class="chat" id="chat">
        <div class="message">
            <strong>JARVIS:</strong>
            Добрый день, сэр. Я готов к работе.
        </div>
    </div>

    <input
        class="input"
        id="message"
        type="text"
        placeholder="Сэр, чем могу помочь?"
        autocomplete="off"
    >

    <div class="buttons">
        <button id="send" onclick="sendMessage()">
            ОТПРАВИТЬ
        </button>

        <button id="voice" onclick="startVoice()">
            🎙️ ГОВОРИТЬ
        </button>
    </div>

    <div class="status" id="status">
        JARVIS SYSTEM ONLINE
    </div>

</div>

<script>
const input = document.getElementById("message");
const chat = document.getElementById("chat");
const statusText = document.getElementById("status");
const sendButton = document.getElementById("send");

function addMessage(name, text) {
    const div = document.createElement("div");
    div.className = "message";

    const strong = document.createElement("strong");
    strong.textContent = name + ": ";

    const content = document.createElement("span");
    content.textContent = text;

    div.appendChild(strong);
    div.appendChild(content);
    chat.appendChild(div);

    chat.scrollTop = chat.scrollHeight;
}

async function sendMessage() {
    const message = input.value.trim();

    if (!message) return;

    addMessage("ВЫ", message);
    input.value = "";

    sendButton.disabled = true;
    statusText.textContent = "JARVIS THINKING...";

    try {
        const response = await fetch("/ask", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Ошибка сервера");
        }

        addMessage("JARVIS", data.answer);
        speak(data.answer);

        statusText.textContent = "JARVIS SYSTEM ONLINE";

    } catch (error) {
        addMessage("JARVIS", "Ошибка: " + error.message);
        statusText.textContent = "CONNECTION ERROR";
    } finally {
        sendButton.disabled = false;
    }
}

input.addEventListener("keydown", function(event) {
    if (event.key === "Enter") {
        sendMessage();
    }
});

function speak(text) {
    if (!("speechSynthesis" in window)) return;

    window.speechSynthesis.cancel();

    const speech = new SpeechSynthesisUtterance(text);
    speech.lang = "ru-RU";
    speech.rate = 1;
    speech.pitch = 0.9;

    window.speechSynthesis.speak(speech);
}

function startVoice() {
    const Recognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    if (!Recognition) {
        statusText.textContent =
            "Голосовой ввод не поддерживается браузером";
        return;
    }

    const recognition = new Recognition();

    recognition.lang = "ru-RU";
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onstart = function() {
        statusText.textContent = "JARVIS LISTENING...";
    };

    recognition.onresult = function(event) {
        input.value =
            event.results[0][0].transcript;

        sendMessage();
    };

    recognition.onerror = function(event) {
        statusText.textContent =
            "Ошибка микрофона: " + event.error;
    };

    recognition.onend = function() {
        if (statusText.textContent === "JARVIS LISTENING...") {
            statusText.textContent = "JARVIS SYSTEM ONLINE";
        }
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
        data = request.get_json(silent=True) or {}
        message = str(data.get("message", "")).strip()

        if not message:
            return jsonify({"error": "Пустое сообщение"}), 400

        api_key = os.environ.get("GEMINI_API_KEY")

        if not api_key:
            return jsonify({
                "error": "Gemini API key not found"
            }), 500

        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",.
            contents=(
                "You are JARVIS, a highly intelligent personal assistant. "
                "Be polite, friendly, clever and helpful. "
                "Speak Russian unless the user speaks another language. "
                "Address the user respectfully. "
                "User message: " + message
            )
        )

        answer = response.text

        if not answer:
            answer = "Сэр, я не смог сформировать ответ."

        return jsonify({"answer": answer})

    except Exception as e:
        app.logger.exception("JARVIS ERROR")
        return jsonify({"error": str(e)}), 500


@app.route("/health")
def health():
    return jsonify({"status": "JARVIS online"})


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
