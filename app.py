import os
import uuid
from threading import Lock

from flask import Flask, request, session, redirect, url_for
from html import escape
from google import genai
from google.genai import types
from ex04_query_log import getQueryLog
from query_tools import getRecordsByDateRange


app = Flask(__name__)

app.secret_key = os.environ.get("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("Please set FLASK_SECRET_KEY before starting Flask.")

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


client = genai.Client()

config = types.GenerateContentConfig(
    system_instruction="""你是車牌查詢小助手。

    1. 當問到「車牌」、「車號」時，查詢 plate 欄位。
    2. 所謂「模糊查詢」，就是車號中含有星號 (*) 的紀錄。
    3. 當使用者同時提供指定車牌及查詢日期區間時，
       必須使用 getRecordsByDateRange 工具。
    4. 日期區間只要有重疊，就必須列入結果。
    5. 日期參數使用 YYYY-MM-DD 格式。
    6. 必須完整呈現 Python 工具回傳的所有紀錄，
       不可自行省略。
    7. 請列出符合條件的紀錄總筆數。
    8. 使用繁體中文回答。
    """,
    tools=[getQueryLog, getRecordsByDateRange]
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
            history = list(query_history.get(history_id, []))

    html = '''
    <h1>Police iQuery</h1>

    <form method="POST" action="/query">
        請輸入查詢問題：
        <input type="text" name="question" required>
        <input type="submit" value="開始查詢">
    </form>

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

        <h4>查詢結果：</h4>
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
    question = request.form.get("question", "").strip()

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
        history = query_history.setdefault(history_id, [])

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
