# taja-multilingual-support-bot

A multilingual support bot for Taja. It answers common questions about transfers and the platform in English, Hausa, Igbo, Yoruba and Nigerian Pidgin. Anything that needs a person, including suspicious transactions, is routed to the support team through n8n.

### Requirements
Python 3 with the project dependencies installed.

### Run
```bash
uvicorn taja_bot.api:app --reload --port 8000
```
Open `http://localhost:8000/` for the browser chat.

Run `python -m pytest` to run the tests.

n8n workflow: `n8n/Taja Multilingual Support.json`
