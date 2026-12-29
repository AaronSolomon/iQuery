
import os
import uuid
from threading import Lock

from flask import Flask, request, session, redirect, url_for
from html import escape
from google import genai
from google.genai import types

from ex04_query_log import getQueryLog
from query_tools import (
    getRecordsByPlate,
    getRecordsByPlatePattern,
    getRecordsByDateRange
)

app = Flask(__name__)

app.secret_key = os.environ.get("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError(
        "Please set FLASK_SECRET_KEY before starting Flask."
    )

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


client = genai.Client()


config = types.GenerateContentConfig(
    system_instruction="""你是車牌查詢小助手。

    1. 當問到「車牌」、「車號」時，查詢 plate 欄位。

    2. 所謂「模糊查詢」，就是車號中含有星號 (*) 的紀錄。

    3. 當使用者指定車牌但沒有提供日期區間時，
       必須使用 getRecordsByPlate 工具。

    4. 當使用者同時提供指定車牌及查詢日期區間時，
       必須使用 getRecordsByDateRange 工具。

    5. 日期區間只要有重疊，就必須列入結果。

    6. 日期參數使用 YYYY-MM-DD 格式。

    7. 車牌比對時忽略大小寫、空格及連字號。
       例如：
       o f r 5035 = OFR-5035
       ofr5035 = OFR-5035

    8. 必須完整呈現 Python 工具回傳的所有紀錄，
       不可自行省略。

    9. 查詢總筆數必須以 Python 工具回傳的 total 為準，
       不可自行估算或修改。

    10. 不可自行增加、刪除或重複工具回傳的紀錄。

    11. 使用繁體中文回答。
    12. 當使用者查詢包含星號 (*) 的模糊車牌時，
    必須使用 getRecordsByPlatePattern 工具。

    13. 當使用者要求列出所有包含星號的車牌紀錄時，
    使用 getRecordsByPlatePattern，參數使用 "*"。

    14. 模糊車牌查詢的星號代表任意字元，
    必須依照 Python 工具回傳的結果回答。

    15. 必須使用工具回傳的 total 作為紀錄總筆數。
    """,

tools=[
    getQueryLog,
    getRecordsByPlate,
    getRecordsByPlatePattern,
    getRecordsByDateRange
]
)


# Store query history on the server.

query_history = {}
history_lock = Lock()


def get_history_id():

    if "history_id" not in session:
        session["history_id"] = uuid.uuid4().hex

    return session["history_id"]


@app.route('/')
def index():

    history_id = session.get("history_id")
    history = []

    if history_id:

        with history_lock:
            history = list(
                query_history.get(history_id, [])
            )

    html = '''
    <h1>Police iQuery</h1>

    <form method="POST" action="/query">

        <label for="question">請輸入查詢問題：</label><br>

        <input
            type="text"
            id="question"
            name="question"
            size="60"
            required
        >

        <input type="submit" value="開始查詢">

        <br><br>

        <label for="language">語音辨識語言：</label>

        <select id="language">
            <option value="en-US">English (US)</option>
            <option value="zh-TW" selected>繁體中文（台灣）</option>
        </select>

        <button type="button" id="startButton">Start</button>
        <button type="button" id="stopButton" disabled>Stop</button>

        <p id="status">Idle</p>

    </form>


    <script>

    window.addEventListener("load", function() {

        const SpeechRecognition =
            window.SpeechRecognition ||
            window.webkitSpeechRecognition;

        const question = document.getElementById("question");
        const language = document.getElementById("language");
        const startButton = document.getElementById("startButton");
        const stopButton = document.getElementById("stopButton");
        const status = document.getElementById("status");

        if (!SpeechRecognition) {

            status.textContent =
                "此瀏覽器不支援 Web Speech API。";

            startButton.disabled = true;

            return;
        }

        const recognition = new SpeechRecognition();

        recognition.continuous = true;
        recognition.interimResults = true;

        let finalTranscript = "";

        recognition.onstart = function() {

            status.textContent = "Listening...";

            startButton.disabled = true;
            stopButton.disabled = false;
        };


        recognition.onresult = function(event) {

            let interimTranscript = "";

            for (
                let i = event.resultIndex;
                i < event.results.length;
                i++
            ) {

                const transcript =
                    event.results[i][0].transcript;

                if (event.results[i].isFinal) {

                    finalTranscript += transcript;

                } else {

                    interimTranscript += transcript;
                }
            }

            question.value =
                finalTranscript + interimTranscript;
        };


        recognition.onerror = function(event) {

            status.textContent =
                "Speech recognition error: " + event.error;
        };


        recognition.onend = function() {

            status.textContent = "Idle";

            startButton.disabled = false;
            stopButton.disabled = true;
        };


        startButton.onclick = function() {

            recognition.lang = language.value;

            finalTranscript = question.value;

            try {

                recognition.start();

            } catch (error) {

                status.textContent = error.message;
            }
        };


        stopButton.onclick = function() {

            recognition.stop();
        };

    });

    </script>

    <hr>

    <h2>查詢紀錄</h2>
    '''


    if not history:

        html += '<p>目前沒有查詢紀錄。</p>'


    for i, item in enumerate(history, 1):

        html += f'''
        <h3>查詢紀錄 {i}</h3>

        <h4>你的問題：</h4>
        <pre>{escape(item["question"])}</pre>

        <h4>AI 查詢結果：</h4>
        <pre>{escape(item["answer"])}</pre>

        <hr>
        '''


    html += '''
    <form method="POST" action="/clear">

        <input type="submit" value="清除查詢紀錄">

    </form>
    '''

    return html


@app.route('/query', methods=['POST'])
def query():

    question = request.form.get(
        "question", ""
    ).strip()

    if not question:

        return redirect(url_for("index"))


    history_id = get_history_id()

    try:

        chat = client.chats.create(
            model="gemini-3.5-flash-lite",
            config=config
        )

        response = chat.send_message(question)

        answer = response.text or ""

    except Exception as e:

        answer = f"查詢發生錯誤：{e}"


    with history_lock:

        history = query_history.setdefault(
            history_id, []
        )

        history.append({
            "question": question,
            "answer": answer
        })

        # Keep the latest 50 queries.

        query_history[history_id] = history[-50:]


    return redirect(url_for("index"))


@app.route('/clear', methods=['POST'])
def clear():

    history_id = session.get("history_id")

    if history_id:

        with history_lock:

            query_history.pop(history_id, None)


    session.pop("history_id", None)

    return redirect(url_for("index"))


if __name__ == '__main__':

    app.run()
