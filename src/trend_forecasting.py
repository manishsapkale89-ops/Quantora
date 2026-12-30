import re
from collections import Counter
import pandas as pd

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "your", "you", "are",
    "how", "what", "why", "who", "when", "where", "using", "into", "over", "full",
    "free", "best", "make", "learn", "tutorial", "course", "video", "part", "new",
    "complete", "beginners", "beginner", "hindi", "english", "2025", "2026", "2027",
    "http", "https", "www", "com", "youtube", "watch", "shorts", "subscribe", "like",
}


def extract_top_keywords(posts_df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Extract recurring topic keywords across video titles."""
    counts = Counter()
    for title in posts_df["title"].dropna():
        words = re.findall(r"[a-zA-Z]{3,}", str(title).lower())
        counts.update(w for w in words if w not in STOPWORDS)
    if not counts:
        return pd.DataFrame(columns=["keyword", "count"])
    return pd.DataFrame(counts.most_common(top_n), columns=["keyword", "count"])


def get_virality_trend(posts_df: pd.DataFrame) -> pd.DataFrame:
    """Return posts sorted chronologically for virality trend charting."""
    df = posts_df.copy()
    df["upload_date"] = pd.to_datetime(df["upload_date"], errors="coerce")
    return df.dropna(subset=["upload_date"]).sort_values("upload_date")