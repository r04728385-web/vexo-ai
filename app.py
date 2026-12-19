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

MODEL_NAME = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

HTML = r'''<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#030b18"><title>VEXO AI • JARVIS</title>
<style>
:root{--cyan:#00eaff;--blue:#10213b;--muted:#91a9bb;--line:#087da2}*{box-sizing:border-box}
body{margin:0;min-height:100vh;padding:18px 13px 30px;background:radial-gradient(ellipse at 50% 15%,#0b3150 0,#030b18 48%,#020711 100%);color:#eafaff;font-family:Arial,sans-serif}
.app{width:100%;max-width:760px;margin:auto}.top{display:flex;align-items:center;justify-content:space-between;gap:10px}.brand{color:#9ceeff;letter-spacing:3px;font-size:14px}.tag{font-size:11px;color:#8ba7bb;border:1px solid #164d69;padding:7px 10px;border-radius:20px}
.orb-wrap{display:grid;place-items:center;padding:22px 0 26px}.orb{width:174px;height:174px;border-radius:50%;border:4px solid var(--cyan);display:grid;place-items:center;color:var(--cyan);font-size:50px;position:relative;box-shadow:0 0 24px #00eaff, inset 0 0 28px #00bcd4;animation:pulse 3s ease-in-out infinite}.orb:before,.orb:after{content:"";position:absolute;inset:13px;border:1px solid #00eaff88;border-radius:50%;animation:spin 9s linear infinite}.orb:after{inset:28px;border-style:dashed;animation-direction:reverse;animation-duration:14s}.orb.thinking{animation:pulse .65s ease-in-out infinite}@keyframes pulse{50%{box-shadow:0 0 48px #00eaff,inset 0 0 48px #00bcd4;transform:scale(1.025)}}@keyframes spin{to{transform:rotate(360deg)}}
.panel{border:1px solid var(--line);border-radius:22px;background:#10213bee;box-shadow:0 0 18px #00c8e533;padding:17px;margin-bottom:14px}.chat{min-height:190px;max-height:38vh;overflow:auto}.message{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.52;margin:0 0 17px;font-size:16px}.message strong{color:var(--cyan)}.message:last-child{margin-bottom:0}
textarea,input{font:inherit}textarea{width:100%;min-height:70px;resize:vertical;border:2px solid var(--cyan);border-radius:17px;padding:16px;background:#f8fdff;color:#101820;font-size:16px;outline:none}
button{border:1px solid #00bcd4;border-radius:15px;padding:14px 12px;background:#00bcd4;color:#00131c;font-weight:bold;font-size:14px;cursor:pointer;min-height:48px}button.secondary{background:#153b55;color:#d9faff}button.ghost{background:#0b1a2d;color:#a9eefa}button:disabled{opacity:.5;cursor:wait}.actions{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}.actions .wide{grid-column:1/-1}.status{text-align:center;min-height:22px;color:#8eeeff;font-size:13px;margin:12px 0}.section-title{font-size:15px;letter-spacing:1px;color:#9ceeff;margin:0 0 12px}.memory-row{display:flex;gap:8px;margin:9px 0}.memory-row input{flex:1;min-width:0;border:1px solid #24728b;border-radius:11px;background:#071729;color:#eafaff;padding:12px}.memory-list{display:flex;flex-wrap:wrap;gap:7px;margin-top:10px}.memory-chip{display:flex;align-items:center;gap:8px;background:#0a3045;border:1px solid #17617a;border-radius:18px;padding:7px 10px;font-size:12px}.memory-chip button{min-height:0;padding:2px 5px;border:0;background:transparent;color:#ffb8b8;font-size:15px}
.camera-box{position:relative;overflow:hidden;border:1px solid #1685a3;border-radius:17px;background:#020914;min-height:190px}.camera-box video{width:100%;display:block;max-height:360px;object-fit:cover}.scanline{position:absolute;left:0;right:0;top:0;height:3px;background:#00eaff;box-shadow:0 0 18px #00eaff;animation:scan 2.6s linear infinite;pointer-events:none;display:none}.camera-box.active .scanline{display:block}@keyframes scan{from{top:0}to{top:100%}}.camera-placeholder{padding:30px 14px;text-align:center;color:#92b9ca;font-size:14px}.vision-result{white-space:pre-wrap;line-height:1.5;font-size:14px;margin-top:12px}.camera-actions{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-top:10px}.tiny{font-size:11px;color:#8da9ba;line-height:1.45}.footer{text-align:center;color:#718da0;font-size:11px;margin-top:18px}
@media(max-width:420px){.orb{width:150px;height:150px}.brand{font-size:11px;letter-spacing:2px}.panel{padding:14px}.actions{gap:8px}button{font-size:13px}}
</style></head><body><main class="app">
<div class="top"><div class="brand">VEXO AI · J.A.R.V.I.S.</div><div class="tag" id="connection">ПРОВЕРКА СВЯЗИ</div></div>
<div class="orb-wrap"><div class="orb" id="orb" aria-label="Реактор JARVIS">◇</div></div>
<section class="panel chat" id="chat" aria-live="polite"></section>
<textarea id="message" rows="2" placeholder="Сэр, чем могу помочь?"></textarea>
<div class="actions"><button id="send">ОТПРАВИТЬ</button><button id="talk" class="secondary">🎙 ГОВОРИТЬ</button><button id="stopVoice" class="ghost">■ ОСТАНОВИТЬ ГОЛОС</button><button id="cameraToggle" class="secondary">◉ X-RAY / КАМЕРА</button></div>
<div id="status" class="status">JARVIS готов к работе.</div>
<section class="panel" id="cameraPanel" hidden><h2 class="section-title">ВИЗУАЛЬНЫЙ СКАНЕР</h2><div class="camera-box" id="cameraBox"><div class="camera-placeholder" id="cameraPlaceholder">Нажмите «ВКЛЮЧИТЬ КАМЕРУ», чтобы проанализировать предмет или сцену.</div><video id="video" autoplay playsinline muted hidden></video><div class="scanline"></div></div><canvas id="canvas" hidden></canvas><div class="camera-actions"><button id="startCamera">ВКЛЮЧИТЬ КАМЕРУ</button><button id="capture" class="secondary" disabled>СКАНИРОВАТЬ</button><button id="closeCamera" class="ghost">ВЫКЛЮЧИТЬ КАМЕРУ</button></div><div id="visionResult" class="vision-result"></div><p class="tiny">Это анализ изображения камерой, а не настоящее рентгеновское сканирование. Не используйте результат для медицинских или иных критически важных решений.</p></section>
<section class="panel"><h2 class="section-title">ЛИЧНАЯ ПАМЯТЬ</h2><div class="memory-row"><input id="memoryInput" maxlength="180" placeholder="Например: меня зовут Алексей"><button id="saveMemory">СОХРАНИТЬ</button></div><div class="memory-list" id="memoryList"></div><div class="actions"><button id="clearChat" class="ghost">ОЧИСТИТЬ ЧАТ</button><button id="clearMemory" class="ghost">УДАЛИТЬ ПАМЯТЬ</button></div><p class="tiny">Память и история хранятся в локальном хранилище этого браузера на этом устройстве. Не сохраняйте здесь пароли и секретные данные.</p></section>
<div class="footer">VEXO AI · Виртуальный помощник. Доступ к камере и микрофону предоставляется только после вашего разрешения.</div>
</main>
<script>
const $=id=>document.getElementById(id);const input=$('message'),chat=$('chat'),orb=$('orb'),statusText=$('status'),sendButton=$('send');
let history=[],memories=[],cameraStream=null;
try{history=JSON.parse(localStorage.getItem('vexo_history')||'[]');if(!Array.isArray(history))history=[];}catch(e){history=[];}
try{memories=JSON.parse(localStorage.getItem('vexo_memories')||'[]');if(!Array.isArray(memories))memories=[];}catch(e){memories=[];}
function persist(){history=history.slice(-60);localStorage.setItem('vexo_history',JSON.stringify(history));}
function addMessage(name,text){const p=document.createElement('p');p.className='message';const b=document.createElement('strong');b.textContent=name+': ';const s=document.createElement('span');s.textContent=text;p.append(b,s);chat.appendChild(p);chat.scrollTop=chat.scrollHeight;}
function renderChat(){chat.innerHTML='';if(!history.length){addMessage('JARVIS','Здравствуйте, сэр. VEXO AI на связи. Готов помочь.');return;}history.forEach(x=>addMessage(x.role==='user'?'Вы':'JARVIS',x.content));}
function renderMemories(){const box=$('memoryList');box.innerHTML='';memories.forEach((m,i)=>{const chip=document.createElement('span');chip.className='memory-chip';const t=document.createElement('span');t.textContent=m;const del=document.createElement('button');del.textContent='×';del.title='Удалить';del.onclick=()=>{memories.splice(i,1);saveMemories();};chip.append(t,del);box.append(chip);});if(!memories.length){const t=document.createElement('span');t.className='tiny';t.textContent='Пока нет сохранённых фактов.';box.append(t);}}
function saveMemories(){localStorage.setItem('vexo_memories',JSON.stringify(memories));renderMemories();}
function setBusy(on){sendButton.disabled=on;orb.classList.toggle('thinking',on);if(on)statusText.textContent='JARVIS анализирует запрос...';}
async function sendMessage(){const message=input.value.trim();if(!message||sendButton.disabled)return;const previous=history.slice(-16);addMessage('Вы',message);history.push({role:'user',content:message});persist();input.value='';setBusy(true);try{const r=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message,history:previous,memory:memories})});const data=await r.json();if(!r.ok)throw new Error(data.error||'Ошибка сервера');const answer=data.answer||'Сэр, не удалось сформировать ответ.';addMessage('JARVIS',answer);history.push({role:'model',content:answer});persist();speak(answer);statusText.textContent='JARVIS на связи.';}catch(e){addMessage('JARVIS','Ошибка: '+e.message);statusText.textContent='Не удалось получить ответ.';}finally{setBusy(false);input.focus();}}
function speak(text){if(!('speechSynthesis'in window))return;window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang='ru-RU';u.rate=1;window.speechSynthesis.speak(u);}
$('send').onclick=sendMessage;input.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();sendMessage();}});
$('stopVoice').onclick=()=>{if('speechSynthesis'in window)window.speechSynthesis.cancel();statusText.textContent='Озвучивание остановлено.';};
$('talk').onclick=()=>{const Rec=window.SpeechRecognition||window.webkitSpeechRecognition;if(!Rec){statusText.textContent='Голосовой ввод не поддерживается. Попробуйте Chrome.';return;}const rec=new Rec();rec.lang='ru-RU';rec.continuous=false;rec.interimResults=false;rec.onstart=()=>statusText.textContent='Слушаю вас...';rec.onresult=e=>{input.value=e.results[0][0].transcript;sendMessage();};rec.onerror=e=>statusText.textContent='Ошибка микрофона: '+e.error;rec.onend=()=>{if(statusText.textContent==='Слушаю вас...')statusText.textContent='JARVIS готов.';};rec.start();};
$('saveMemory').onclick=()=>{const v=$('memoryInput').value.trim();if(!v)return;if(memories.length>=30){statusText.textContent='Достигнут лимит памяти (30 фактов).';return;}if(!memories.includes(v)){memories.push(v);saveMemories();}$('memoryInput').value='';statusText.textContent='Факт сохранён в памяти этого браузера.';};
$('clearMemory').onclick=()=>{if(!confirm('Удалить все сохранённые факты из памяти этого браузера?'))return;memories=[];saveMemories();statusText.textContent='Личная память очищена.';};
$('clearChat').onclick=()=>{if(!confirm('Удалить историю чата на этом устройстве?'))return;history=[];localStorage.removeItem('vexo_history');renderChat();statusText.textContent='История чата очищена.';};
$('cameraToggle').onclick=()=>{$('cameraPanel').hidden=!$('cameraPanel').hidden;if(!$('cameraPanel').hidden)$('cameraPanel').scrollIntoView({behavior:'smooth',block:'start'});};
$('startCamera').onclick=async()=>{try{if(!navigator.mediaDevices||!navigator.mediaDevices.getUserMedia)throw new Error('Браузер не поддерживает камеру или страница открыта не по HTTPS.');cameraStream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false});$('video').srcObject=cameraStream;$('video').hidden=false;$('cameraPlaceholder').hidden=true;$('cameraBox').classList.add('active');$('capture').disabled=false;statusText.textContent='Камера включена. Наведите её на объект.';}catch(e){statusText.textContent='Не удалось включить камеру: '+e.message;}};
function stopCamera(){if(cameraStream){cameraStream.getTracks().forEach(t=>t.stop());cameraStream=null;}$('video').srcObject=null;$('video').hidden=true;$('cameraPlaceholder').hidden=false;$('cameraBox').classList.remove('active');$('capture').disabled=true;}
$('closeCamera').onclick=stopCamera;window.addEventListener('pagehide',stopCamera);
$('capture').onclick=async()=>{const v=$('video');if(!cameraStream||!v.videoWidth)return;const c=$('canvas');const scale=Math.min(1,1280/v.videoWidth);c.width=Math.round(v.videoWidth*scale);c.height=Math.round(v.videoHeight*scale);c.getContext('2d').drawImage(v,0,0,c.width,c.height);const image=c.toDataURL('image/jpeg',.78);$('capture').disabled=true;$('visionResult').textContent='Анализирую изображение...';orb.classList.add('thinking');try{const r=await fetch('/vision',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({image})});const d=await r.json();if(!r.ok)throw new Error(d.error||'Ошибка анализа');$('visionResult').textContent=d.answer;statusText.textContent='Визуальный анализ завершён.';}catch(e){$('visionResult').textContent='Ошибка: '+e.message;statusText.textContent='Не удалось выполнить анализ.';}finally{$('capture').disabled=false;orb.classList.remove('thinking');}};
async function health(){try{const r=await fetch('/health');const d=await r.json();$('connection').textContent=r.ok?'СИСТЕМА ONLINE':'НЕТ СВЯЗИ';}catch(e){$('connection').textContent='НЕТ СВЯЗИ';}}
renderChat();renderMemories();health();
</script></body></html>'''

SYSTEM_INSTRUCTION = """
Ты — JARVIS внутри VEXO AI: умный, дружелюбный, уверенный цифровой помощник с лёгким юмором и уместной иронией.
Отвечай на языке пользователя; если он пишет по-русски — отвечай по-русски.
Будь полезным, точным и честным. Не выдумывай факты и не утверждай, что управляешь устройствами или видишь то, чего пользователь не предоставил.
Помни: камера обычного телефона не делает настоящий рентген. Не выдавай визуальный анализ за медицинскую диагностику.
Обращайся к пользователю естественно; не называй каждого пользователя «сэр», если это звучит неуместно.
"""


def get_client():
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Не найден GEMINI_API_KEY в настройках Render Environment.")
    return genai.Client(api_key=key)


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
        memory = data.get("memory", [])
        memory_text = ""
        if isinstance(memory, list):
            safe_facts = [str(x).strip()[:180] for x in memory[:30] if str(x).strip()]
            if safe_facts:
                memory_text = "\n\nФакты, которые пользователь сам сохранил в локальной памяти (используй только если уместно):\n- " + "\n- ".join(safe_facts)
        contents = []
        history = data.get("history", [])
        if isinstance(history, list):
            for item in history[-16:]:
                if not isinstance(item, dict):
                    continue
                role = item.get("role")
                text = str(item.get("content", "")).strip()[:4000]
                if role == "assistant":
                    role = "model"
                if role not in ("user", "model") or not text:
                    continue
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=text)]))
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))
        response = get_client().models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION + memory_text,
                temperature=0.75,
            ),
        )
        answer = (response.text or "").strip() or "Не удалось сформировать ответ. Попробуйте ещё раз."
        return jsonify({"answer": answer})
    except Exception as error:
        app.logger.exception("Chat request failed")
        return jsonify({"error": str(error)[:500]}), 500


@app.route("/vision", methods=["POST"])
def vision():
    try:
        data = request.get_json(silent=True) or {}
        image_data = str(data.get("image", ""))
        match = re.fullmatch(r"data:image/(jpeg|jpg|png|webp);base64,([A-Za-z0-9+/=]+)", image_data)
        if not match:
            return jsonify({"error": "Не удалось прочитать изображение. Сделайте снимок ещё раз."}), 400
        mime_subtype, encoded = match.groups()
        image_bytes = base64.b64decode(encoded, validate=True)
        if len(image_bytes) > 5 * 1024 * 1024:
            return jsonify({"error": "Изображение слишком большое. Попробуйте снимок меньшего размера."}), 413
        mime_type = "image/jpeg" if mime_subtype in ("jpeg", "jpg") else f"image/{mime_subtype}"
        prompt = (
            "Проанализируй изображение для пользователя. Опиши только то, что действительно видно: "
            "основные объекты, детали, возможные надписи и контекст. Если объект неясен — скажи об этом. "
            "Предложи безопасную стилизованную X-Ray/AR-визуализацию как концепцию, но не утверждай, "
            "что камера видит сквозь предметы или тело. Не диагностируй болезни и не делай выводов о личности. "
            "Ответь по-русски, понятно и структурированно."
        )
        response = get_client().models.generate_content(
            model=MODEL_NAME,
            contents=[types.Content(role="user", parts=[
                types.Part.from_text(text=prompt),
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            ])],
            config=types.GenerateContentConfig(temperature=0.35),
        )
        answer = (response.text or "Не удалось разобрать изображение.").strip()
        return jsonify({"answer": answer})
    except Exception as error:
        app.logger.exception("Vision request failed")
        return jsonify({"error": str(error)[:500]}), 500


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "VEXO AI online", "model": MODEL_NAME, "vision": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
