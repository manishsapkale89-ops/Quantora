import pandas as pd


def compare_videos(posts_df: pd.DataFrame, title_a: str, title_b: str) -> dict:
    """Compare any two videos dynamically and return comparison table + winner."""
    row_a = posts_df[posts_df["title"] == title_a].iloc[0]
    row_b = posts_df[posts_df["title"] == title_b].iloc[0]

    table = pd.DataFrame({
        "Metric": ["Views", "Likes", "Comments", "Like Rate (%)", "Comment Rate (%)", "Virality Score"],
        "Video A": [
            int(row_a["views"]), int(row_a["likes"]), int(row_a["comments_count"]),
            float(row_a["like_rate"]), float(row_a["comment_rate"]), float(row_a["virality_score"]),
        ],
        "Video B": [
            int(row_b["views"]), int(row_b["likes"]), int(row_b["comments_count"]),
            float(row_b["like_rate"]), float(row_b["comment_rate"]), float(row_b["virality_score"]),
        ],
    })

    if row_a["virality_score"] > row_b["virality_score"]:
        winner = f"Winner: Video A ({title_a[:50]}) — score {row_a['virality_score']} vs {row_b['virality_score']}"
    elif row_b["virality_score"] > row_a["virality_score"]:
        winner = f"Winner: Video B ({title_b[:50]}) — score {row_b['virality_score']} vs {row_a['virality_score']}"
    else:
        winner = "Tie on virality score."

    return {"table": table, "winner": winner}