import yfinance as yf
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import statistics
import streamlit as st
from datetime import datetime
import requests

# Initialize VADER sentiment analyzer
analyzer = SentimentIntensityAnalyzer()

# Your NewsAPI API key
NEWSAPI_KEY = "ebf7068d58954b9bb770b50ed3ced6d5"  # Get on newsapi.org

def get_yfinance_news(ticker):
    """Fetch up to 10 latest news items from Yahoo Finance."""
    try:
        stock = yf.Ticker(ticker)
        news = stock.news
        texts = []
        pub_dates = []
        for item in news[:10]:  # Limit to 10
            content = item.get('content', {})
            title = content.get('title', '')
            summary = content.get('summary', '')
            description = content.get('description', '')
            values = [v for v in [title, summary, description] if v is not None]
            text = ' '.join(values) if values else ''
            if text and text.strip():
                texts.append(text.strip())
                pub_dates.append(datetime.fromisoformat(item.get('pubDate', '2025-09-01T00:00:00Z').replace('Z', '+00:00')))
        return texts, pub_dates
    except Exception as e:
        st.error(f"Error fetching Yahoo Finance news for {ticker}: {e}")
        return [], []

def get_newsapi_news(ticker):
    """Fetch up to 100 latest news items from NewsAPI, limited to 90 after deduplication."""
    try:
        url = f"https://newsapi.org/v2/everything?q={ticker}&apiKey={NEWSAPI_KEY}&pageSize=100&sortBy=publishedAt&language=en"
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            articles = data.get('articles', [])
            texts = []
            pub_dates = []
            for article in articles:
                title = article.get('title', '')
                description = article.get('description', '')
                values = [v for v in [title, description] if v is not None]
                text = ' '.join(values) if values else ''
                if text and text.strip():
                    texts.append(text.strip())
                    pub_dates.append(datetime.fromisoformat(article.get('publishedAt', '2025-09-01T00:00:00Z').replace('Z', '+00:00')))
            return texts[:90], pub_dates[:90]  # Limit to 90
        else:
            st.error(f"Error fetching NewsAPI data for {ticker}: Status {response.status_code}")
            return [], []
    except Exception as e:
        st.error(f"Error fetching NewsAPI news for {ticker}: {e}")
        return [], []

def combine_news(yf_texts, yf_dates, api_texts, api_dates):
    """Combine news from Yahoo Finance and NewsAPI, removing duplicates."""
    all_texts = yf_texts + [t for t in api_texts if t not in yf_texts]
    all_dates = yf_dates + [d for d in api_dates if d not in [d.strftime('%Y-%m-%d %H:%M') for d in yf_dates]]
    return all_texts, all_dates

def analyze_sentiment(texts):
    """Analyze sentiment for a list of texts and return compound scores."""
    scores = [analyzer.polarity_scores(text)['compound'] for text in texts if text]
    return scores

def main(tickers):
    """Analyze sentiment for a list of tickers from Yahoo Finance and NewsAPI."""
    if 'clear_cache' not in st.session_state:
        st.session_state.clear_cache = False
    if st.button("Clear Cache and Rerun", key="clear_cache_button"):
        st.session_state.clear_cache = True
        st.cache_data.clear()
        st.rerun()

    results = {}
    article_titles = {}
    all_dates = []
    for ticker in tickers:
        with st.spinner(f"Processing {ticker}..."):
            yf_texts, yf_dates = get_yfinance_news(ticker)
            api_texts, api_dates = get_newsapi_news(ticker)
            news_texts, pub_dates = combine_news(yf_texts, yf_dates, api_texts, api_dates)
            news_scores = analyze_sentiment(news_texts)
            news_avg = statistics.mean(news_scores) if news_scores else None
            news_count = len(news_texts)
            yf_count = len(yf_texts)
            api_count = len([t for t in api_texts if t not in yf_texts])
            earliest_date = min(pub_dates) if pub_dates else datetime.now()
            latest_date = max(pub_dates) if pub_dates else datetime.now()
            all_dates.extend(pub_dates)

            results[ticker] = {
                'news_avg_polarity': news_avg,
                'news_count': news_count,
                'earliest_date': earliest_date,
                'latest_date': latest_date
            }
            # Define url for this ticker
            url = f"https://newsapi.org/v2/everything?q={ticker}&apiKey={NEWSAPI_KEY}&pageSize=100&sortBy=publishedAt&language=en"
            article_titles[ticker] = {
                'yf': [(item.get('content', {}).get('title', ''), item.get('provider', {}).get('displayName', 'Unknown Source')) for item in yf.Ticker(ticker).news[:10]],
                'api': [(article.get('title', ''), article.get('source', {}).get('name', 'Unknown Source')) for article in requests.get(
                    url
                ).json().get('articles', [])[:90]]
            }

    all_earliest_date = min(all_dates) if all_dates else datetime.now()
    all_latest_date = max(all_dates) if all_dates else datetime.now()

    return results, article_titles, all_earliest_date, all_latest_date

# Define tickers before use
tickers = ['NVDA', 'MSFT', 'AAPL', 'AMZN', 'META', 'AVGO', 'GOOGL', 'GOOG', 'BRK.B', 'TSLA']

# Streamlit app
st.set_page_config(page_title="Sentiment Analyzer")  # Change tab title
st.title("S&P 500 Sentiment Analysis app - By Shahab Behzadi")
results, article_titles, all_earliest_date, all_latest_date = main(tickers)  # Single call to main
st.write(f"Analyzing sentiment for the top 10 S&P 500 tickers using the latest 10 articles on Yahoo Finance and 90 articles on NewsAPI news data for each ticker "
         f"(date range: {all_earliest_date.strftime('%Y-%m-%d %H:%M')} to {all_latest_date.strftime('%Y-%m-%d %H:%M')}).")
st.write("yfinance version:", yf.__version__)
st.write("Streamlit version:", st.__version__)
st.write("Click 'Clear Cache and Rerun' if results seem stale. Access app at http://141.94.237.41:8503")

# Display detailed results
st.subheader("Detailed Sentiment Results")
for ticker, data in results.items():
    with st.expander(f"{ticker} Details"):
        if data['news_avg_polarity'] is not None:
            yf_count = len([t for t in get_yfinance_news(ticker)[0] if t])  # Recalculate yf_count here
            api_count = data['news_count'] - yf_count
            st.write(f"**News Avg Polarity**: {data['news_avg_polarity']:.2f} "
                     f"({data['news_count']} articles: {yf_count} from Yahoo Finance, {api_count} from NewsAPI, "
                     f"from {data['earliest_date'].strftime('%Y-%m-%d %H:%M')} to {data['latest_date'].strftime('%Y-%m-%d %H:%M')})")
        else:
            st.write("**News**: No articles found")

# Rank by average polarity
ranked = sorted(
    [(ticker, data['news_avg_polarity']) for ticker, data in results.items() if data['news_avg_polarity'] is not None],
    key=lambda x: x[1],
    reverse=True
)
st.subheader("Ranked by VADER Polarity (Highest to Lowest: +1 being the most positive sentiment and -1 the most negative)")
for rank, (ticker, polarity) in enumerate(ranked, 1):
    st.write(f"{rank}. {ticker}: {polarity:.2f}")

# Display article titles
st.subheader("Article Titles by Ticker")
for ticker in tickers:
    st.write(f"### {ticker}")
    titles = article_titles[ticker]['yf'] + article_titles[ticker]['api']
    for title, source in titles:
        if title:
            st.write(f"- {title} (Source: {source if source != 'Unknown Source' else 'Source Unavailable'})")

# Debug Information (hidden by default)
with st.expander("Debug Information"):
    for ticker in tickers:
        url = f"https://newsapi.org/v2/everything?q={ticker}&apiKey={NEWSAPI_KEY}&pageSize=100&sortBy=publishedAt&language=en"
        st.write(f"Debug for {ticker}: YF Provider Sample - {yf.Ticker(ticker).news[0].get('provider', {}) if yf.Ticker(ticker).news else 'No data'}")
        st.write(f"Debug for {ticker}: API Source Sample - {requests.get(url).json().get('articles', [{}])[0].get('source', {}) if requests.get(url).status_code == 200 else 'No data'}")
