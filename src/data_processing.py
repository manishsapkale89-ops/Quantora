import os
import sys
import pandas as pd

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.join(ROOT_DIR, "scraping"))
from db_connection import get_connection


def process_and_export():
    connection = get_connection()
    if not connection:
        raise RuntimeError("Could not connect to TiDB Cloud MySQL. Check your .env file.")

    posts_df = pd.read_sql("SELECT * FROM posts", connection)
    comments_df = pd.read_sql("SELECT * FROM comments", connection)
    connection.close()

    if posts_df.empty:
        print("No posts found in database yet. Scrape a video first.")
        return posts_df, comments_df

    # ----------------------------
    # Data Cleaning (Posts)
    # ----------------------------
    posts_df = posts_df.drop_duplicates(subset=["video_id"])
    posts_df = posts_df.dropna(subset=["title", "views", "likes", "comments_count"])

    for col in ["views", "likes", "comments_count", "shares", "saves"]:
        if col in posts_df.columns:
            posts_df[col] = posts_df[col].fillna(0).astype(int)
        else:
            posts_df[col] = 0

    if "retention_rate" in posts_df.columns:
        posts_df["retention_rate"] = posts_df["retention_rate"].fillna(0.0).astype(float)

    posts_df["upload_date"] = pd.to_datetime(posts_df["upload_date"], errors="coerce")

    # Feature Engineering
    posts_df["total_engagement"] = (
        posts_df["likes"] + posts_df["comments_count"] + posts_df["shares"]
    )
    posts_df["like_rate"] = posts_df.apply(
        lambda r: round((r["likes"] / r["views"]) * 100, 2) if r["views"] > 0 else 0.0, axis=1
    )
    posts_df["comment_rate"] = posts_df.apply(
        lambda r: round((r["comments_count"] / r["views"]) * 100, 3) if r["views"] > 0 else 0.0, axis=1
    )
    posts_df["engagement_rate"] = posts_df.apply(
        lambda r: round((r["total_engagement"] / r["views"]) * 100, 2) if r["views"] > 0 else 0.0, axis=1
    )

    # Save cleaned datasets
    out_dir = os.path.join(ROOT_DIR, "data", "processed")
    os.makedirs(out_dir, exist_ok=True)

    posts_path = os.path.join(out_dir, "clean_posts.csv")
    comments_path = os.path.join(out_dir, "clean_comments.csv")

    posts_df.to_csv(posts_path, index=False)
    comments_df.to_csv(comments_path, index=False)

    print(f"Saved {len(posts_df)} posts to {posts_path}")
    print(f"Saved {len(comments_df)} comments to {comments_path}")
    return posts_df, comments_df


if __name__ == "__main__":
    process_and_export()