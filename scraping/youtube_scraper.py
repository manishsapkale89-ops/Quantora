import os
import sys
from urllib.parse import urlparse, parse_qs

from dotenv import load_dotenv
from googleapiclient.discovery import build

# Import shared helpers and analytics modules
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.join(ROOT_DIR, "scraping"))
sys.path.append(os.path.join(ROOT_DIR, "src"))

from db_connection import get_connection
from sentiment_analysis import classify_sentiment, classify_relatability
from virality_prediction import calculate_virality_score

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv()

API_KEY = os.getenv("YOUTUBE_API_KEY", "")
if not API_KEY:
    raise RuntimeError("YOUTUBE_API_KEY not found. Add it to your .env file.")

youtube = build("youtube", "v3", developerKey=API_KEY)


def extract_video_id(url: str) -> str:
    url = url.strip()
    if "youtu.be/" in url:
        return url.split("youtu.be/")[-1].split("?")[0].split("&")[0]
    if "youtube.com" in url:
        qs = parse_qs(urlparse(url).query)
        if "v" in qs:
            return qs["v"][0]
        if "/shorts/" in url:
            return url.split("/shorts/")[-1].split("?")[0]
    return ""


def main():
    url = input("Enter YouTube URL: ").strip()
    video_id = extract_video_id(url)
    if not video_id:
        print("Invalid YouTube URL.")
        return

    print("\nVideo ID:", video_id)

    # 1. Fetch video details
    response = youtube.videos().list(
        part="snippet,statistics",
        id=video_id
    ).execute()

    if not response.get("items"):
        print("Video not found.")
        return

    video = response["items"][0]
    snippet = video["snippet"]
    stats = video["statistics"]

    views = int(stats.get("viewCount", 0))
    likes = int(stats.get("likeCount", 0))
    comments_count = int(stats.get("commentCount", 0))
    virality_score = calculate_virality_score(views, likes, comments_count)

    # 2. Connect safely to TiDB Cloud MySQL
    connection = get_connection()
    if not connection:
        print("Failed to connect to database. Check your .env settings.")
        return

    cursor = connection.cursor()

    sql = """
    INSERT INTO posts (
        video_id, platform, title, description,
        views, likes, comments_count, upload_date, virality_score
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE
        title = VALUES(title),
        description = VALUES(description),
        views = VALUES(views),
        likes = VALUES(likes),
        comments_count = VALUES(comments_count),
        upload_date = VALUES(upload_date),
        virality_score = VALUES(virality_score)
    """

    values = (
        video_id,
        "YouTube",
        snippet["title"],
        snippet["description"],
        views,
        likes,
        comments_count,
        snippet["publishedAt"][:10],
        virality_score,
    )

    cursor.execute(sql, values)
    connection.commit()

    print(f"\nVirality Score: {virality_score:.2f}")
    print("Video saved to MySQL successfully!")

    print("\n========== VIDEO DETAILS ==========\n")
    print("Title       :", snippet["title"])
    print("Channel     :", snippet["channelTitle"])
    print("Published   :", snippet["publishedAt"])
    print("Views       :", views)
    print("Likes       :", likes)
    print("Comments    :", comments_count)

    # 3. Fetch top comments & classify Sentiment + Relatability
    print("\nFetching comments...")
    comment_response = youtube.commentThreads().list(
        part="snippet",
        videoId=video_id,
        maxResults=20,
        textFormat="plainText"
    ).execute()

    # Clear old comments for this video so re-scrapes don't duplicate rows
    cursor.execute("DELETE FROM comments WHERE video_id = %s", (video_id,))

    comment_rows = []
    for item in comment_response.get("items", []):
        comment = item["snippet"]["topLevelComment"]["snippet"]
        text = comment.get("textDisplay", "")
        comment_rows.append((
            video_id,
            comment.get("authorDisplayName", "Unknown"),
            text,
            int(comment.get("likeCount", 0)),
            comment["publishedAt"][:19].replace("T", " "),
            classify_sentiment(text),
            classify_relatability(text),
        ))

    if comment_rows:
        cursor.executemany("""
        INSERT INTO comments
            (video_id, author, comment_text, like_count, published_at, sentiment, relatability)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, comment_rows)
        connection.commit()

    print(f"{len(comment_rows)} comments analyzed & saved successfully!")

    cursor.close()
    connection.close()


if __name__ == "__main__":
    main()