import os
import sys
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "scraping"))
from db_connection import get_connection

TOPIC_KEYWORDS = {
    "Social Anxiety": ["anxiety", "introvert", "shy", "overthinking", "awkward"],
    "Dating": ["dating", "relationship", "crush", "breakup", "love"],
    "Productivity / Burnout": ["productivity", "burnout", "procrastination", "habit", "focus"],
    "Web Scraping / Automation": ["scraping", "selenium", "beautifulsoup", "automation", "crawler"],
    "Python / Coding": ["python", "pandas", "numpy", "coding", "programming", "django", "flask"],
    "AI / Data Science": ["ai", "machine learning", "data science", "nlp", "chatgpt", "llm"],
    "Career / Study": ["interview", "resume", "internship", "exam", "placement", "roadmap"],
}


def detect_topic(title: str) -> str:
    """Assign a topic bucket from video title keywords."""
    lower = str(title or "").lower()
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            return topic
    return "General"


def calculate_virality_score(
    views: int,
    likes: int,
    comments: int,
    shares: int = 0,
    saves: int = 0,
) -> float:
    """
    Calculate Viral Coefficient (%-scaled).
    - Full mode (Shares/Saves available): weights Shares & Saves above passive Likes.
    - Public YouTube API mode (Shares/Saves = 0): weights active Comments 10x vs Likes.
    """
    if not views or views <= 0:
        return 0.0

    like_rate = (likes / views) * 100
    comment_rate = (comments / views) * 100

    if (shares and shares > 0) or (saves and saves > 0):
        share_rate = (shares / views) * 100
        save_rate = (saves / views) * 100
        score = (4.0 * share_rate) + (3.5 * save_rate) + (2.0 * comment_rate) + (0.5 * like_rate)
    else:
        score = (5.0 * comment_rate) + (0.5 * like_rate)

    return round(score, 2)


def classify_potential(score: float) -> str:
    if score >= 3.0:
        return "Highly Viral"
    elif score >= 1.5:
        return "Moderately Viral"
    return "Low Viral Potential"


def summarize_topics(df: pd.DataFrame) -> pd.DataFrame:
    """Rank topics by average Viral Coefficient to find highest organic-growth themes."""
    if df.empty:
        return pd.DataFrame(columns=["topic", "videos", "avg_views", "avg_viral_coefficient"])

    tmp = df.copy()
    if "topic" not in tmp.columns:
        tmp["topic"] = tmp["title"].apply(detect_topic)

    summary = (
        tmp.groupby("topic", as_index=False)
        .agg(
            videos=("post_id", "count"),
            avg_views=("views", "mean"),
            avg_viral_coefficient=("virality_score", "mean"),
        )
        .sort_values("avg_viral_coefficient", ascending=False)
        .reset_index(drop=True)
    )
    summary["avg_views"] = summary["avg_views"].round(0).astype(int)
    summary["avg_viral_coefficient"] = summary["avg_viral_coefficient"].round(2)
    return summary


def run_virality_scoring() -> pd.DataFrame:
    conn = get_connection()
    if not conn:
        raise RuntimeError("Could not connect to TiDB Cloud MySQL. Check your .env file.")

    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT post_id, video_id, title, views, likes, comments_count, shares, saves
        FROM posts
    """)
    rows = cursor.fetchall()

    if not rows:
        print("No videos found in posts table.")
        cursor.close()
        conn.close()
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    for col in ["views", "likes", "comments_count", "shares", "saves"]:
        df[col] = df[col].fillna(0).astype(int)

    df["topic"] = df["title"].apply(detect_topic)
    df["like_rate"] = df.apply(
        lambda r: round((r["likes"] / r["views"]) * 100, 2) if r["views"] > 0 else 0.0, axis=1
    )
    df["comment_rate"] = df.apply(
        lambda r: round((r["comments_count"] / r["views"]) * 100, 3) if r["views"] > 0 else 0.0, axis=1
    )
    df["virality_score"] = df.apply(
        lambda r: calculate_virality_score(
            r["views"], r["likes"], r["comments_count"], r["shares"], r["saves"]
        ),
        axis=1,
    )
    df["prediction"] = df["virality_score"].apply(classify_potential)

    updates = [
        (float(row["virality_score"]), int(row["post_id"]))
        for _, row in df.iterrows()
    ]
    cursor.executemany(
        "UPDATE posts SET virality_score = %s WHERE post_id = %s",
        updates,
    )
    conn.commit()
    cursor.close()
    conn.close()

    return df.sort_values("virality_score", ascending=False).reset_index(drop=True)
def run_ml_insights(df: pd.DataFrame) -> dict:
    """
    Statistical modeling using NumPy (z-score & percentile) and
    Scikit-learn (LinearRegression predicting Viral Coefficient).
    """
    if df.empty or len(df) < 3:
        return {"ready": False, "message": "Analyze at least 3 videos to fit the Scikit-learn regression model."}

    work = df.copy()
    scores = work["virality_score"].astype(float).to_numpy()
    mean_s = float(np.mean(scores))
    std_s = float(np.std(scores))

    work["z_score"] = np.round((scores - mean_s) / std_s, 2) if std_s > 0 else 0.0
    work["percentile"] = np.round(
        [np.mean(scores <= s) * 100 for s in scores], 1
    )
    work["outlier_flag"] = np.where(
        work["z_score"] >= 1.0, "Top Outlier",
        np.where(work["z_score"] <= -1.0, "Below Average", "Normal")
    )

    X = work[["like_rate", "comment_rate"]].astype(float).to_numpy()
    y = scores
    model = LinearRegression().fit(X, y)
    preds = model.predict(X)
    work["ml_predicted_score"] = np.round(preds, 2)

    return {
        "ready": True,
        "r2": round(float(r2_score(y, preds)), 3),
        "coef_like_rate": round(float(model.coef_[0]), 3),
        "coef_comment_rate": round(float(model.coef_[1]), 3),
        "table": work[[
            "title", "virality_score", "ml_predicted_score",
            "z_score", "percentile", "outlier_flag"
        ]],
    }


if __name__ == "__main__":
    result = run_virality_scoring()
    if not result.empty:
        print(f"\nUpdated Viral Coefficient for {len(result)} videos in TiDB Cloud.\n")
        print(
            result[[
                "post_id", "topic", "title", "views",
                "like_rate", "comment_rate", "virality_score", "prediction"
            ]].to_string(index=False)
        )
        print("\nTop Topics by Viral Coefficient:\n")
        print(summarize_topics(result).to_string(index=False))