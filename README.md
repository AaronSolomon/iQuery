
# iQuery
Intelligent Query using Natural Language

1. Create a virtual environment
   - python3 -m venv iQuery
   - source iQuery/bin/activate
   - pip install --upgrade pip
   - pip install google-genai
   - pip install Flask

2. Clone the repository
   - cd iQuery
   - git clone https://github.com/AaronSolomon/iQuery.git
   - mv iQuery Code
   - cd Code

3. Set the environment variable for your Gemini API KEY.
   - export GEMINI_API_KEY=xxx

4. Run the original command-line program
   - python3 ex04_query_log.py
     - You may ask questions like "哪些車牌被不只一位使用者查詢？"
     - Press ENTER to exit.

5. Run the Flask application
   - flask --app app.py run
   - Open the Flask server address in your browser.
   - Enter your question and click "開始查詢".
   - The AI query results will be displayed on the web page.
