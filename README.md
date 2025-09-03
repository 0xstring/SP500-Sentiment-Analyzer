# Sentiment Analyzer (Streamlit)

A Streamlit app that scores recent headlines for a ticker using **VADER** sentiment, pulls **Yahoo Finance** price data, and (optionally) fetches news from **NewsAPI.org**.

## Features
- VADER sentiment on recent headlines (Yahoo Finance `Ticker.news`, plus NewsAPI headlines if API key provided)
- Aggregate **sentiment score** per ticker ([-1, +1]) with recency weighting
- Recent price chart for context (optional)
- CSV export of scored headlines

## Setup
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -c "import nltk; nltk.download('vader_lexicon')"NewsAPI key (optional)

Get a key at https://newsapi.org
 and export it:

export NEWSAPI_KEY="your_key_here"


(Or create a .env file with NEWSAPI_KEY=your_key_here)

Run
streamlit run sentiment.py --server.address=0.0.0.0 --server.port=8503


Open http://<your-vps-ip>:8503

Notes

Open your firewall: ufw allow 8503/tcp

If calling external sites gives 403, set a browser-like User-Agent and cache results.

NewsAPI has rate limits; cache responses to avoid hitting the limit.

License

MIT
EOF
