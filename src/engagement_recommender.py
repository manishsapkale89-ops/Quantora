import pandas as pd


def recommend_for_row(row) -> str:
    """Generate prescriptive recommendations from engagement metrics."""
    tips = []
    if row["like_rate"] < 2.0:
        tips.append("Strengthen hook & thumbnail (like rate < 2%)")
    if row["comment_rate"] < 0.15:
        tips.append("Add a clear question CTA in the video/pinned comment")
    if row["virality_score"] >= 3.0:
        tips.append("High performer — double down with a follow-up video")
    elif not tips:
        tips.append("Solid baseline — test shorter format or sharper title")
    return " | ".join(tips)


def generate_recommendations(posts_df: pd.DataFrame) -> pd.DataFrame:
    """Return posts dataframe with a live 'recommendation' column."""
    df = posts_df.copy()
    df["recommendation"] = df.apply(recommend_for_row, axis=1)
    return df[["title", "like_rate", "comment_rate", "virality_score", "recommendation"]]