import os
import sys
import pandas as pd
from textblob import TextBlob

# Reuse existing connection helper in scraping/db_connection.py
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "scraping"))
from db_connection import get_connection

RELATABILITY_TRIGGERS = [
    "i feel", "same here", "literally me", "so true", "story of my life",
    "struggle", "struggling", "can relate", "relatable", "me too",
    "exact same", "been there", "finally someone", "needed this",
    "happens to me", "all the time", "everyday", "myself", "my life",
    # Emotional / general relatability
    "i feel", "same here", "literally me", "so true", "story of my life",
    "struggle", "struggling", "can relate", "relatable", "me too",
    "exact same", "been there", "finally someone", "needed this",
    "happens to me", "all the time", "everyday", "myself", "my life",
    # Beginner / learning struggles (English)
    "beginner", "confused", "confusing", "stuck", "same issue", "same error",
    "not working", "help me", "please help", "doubt", "didn't understand",
    "don't understand", "wont understand", "hard to", "tough for", "basics",
    # Hinglish learning / relatability phrases
    "smjh nahi", "samajh nahi", "nahi aata", "nahi aa raha", "basic se",
    "kaise kare", "help karo", "bhai ye", "mere sath", "bilkul sahi",
    "same problem", "bohot helpful", "really helpful", "bahut help"
]


def classify_sentiment(text: str) -> str:
    polarity = TextBlob(text).sentiment.polarity
    if polarity > 0.05:
        return "Positive"
    elif polarity < -0.05:
        return "Negative"
    return "Neutral"


def classify_relatability(text: str) -> str:
    lower = text.lower()
    if any(phrase in lower for phrase in RELATABILITY_TRIGGERS):
        return "Relatable"
    return "Neutral"


def main():
    conn = get_connection()
    if not conn:
        raise RuntimeError("Could not connect to MySQL. Check scraping/db_connection.py.")

    cursor = conn.cursor()
    # Reads comment_text (matching scraping/youtube_scraper.py)
    cursor.execute("SELECT id, comment_text FROM comments")
    rows = cursor.fetchall()

    if not rows:
        print("No comments found in MySQL. Run scraping/youtube_scraper.py first.")
        cursor.close()
        conn.close()
        return

    updates = []
    results = []

    for comment_id, text in rows:
        clean_text = text or ""
        sentiment = classify_sentiment(clean_text)
        relatability = classify_relatability(clean_text)
        updates.append((sentiment, relatability, comment_id))
        results.append({
            "comment_id": comment_id,
            "comment_text": clean_text[:60],
            "sentiment": sentiment,
            "relatability": relatability,
        })

    cursor.executemany(
    "UPDATE comments SET sentiment = %s, relatability = %s WHERE id = %s",
    updates
    )
    conn.commit()
    cursor.close()
    conn.close()

    df = pd.DataFrame(results)
    print(f"\nUpdated {len(df)} comments in MySQL.\n")
    print(df.head(10).to_string(index=False))
    print("\nSentiment Breakdown:\n", df["sentiment"].value_counts())
    print("\nRelatability Breakdown:\n", df["relatability"].value_counts())


if __name__ == "__main__":
    main()