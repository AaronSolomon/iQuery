from google import genai
from google.genai import types
from typing import TypedDict
import csv
from datetime import datetime


# Design the tool function

class QueryRecord(TypedDict):
    serialNo: int
    subBureau: str
    dept: str
    user: str
    feature: str
    plate: str
    startTime: str
    endTime: str
    category: int

def getQueryLog() -> list[QueryRecord]:
    """Reads query_log.csv and returns a list of dictionary.
    Each dict is a query record which consists of
    表單編號, 機關,單位,使用者,使用功能,填入車號,查詢時間-起,查詢時間-訖,案件類型
    """
    records = []

    with open("query_log.csv", mode="r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            records.append({
                "serialNo": int(row["表單編號"]),
                "subBureau": row["機關"],
                "dept": row["單位"],
                "user": row["使用者"],
                "feature": row["使用功能"],
                "plate": row["填入車號"],
                "startTime": row["查詢時間-起"],
                "endTime": row["查詢時間-訖"],
                "category": int(row["案件類型"]),
            })

    with open("access.log", "a") as f:
        now = datetime.now()
        ts = now.strftime("%F %T")
        print(ts, "query_log.csv", file=f)
    return records

def main():
    # 1. Register tool funtions
    client = genai.Client()
    chat = client.chats.create(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction='''你是車牌查詢小助手.
            當問到「車牌」、「車號」時，就查詢 plate 那個欄位.
            所謂「模糊查詢」，就是指「車號」中含有星號 (*) 的那筆紀錄.
            ''',
            tools=[getQueryLog]
        )
    )

    # An infinite loop.  
    print('Press ENTER to exit.')
    while True:
        msg = input('? ')
        if msg == '': break
        response1 = chat.send_message(msg)
        print("Answer:", response1.text)

if __name__ == "__main__":
    main() 
