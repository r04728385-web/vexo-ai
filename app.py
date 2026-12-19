import os
import logging
from flask import Flask, request, jsonify, render_template_string
from google import genai
from google.genai import types

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

MODEL_NAME = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

HTML = r"""
<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>J.A.R.V.I.S.</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0; min-height: 100vh; padding: 22px 14px;
      background: radial-gradient(circle at 50% 25%, #092b45 0, #030b18 48%, #020711 100%);
      color: #eafaff; font-family: Arial, sans-serif;
      display: flex; justify-content: center;
    }
    .app { width: 100%; max-width: 720px; }
    .heading { text-align: center; color: #8eeeff; letter-spacing: 3px; font-size: 15px; margin: 8px 0 28px; }
    .orb {
      width: 190px; height: 190px; margin: 0 auto 28px; border-radius: 50%;
      border: 5px solid #00eaff; display: grid; place-items: center;
      box-shadow: 0 0 22px #00eaff, inset 0 0 30px #00bcd4;
      color: #00eaff; font-size: 48px; animation: pulse 3s infinite ease-in-out;
    }
    @keyframes pulse { 50% { box-shadow: 0 0 42px #00eaff, inset 0 0 45px #00bcd4; } }
    .chat {
      min-height: 270px; max-height: 48vh; overflow-y: auto; padding: 20px;
      border: 1px solid #087da2; border-radius: 24px; background: #10213b;
      box-shadow: 0 0 18px #00c8e533; margin-bottom: 18px;
    }
    .message { white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.5; margin: 0 0 18px; font-size: 17px; }
    .message strong { color: #00eaff; }
    textarea {
      width: 100%; min-height: 72px; resize: vertical; border: 3px solid #00eaff;
      border-radius: 18px; padding: 18px; font-size: 17px; outline: none;
      background: #f8fdff; color: #101820;
    }
    .buttons { display: flex; gap: 12px; margin-top: 12px; }
    button {
      flex: 1; border: 0; border-radius: 16px; padding: 17px 10px;
      background: #00bcd4; color: #00131c; font-weight: bold; font-size: 15px;
      cursor: pointer;
    }
    button:disabled { opacity: .55; cursor: wait; }
    .secondary { background: #153b55; color: #d9faff; border: 1px solid #00bcd4; }
    .status { min-height: 22px; color: #8eeeff; text-align: center; margin: 12px 0; font-size: 13px; }
    .hint { text-align: center; color: #91a9bb; font-size: 12px; margin-top: 14px; }
    @media (max-width: 420px) {
      .orb { width: 155px; height: 155px; }
      .buttons { flex-wrap: wrap; }
      button { min-width: 42%; }
    }
  </style>
</head>
<body>
<main class="app">
  <div class="heading">JUST A RATHER VERY INTELLIGENT SYSTEM</div>
  <div class="orb" aria-label="JARVIS">◇</div>
  <section id="chat" class="chat" aria-live="polite"></section>
  <textarea id="message" placeholder="Сэр, чем могу помочь?" rows="2"></textarea>
  <div class="buttons">
    <button id="send">ОТПРАВИТЬ</button>
    <button id="talk" class="secondary">🎙 ГОВОРИТЬ</button>
    <button id="clear" class="secondary">ОЧИСТИТЬ ПАМЯТЬ</button>
  </div>
  <div id="status" class="status">JARVIS готов к работе.</div>
  <div class="hint">История хранится в этом браузере на этом устройстве.</div>
</main>

<script>
const input = document.getElementById("message");
const chat = document.getElementById("chat");
const sendButton = document.getElementById("send");
const statusText = document.getElementById("status");
const talkButton = document.getElementById("talk");
const clearButton = document.getElementById("clear");

let history = [];
try {
  history = JSON.parse(localStorage.getItem("jarvis_history") || "[]");
  if (!Array.isArray(history)) history = [];
} catch (e) {
  history = [];
}

function saveHistory() {
  // Keep the most recent 40 messages in this browser.
  history = history.slice(-40);
  localStorage.setItem("jarvis_history", JSON.stringify(history));
}

function addMessage(name, text) {
  const p = document.createElement("p");
  p.className = "message";
  const strong = document.createElement("strong");
  strong.textContent = name + ": ";
  const span = document.createElement("span");
  span.textContent = text;
  p.appendChild(strong);
  p.appendChild(span);
  chat.appendChild(p);
  chat.scrollTop = chat.scrollHeight;
}

function renderHistory() {
  chat.innerHTML = "";
  if (history.length === 0) {
    addMessage("JARVIS", "Добрый день, сэр. Я готов к работе. Чем могу помочь?");
    return;
  }
  history.forEach(item => {
    addMessage(item.role === "user" ? "Вы" : "JARVIS", item.content);
  });
}

async function sendMessage() {
  const message = input.value.trim();
  if (!message || sendButton.disabled) return;

  const previousHistory = history.slice(-20);
  addMessage("Вы", message);
  history.push({role: "user", content: message});
  saveHistory();
  input.value = "";
  sendButton.disabled = true;
  statusText.textContent = "JARVIS думает...";

  try {
    const response = await fetch("/ask", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({message: message, history: previousHistory})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Ошибка сервера");

    const answer = data.answer || "Сэр, я не получил текстовый ответ.";
    addMessage("JARVIS", answer);
    history.push({role: "model", content: answer});
    saveHistory();
    speak(answer);
    statusText.textContent = "JARVIS на связи.";
  } catch (error) {
    addMessage("JARVIS", "Ошибка: " + error.message);
    statusText.textContent = "Не удалось получить ответ.";
  } finally {
    sendButton.disabled = false;
    input.focus();
  }
}

function speak(text) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "ru-RU";
  utterance.rate = 1;
  window.speechSynthesis.speak(utterance);
}

sendButton.addEventListener("click", sendMessage);
input.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendMessage();
  }
});

clearButton.addEventListener("click", () => {
  if (!confirm("Удалить сохранённую историю JARVIS на этом устройстве?")) return;
  history = [];
  localStorage.removeItem("jarvis_history");
  renderHistory();
  statusText.textContent = "Память очищена.";
});

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
talkButton.addEventListener("click", () => {
  if (!Recognition) {
    statusText.textContent = "Голосовой ввод не поддерживается этим браузером.";
    return;
  }
  const recognition = new Recognition();
  recognition.lang = "ru-RU";
  recognition.continuous = false;
  recognition.interimResults = false;
  recognition.onstart = () => statusText.textContent = "Слушаю вас...";
  recognition.onresult = event => {
    input.value = event.results[0][0].transcript;
    sendMessage();
  };
  recognition.onerror = event => statusText.textContent = "Ошибка микрофона: " + event.error;
  recognition.onend = () => {
    if (statusText.textContent === "Слушаю вас...") statusText.textContent = "JARVIS готов.";
  };
  recognition.start();
});

renderHistory();
</script>
</body>
</html>
"""

SYSTEM_INSTRUCTION = """
Ты — JARVIS, личный виртуальный помощник в стиле высокотехнологичного ассистента.
Отвечай на русском, если пользователь пишет по-русски; подстраивайся под язык пользователя.
Будь вежливым, дружелюбным, умным, кратким и иногда используй лёгкий уместный юмор.
Не утверждай, что можешь выполнять действия на устройстве, если у тебя нет такой возможности.
Если не знаешь ответа, честно скажи об этом.
"""


@app.route("/", methods=["GET"])
def home():
    return render_template_string(HTML)


@app.route("/ask", methods=["POST"])
def ask():
    try:
        data = request.get_json(silent=True) or {}
        message = str(data.get("message", "")).strip()
        history = data.get("history", [])

        if not message:
            return jsonify({"error": "Пустое сообщение"}), 400

        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return jsonify({"error": "Не найден GEMINI_API_KEY в Render Environment"}), 500

        contents = []
        if isinstance(history, list):
            for item in history[-20:]:
                if not isinstance(item, dict):
                    continue
                role = item.get("role")
                text = str(item.get("content", "")).strip()
                if not text:
                    continue
                if role == "assistant":
                    role = "model"
                if role not in ("user", "model"):
                    continue
                contents.append(
                    types.Content(
                        role=role,
                        parts=[types.Part.from_text(text=text)]
                    )
                )

        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=message)]
            )
        )

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.8
            )
        )

        answer = (response.text or "").strip()
        if not answer:
            answer = "Сэр, сейчас мне не удалось сформировать ответ. Попробуйте ещё раз."

        return jsonify({"answer": answer})

    except Exception as error:
        app.logger.exception("JARVIS request failed")
        return jsonify({"error": str(error)}), 500


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "JARVIS online", "model": MODEL_NAME})


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
