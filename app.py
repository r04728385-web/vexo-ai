
import os
from flask import Flask, request, jsonify, render_template_string
from openai import OpenAI

app = Flask(__name__)

client = OpenAI(
    api_key=os.environ.get("OPENAI_API_KEY")
)

HTML = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>VEXO AI</title>
<style>
body {
  background:#07111f;
  color:#00eaff;
  font-family:Arial;
  text-align:center;
  padding:25px;
}
h1 {font-size:42px; margin-top:50px;}
#chat {
  background:#10253b;
  color:white;
  padding:20px;
  border-radius:15px;
  min-height:180px;
  text-align:left;
  margin:25px 0;
}
input {
  width:90%;
  padding:15px;
  border-radius:10px;
  border:0;
  font-size:16px;
}
button {
  padding:14px 22px;
  margin:8px;
  background:#00bcd4;
  border:0;
  border-radius:10px;
  font-weight:bold;
}
</style>
</head>
<body>

<h1>VEXO AI</h1>
<p>Your personal intelligent assistant</p>

<div id="chat">VEXO: Hello! I am ready to help you.</div>

<input id="msg" placeholder="Ask VEXO anything...">
<br>
<button onclick="send()">SEND</button>
<button onclick="listen()">🎤 VOICE</button>

<script>
async function send() {
 const input = document.getElementById("msg");
 const chat = document.getElementById("chat");
 const message = input.value;
 if (!message) return;

 chat.innerHTML += "<p>You: " + message + "</p>";
 input.value = "";

 const response = await fetch("/ask", {
  method:"POST",
  headers:{"Content-Type":"application/json"},
  body:JSON.stringify({message})
 });

 const data = await response.json();
 chat.innerHTML += "<p>VEXO: " + data.answer + "</p>";

 speechSynthesis.speak(
  new SpeechSynthesisUtterance(data.answer)
 );
}

function listen() {
 const Speech = window.SpeechRecognition ||
                window.webkitSpeechRecognition;
 if (!Speech) {
  alert("Voice recognition is not supported.");
  return;
 }
 const recognition = new Speech();
 recognition.lang = "ru-RU";
 recognition.onresult = e => {
  document.getElementById("msg").value =
   e.results[0][0].transcript;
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
        message = request.json.get("message", "")
        response = client.responses.create(
            model="gpt-4.1-mini",
            instructions=(
                "You are VEXO, a friendly, witty and "
                "intelligent personal assistant. "
                "Answer clearly and helpfully."
            ),
            input=message
        )
        return jsonify({"answer": response.output_text})
    except Exception:
        return jsonify({
            "answer": "Sorry, something went wrong."
        }), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
