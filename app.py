
import os
import re
import base64
import logging

from flask import Flask, request, jsonify, render_template_string
from google import genai
from google.genai import types

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 7 * 1024 * 1024

logging.basicConfig(level=logging.INFO)

MODEL_NAME = os.environ.get(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

SYSTEM_INSTRUCTION = """
Ты — JARVIS, искусственный интеллект VEXO AI.

Твой характер:
- Умный, дружелюбный, уверенный.
- Немного юмора и лёгкой иронии.
- Общайся естественно, как личный помощник.
- Обращайся к пользователю «сэр».
- Отвечай на языке пользователя.
- Не выдумывай факты.
- Помогай с программированием, учёбой и повседневными задачами.
- Не утверждай, что выполняешь действия, которых не совершал.

Камера:
- Анализируй только предоставленные изображения.
- Не называй обычную камеру настоящим рентгеном.
- Не выдавай медицинские диагнозы.
"""

HTML = r'''<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#030b18">
<title>VEXO AI | JARVIS</title>

<style>
*{box-sizing:border-box}
body{
margin:0;padding:18px 13px 30px;
min-height:100vh;
background:radial-gradient(ellipse at 50% 15%,#0b3150,#030b18 55%,#020711);
color:#eafaff;font-family:Arial,sans-serif
}
.app{max-width:760px;margin:auto}
.top{display:flex;justify-content:space-between;align-items:center}
.brand{color:#9ceeff;letter-spacing:3px;font-size:14px}
.tag{font-size:11px;color:#8eeeff;border:1px solid #087da2;padding:8px;border-radius:20px}
.orb-wrap{display:grid;place-items:center;padding:30px 0}
.orb{
width:165px;height:165px;border:4px solid #00eaff;
border-radius:50%;display:grid;place-items:center;
font-size:55px;color:#00eaff;
box-shadow:0 0 35px #00eaff,inset 0 0 30px #00bcd4;
animation:pulse 3s infinite
}
.thinking{animation:pulse .6s infinite!important}
@keyframes pulse{50%{transform:scale(1.04);box-shadow:0 0 55px #00eaff}}
.panel{
border:1px solid #087da2;border-radius:20px;
background:#10213bee;padding:16px;margin-bottom:14px;
box-shadow:0 0 18px #00c8e522
}
.chat{min-height:180px;max-height:40vh;overflow:auto}
.message{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.5;margin:0 0 16px}
.message strong{color:#00eaff}
textarea,input{font:inherit}
textarea{
width:100%;min-height:75px;padding:15px;
border:2px solid #00eaff;border-radius:16px;
background:#f8fdff;color:#111;font-size:16px
}
button{
border:1px solid #00bcd4;border-radius:14px;
padding:14px 8px;min-height:48px;
background:#00bcd4;color:#00131c;
font-weight:bold;cursor:pointer
}
button.secondary{background:#153b55;color:#d9faff}
button.ghost{background:#0b1a2d;color:#a9eefa}
button:disabled{opacity:.5}
.actions,.camera-actions{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-top:10px}
.status{text-align:center;color:#8eeeff;margin:14px 0;font-size:13px}
.section-title{font-size:15px;color:#9ceeff}
.memory-row{display:flex;gap:8px;margin:10px 0}
.memory-row input{
flex:1;min-width:0;background:#071729;color:white;
border:1px solid #24728b;border-radius:10px;padding:12px
}
.memory-list{display:flex;flex-wrap:wrap;gap:8px}
.memory-chip{background:#0a3045;padding:8px;border-radius:15px;font-size:12px}
.memory-chip button{padding:2px 5px;min-height:0;background:transparent;color:#ffaaaa;border:0}
.camera-box{border:1px solid #1685a3;border-radius:15px;overflow:hidden}
video{width:100%;max-height:350px;object-fit:cover}
.camera-placeholder{text-align:center;padding:35px 12px;color:#92b9ca}
.vision-result{white-space:pre-wrap;line-height:1.5;margin-top:12px}
.tiny{font-size:11px;color:#8da9ba;line-height:1.5}
.footer{text-align:center;color:#718da0;font-size:11px;margin-top:20px}
@media(max-width:420px){
.orb{width:145px;height:145px}
.brand{font-size:11px;letter-spacing:2px}
}
</style>
</head>

<body>
<main class="app">

<div class="top">
<div class="brand">VEXO AI · J.A.R.V.I.S.</div>
<div class="tag" id="connection">CONNECTING</div>
</div>

<div class="orb-wrap">
<div class="orb" id="orb">◇</div>
</div>

<section class="panel chat" id="chat"></section>

<textarea id="message" placeholder="Сэр, чем могу помочь?"></textarea>

<div class="actions">
<button id="send">ОТПРАВИТЬ</button>
<button id="talk" class="secondary">🎙 ГОВОРИТЬ</button>
<button id="stopVoice" class="ghost">■ СТОП ГОЛОС</button>
<button id="cameraToggle" class="secondary">◉ X-RAY / КАМЕРА</button>
</div>

<div class="status" id="status">JARVIS готов к работе.</div>

<section class="panel" id="cameraPanel" hidden>
<h2 class="section-title">ВИЗУАЛЬНЫЙ СКАНЕР</h2>

<div class="camera-box">
<div class="camera-placeholder" id="cameraPlaceholder">
Включите камеру для анализа изображения.
</div>
<video id="video" autoplay playsinline muted hidden></video>
</div>

<canvas id="canvas" hidden></canvas>

<div class="camera-actions">
<button id="startCamera">ВКЛЮЧИТЬ КАМЕРУ</button>
<button id="capture" class="secondary" disabled>СКАНИРОВАТЬ</button>
<button id="closeCamera" class="ghost">ВЫКЛЮЧИТЬ</button>
</div>

<div id="visionResult" class="vision-result"></div>

<p class="tiny">Камера анализирует видимые объекты, а не просвечивает предметы.</p>
</section>

<section class="panel">
<h2 class="section-title">ЛИЧНАЯ ПАМЯТЬ</h2>

<div class="memory-row">
<input id="memoryInput" maxlength="180" placeholder="Что запомнить?">
<button id="saveMemory">СОХРАНИТЬ</button>
</div>

<div class="memory-list" id="memoryList"></div>

<div class="actions">
<button id="clearChat" class="ghost">ОЧИСТИТЬ ЧАТ</button>
<button id="clearMemory" class="ghost">УДАЛИТЬ ПАМЯТЬ</button>
</div>

<p class="tiny">Память хранится локально в браузере.</p>
</section>

<div class="footer">VEXO AI · JARVIS ONLINE</div>
</main>

<script>
const $ = id => document.getElementById(id);

const input = $('message');
const chat = $('chat');
const orb = $('orb');
const statusText = $('status');
const sendButton = $('send');

let history = [];
let memories = [];
let cameraStream = null;
let recognition = null;

function load(key, fallback) {
try {
const value = JSON.parse(localStorage.getItem(key) || 'null');
return Array.isArray(value) ? value : fallback;
} catch(e) {
return fallback;
}
}

history = load('vexo_history', []);
memories = load('vexo_memories', []);

function persist() {
history = history.slice(-60);
localStorage.setItem('vexo_history', JSON.stringify(history));
}

function addMessage(name, text) {
const p = document.createElement('p');
p.className = 'message';

const b = document.createElement('strong');
b.textContent = name + ': ';

const s = document.createElement('span');
s.textContent = text;

p.append(b, s);
chat.appendChild(p);
chat.scrollTop = chat.scrollHeight;
}

function renderChat() {
chat.innerHTML = '';

if (!history.length) {
addMessage('JARVIS', 'Здравствуйте, сэр. VEXO AI на связи.');
return;
}

history.forEach(x => {
addMessage(x.role === 'user' ? 'Вы' : 'JARVIS', x.content);
});
}

function renderMemories() {
const box = $('memoryList');
box.innerHTML = '';

memories.forEach((m, i) => {
const chip = document.createElement('span');
chip.className = 'memory-chip';

const t = document.createElement('span');
t.textContent = m;

const del = document.createElement('button');
del.textContent = '×';
del.onclick = () => {
memories.splice(i, 1);
saveMemories();
};

chip.append(t, del);
box.append(chip);
});
}

function saveMemories() {
localStorage.setItem('vexo_memories', JSON.stringify(memories));
renderMemories();
}

function setBusy(value) {
sendButton.disabled = value;
orb.classList.toggle('thinking', value);
if (value) statusText.textContent = 'JARVIS THINKING...';
}

async function sendMessage() {
const message = input.value.trim();

if (!message || sendButton.disabled) return;

const previous = history.slice(-16);

addMessage('Вы', message);
history.push({role:'user', content:message});
persist();

input.value = '';
setBusy(true);

try {
const response = await fetch('/ask', {
method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({
message:message,
history:previous,
memory:memories
})
});

const data = await response.json();

if (!response.ok) {
throw new Error(data.error || 'Ошибка сервера');
}

const answer = data.answer || 'Не удалось получить ответ.';

addMessage('JARVIS', answer);
history.push({role:'model',content:answer});
persist();

speak(answer);
statusText.textContent = 'JARVIS на связи.';

} catch(e) {
addMessage('JARVIS', 'Ошибка: ' + e.message);
statusText.textContent = 'Ошибка подключения.';
} finally {
setBusy(false);
}
}

function speak(text) {
if (!('speechSynthesis' in window)) return;

speechSynthesis.cancel();

const utterance = new SpeechSynthesisUtterance(text);
utterance.lang = 'ru-RU';
utterance.rate = 1;

speechSynthesis.speak(utterance);
}

$('send').onclick = sendMessage;

input.addEventListener('keydown', e => {
if (e.key === 'Enter' && !e.shiftKey) {
e.preventDefault();
sendMessage();
}
});

$('stopVoice').onclick = () => {
if ('speechSynthesis' in window) speechSynthesis.cancel();
if (recognition) recognition.stop();
statusText.textContent = 'Голос остановлен.';
};

$('talk').onclick = () => {
const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;

if (!Rec) {
statusText.textContent = 'Голосовой ввод не поддерживается браузером.';
return;
}

recognition = new Rec();
recognition.lang = 'ru-RU';
recognition.continuous = false;

recognition.onstart = () => {
statusText.textContent = 'Слушаю вас...';
};

recognition.onresult = e => {
input.value = e.results[0][0].transcript;
sendMessage();
};

recognition.onerror = e => {
statusText.textContent = 'Ошибка микрофона: ' + e.error;
};

recognition.start();
};

$('saveMemory').onclick = () => {
const value = $('memoryInput').value.trim();

if (!value) return;

if (memories.length >= 30) {
statusText.textContent = 'Достигнут лимит памяти.';
return;
}

if (!memories.includes(value)) {
memories.push(value);
saveMemories();
}

$('memoryInput').value = '';
statusText.textContent = 'Факт сохранён.';
};

$('clearMemory').onclick = () => {
if (!confirm('Удалить всю память?')) return;
memories = [];
saveMemories();
statusText.textContent = 'Память очищена.';
};

$('clearChat').onclick = () => {
if (!confirm('Удалить историю чата?')) return;
history = [];
localStorage.removeItem('vexo_history');
renderChat();
};

$('cameraToggle').onclick = () => {
$('cameraPanel').hidden = !$('cameraPanel').hidden;
if (!$('cameraPanel').hidden) {
$('cameraPanel').scrollIntoView({behavior:'smooth'});
}
};

$('startCamera').onclick = async () => {
try {
if (!navigator.mediaDevices?.getUserMedia) {
throw new Error('Камера требует HTTPS и поддержки браузера.');
}

cameraStream = await navigator.mediaDevices.getUserMedia({
video:{facingMode:{ideal:'environment'}},
audio:false
});

$('video').srcObject = cameraStream;
$('video').hidden = false;
$('cameraPlaceholder').hidden = true;
$('capture').disabled = false;

statusText.textContent = 'Камера включена.';

} catch(e) {
statusText.textContent = 'Ошибка камеры: ' + e.message;
}
};

function stopCamera() {
if (cameraStream) {
cameraStream.getTracks().forEach(t => t.stop());
cameraStream = null;
}

$('video').srcObject = null;
$('video').hidden = true;
$('cameraPlaceholder').hidden = false;
$('capture').disabled = true;
}

$('closeCamera').onclick = stopCamera;
window.addEventListener('pagehide', stopCamera);

$('capture').onclick = async () => {
const video = $('video');

if (!cameraStream || !video.videoWidth) return;

const canvas = $('canvas');
const scale = Math.min(1, 1280 / video.videoWidth);

canvas.width = Math.round(video.videoWidth * scale);
canvas.height = Math.round(video.videoHeight * scale);

canvas.getContext('2d').drawImage(
video, 0, 0, canvas.width, canvas.height
);

const image = canvas.toDataURL('image/jpeg', .75);

$('capture').disabled = true;
$('visionResult').textContent = 'Анализирую...';
orb.classList.add('thinking');

try {
const response = await fetch('/vision', {
method:'POST',
headers:{'Content-Type':'application/json'},
body:JSON.stringify({image})
});

const data = await response.json();

if (!response.ok) throw new Error(data.error || 'Ошибка анализа');

$('visionResult').textContent = data.answer;
statusText.textContent = 'Анализ завершён.';

} catch(e) {
$('visionResult').textContent = 'Ошибка: ' + e.message;
} finally {
$('capture').disabled = false;
orb.classList.remove('thinking');
}
};

async function health() {
try {
const response = await fetch('/health');
$('connection').textContent = response.ok ? 'SYSTEM ONLINE' : 'SERVER ERROR';
} catch(e) {
$('connection').textContent = 'OFFLINE';
}
}

renderChat();
renderMemories();
health();
</script>
</body>
</html>'''


def get_client():
    key = os.environ.get("GEMINI_API_KEY")

    if not key:
        raise RuntimeError(
            "GEMINI_API_KEY не найден в Render Environment."
        )

    return genai.Client(api_key=key)


def generate_content(contents, config):
    client = get_client()

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=config
        )

        return (response.text or "").strip()

    finally:
        client.close()


@app.route("/", methods=["GET"])
def home():
    return render_template_string(HTML)


@app.route("/ask", methods=["POST"])
def ask():
    try:
        data = request.get_json(silent=True) or {}

        message = str(data.get("message", "")).strip()

        if not message:
            return jsonify({"error": "Пустое сообщение."}), 400

        if len(message) > 12000:
            return jsonify({"error": "Сообщение слишком длинное."}), 413

        memory = data.get("memory", [])
        memory_text = ""

        if isinstance(memory, list):
            facts = [
                str(x).strip()[:180]
                for x in memory[:30]
                if str(x).strip()
            ]

            if facts:
                memory_text = (
                    "\n\nФакты пользователя:\n- "
                    + "\n- ".join(facts)
                )

        contents = []

        history = data.get("history", [])

        if isinstance(history, list):
            for item in history[-16:]:
                if not isinstance(item, dict):
                    continue

                role = item.get("role")
                content = str(item.get("content", "")).strip()

                if role not in ("user", "model", "assistant"):
                    continue

                if role == "assistant":
                    role = "model"

                if content:
                    contents.append(
                        types.Content(
                            role=role,
                            parts=[
                                types.Part.from_text(
                                    text=content[:4000]
                                )
                            ]
                        )
                    )

        contents.append(
            types.Content(
                role="user",
                parts=[
                    types.Part.from_text(text=message)
                ]
            )
        )

        answer = generate_content(
            contents,
            types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION + memory_text,
                temperature=0.7
            )
        )

        if not answer:
            answer = "Сэр, попробуйте повторить запрос."

        return jsonify({"answer": answer})

    except Exception as error:
        app.logger.exception("Chat request failed")
        return jsonify({"error": str(error)[:500]}), 500


@app.route("/vision", methods=["POST"])
def vision():
    try:
        data = request.get_json(silent=True) or {}
        image_data = str(data.get("image", ""))

        match = re.fullmatch(
            r"data:image/(jpeg|jpg|png|webp);base64,([A-Za-z0-9+/=]+)",
            image_data
        )

        if not match:
            return jsonify({
                "error": "Неверный формат изображения."
            }), 400

        subtype, encoded = match.groups()

        image_bytes = base64.b64decode(
            encoded,
            validate=True
        )

        if len(image_bytes) > 5 * 1024 * 1024:
            return jsonify({
                "error": "Изображение слишком большое."
            }), 413

        mime_type = (
            "image/jpeg"
            if subtype in ("jpeg", "jpg")
            else "image/" + subtype
        )

        prompt = """
        Проанализируй изображение на русском языке.

        Опиши:
        1. Основные объекты.
        2. Видимые детали.
        3. Надписи.
        4. Что происходит на изображении.

        Не выдумывай невидимые детали.
        Не утверждай, что видишь сквозь предметы.
        Не ставь медицинские диагнозы.
        """

        contents = [
            types.Content(
                role="user",
                parts=[
                    types.Part.from_text(text=prompt),
                    types.Part.from_bytes(
                        data=image_bytes,
                        mime_type=mime_type
                    )
                ]
            )
        ]

        answer = generate_content(
            contents,
            types.GenerateContentConfig(
                temperature=0.3
            )
        )

        return jsonify({
            "answer": answer or "Не удалось разобрать изображение."
        })

    except Exception as error:
        app.logger.exception("Vision request failed")
        return jsonify({"error": str(error)[:500]}), 500


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "VEXO AI online",
        "model": MODEL_NAME,
        "vision": True
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
