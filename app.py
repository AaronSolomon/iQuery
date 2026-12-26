
from flask import Flask, request
from google import genai
from google.genai import types
from ex04_query_log import getQueryLog

app = Flask(__name__)

client = genai.Client()

chat = client.chats.create(
    model="gemini-3.5-flash-lite",
    config=types.GenerateContentConfig(
        system_instruction="""你是車牌查詢小助手。
        當問到「車牌」、「車號」時，就查詢 plate 那個欄位。
        所謂「模糊查詢」，就是指「車號」中含有星號 (*) 的那筆紀錄。
        請使用繁體中文回答。
        """,
        tools=[getQueryLog]
    )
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
    response = chat.send_message(question)

    html = f'''
    <h1>Police iQuery</h1>
    <h3>你的問題：</h3>
    {question}
    <pre>{response.text}</pre>
    <a href="/">返回查詢</a>
    '''
    return html

if __name__ == '__main__':
    app.run()
