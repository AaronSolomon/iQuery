
from flask import Flask, request
from html import escape
from google import genai
from google.genai import types
from ex04_query_log import getQueryLog
from query_tools import getRecordsByDateRange

app = Flask(__name__)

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


@app.route('/')
def index():
    html = '''
    <h1>Police iQuery</h1>
    <form method="POST" action="/query">
        請輸入查詢問題：
        <input type="text" name="question">
        <input type="submit" value="開始查詢">
    </form>
    '''
    return html


@app.route('/query', methods=['POST'])
def query():
    question = request.values['question']

    chat = client.chats.create(
        model="gemini-3.5-flash-lite",
        config=config
    )

    response = chat.send_message(question)

    html = f'''
    <h1>Police iQuery</h1>

    <h3>你的問題：</h3>
    {escape(question)}

    <h3>AI 查詢結果：</h3>
    <pre>{escape(response.text or "")}</pre>

    <a href="/">返回查詢</a>
    '''
    return html


if __name__ == '__main__':
    app.run()
