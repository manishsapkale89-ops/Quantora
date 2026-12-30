import os
import sys
from urllib.parse import urlparse, parse_qs

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st
from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

load_dotenv()

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.join(ROOT_DIR, "scraping"))
sys.path.append(os.path.join(ROOT_DIR, "src"))

# Import ALL separate project modules
from db_connection import get_connection
from virality_prediction import (
    calculate_virality_score,
    classify_potential,
    detect_topic,
    run_ml_insights,
    run_virality_scoring,
    summarize_topics,
)
from sentiment_analysis import classify_sentiment, classify_relatability
from ab_testing import compare_videos
from engagement_recommender import generate_recommendations, recommend_for_row
from trend_forecasting import extract_top_keywords, get_virality_trend

st.set_page_config(page_title="Quantora | Social Engagement Analytics", layout="wide")
sns.set_theme(style="whitegrid", font_scale=0.95)


def _get_api_key() -> str:
    try:
        if "YOUTUBE_API_KEY" in st.secrets:
            return str(st.secrets["YOUTUBE_API_KEY"])
    except Exception:
        pass
    return os.getenv("YOUTUBE_API_KEY", "")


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


def scrape_and_analyze_video(url: str, api_key: str, max_comments: int = 20) -> str:
    video_id = extract_video_id(url)
    if not video_id:
        raise ValueError("Invalid YouTube URL. Paste a watch, youtu.be, or Shorts link.")

    youtube = build("youtube", "v3", developerKey=api_key)
    resp = youtube.videos().list(part="snippet,statistics", id=video_id).execute()
    if not resp.get("items"):
        raise ValueError(f"Video not found for ID: {video_id}")

    item = resp["items"][0]
    snippet = item["snippet"]
    stats = item["statistics"]

    views = int(stats.get("viewCount", 0))
    likes = int(stats.get("likeCount", 0))
    comments_count = int(stats.get("commentCount", 0))
    virality_score = calculate_virality_score(views, likes, comments_count)

    conn = get_connection()
    if not conn:
        raise RuntimeError("MySQL connection failed. Check your .env / Streamlit Secrets.")
    cursor = conn.cursor()

    cursor.execute("""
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
    """, (
        video_id,
        "YouTube",
        snippet["title"],
        snippet["description"],
        views,
        likes,
        comments_count,
        snippet["publishedAt"][:10],
        virality_score,
    ))

    # Safely handle videos with comments turned off
    comment_rows = []
    comments_note = ""
    try:
        comment_resp = youtube.commentThreads().list(
            part="snippet",
            videoId=video_id,
            maxResults=max_comments,
            textFormat="plainText",
        ).execute()

        cursor.execute("DELETE FROM comments WHERE video_id = %s", (video_id,))

        for c_item in comment_resp.get("items", []):
            c = c_item["snippet"]["topLevelComment"]["snippet"]
            text = c.get("textDisplay", "")
            comment_rows.append((
                video_id,
                c.get("authorDisplayName", "Unknown"),
                text,
                int(c.get("likeCount", 0)),
                c["publishedAt"][:19].replace("T", " "),
                classify_sentiment(text),
                classify_relatability(text),
            ))

        if comment_rows:
            cursor.executemany("""
                INSERT INTO comments
                    (video_id, author, comment_text, like_count, published_at, sentiment, relatability)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, comment_rows)
    except HttpError:
        comments_note = " (comments disabled or unavailable)"

    conn.commit()
    cursor.close()
    conn.close()
    return f"Saved '{snippet['title']}' ({len(comment_rows)} comments analyzed, score: {virality_score}){comments_note}."


def delete_video(video_id: str) -> None:
    conn = get_connection()
    if not conn:
        raise RuntimeError("Could not connect to TiDB Cloud MySQL.")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM comments WHERE video_id = %s", (video_id,))
    cursor.execute("DELETE FROM posts WHERE video_id = %s", (video_id,))
    conn.commit()
    cursor.close()
    conn.close()


def load_tables():
    conn = get_connection()
    if not conn:
        st.error("Could not connect to TiDB Cloud MySQL. Check your .env / Streamlit Secrets.")
        return pd.DataFrame(), pd.DataFrame()
    posts_df = pd.read_sql("SELECT * FROM posts ORDER BY virality_score DESC", conn)
    comments_df = pd.read_sql("SELECT * FROM comments ORDER BY id DESC", conn)
    conn.close()
    return posts_df, comments_df


def build_report(posts_df: pd.DataFrame, comments_df: pd.DataFrame) -> str:
    top = posts_df.iloc[0]
    lines = [
        "# Quantora — Data-Driven Social Engagement Strategy Report",
        "",
        f"- **Videos Tracked:** {len(posts_df)}",
        f"- **Total Views:** {posts_df['views'].sum():,}",
        f"- **Avg Viral Coefficient:** {posts_df['virality_score'].mean():.2f}",
        f"- **Comments Analyzed:** {len(comments_df)}",
        "",
        "## Top Performer",
        f"- **{top['title']}** ({top['topic']}) — Score: {top['virality_score']} ({top['prediction']})",
        "",
        "## Analyzed Content Series",
    ]
    for _, r in posts_df.iterrows():
        lines.append(
            f"- **{r['title']}** (`https://youtu.be/{r['video_id']}`) | Topic: {r['topic']} | "
            f"Views: {r['views']:,} | Score: {r['virality_score']} | Tip: {recommend_for_row(r)}"
        )
    return "\n".join(lines)


# ---------------- SIDEBAR ----------------
st.sidebar.title("Quantora Automation")
api_key = _get_api_key()
video_url = st.sidebar.text_input("YouTube Video URL", placeholder="https://www.youtube.com/watch?v=...")
max_comments = st.sidebar.slider("Comments to analyze", min_value=10, max_value=100, value=20, step=10)

if st.sidebar.button("Analyze Video", type="primary", use_container_width=True):
    if not api_key:
        st.sidebar.error("YOUTUBE_API_KEY missing in .env or Streamlit Secrets.")
    elif not video_url:
        st.sidebar.error("Paste a YouTube URL first.")
    else:
        try:
            with st.spinner("Running scraper, NLP & virality modules..."):
                msg = scrape_and_analyze_video(video_url, api_key, max_comments)
            st.sidebar.success(msg)
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"Error: {e}")

if st.sidebar.button("Recalculate All Virality Scores", use_container_width=True):
    with st.spinner("Recalculating..."):
        run_virality_scoring()
    st.sidebar.success("All scores updated!")
    st.rerun()

# ---------------- MAIN DASHBOARD ----------------
st.title("Quantora — Data-Driven Social Engagement")


posts_df, comments_df = load_tables()
if posts_df.empty:
    st.info("No videos in TiDB Cloud yet. Paste a YouTube URL in the sidebar and click **Analyze Video**.")
    st.stop()

for col in ["views", "likes", "comments_count", "shares", "saves"]:
    if col in posts_df.columns:
        posts_df[col] = posts_df[col].fillna(0).astype(int)
    else:
        posts_df[col] = 0

posts_df["virality_score"] = posts_df["virality_score"].fillna(0.0)
posts_df["topic"] = posts_df["title"].apply(detect_topic)
posts_df["like_rate"] = posts_df.apply(lambda r: round(r["likes"] / r["views"] * 100, 2) if r["views"] > 0 else 0.0, axis=1)
posts_df["comment_rate"] = posts_df.apply(lambda r: round(r["comments_count"] / r["views"] * 100, 3) if r["views"] > 0 else 0.0, axis=1)
posts_df["prediction"] = posts_df["virality_score"].apply(classify_potential)

# Sidebar Delete Control
st.sidebar.divider()
st.sidebar.subheader("Manage Videos")
vid_lookup = dict(zip(posts_df["video_id"], posts_df["title"]))
del_id = st.sidebar.selectbox(
    "Select video to delete",
    options=list(vid_lookup.keys()),
    format_func=lambda v: vid_lookup[v][:38],
)
if st.sidebar.button("Delete Selected Video", use_container_width=True):
    delete_video(del_id)
    st.sidebar.success("Video deleted.")
    st.rerun()

# KPI Row
relatable_pct = (comments_df["relatability"] == "Relatable").mean() * 100 if not comments_df.empty else 0.0
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Videos Tracked", len(posts_df))
c2.metric("Total Views", f"{posts_df['views'].sum():,}")
c3.metric("Avg Viral Coefficient", f"{posts_df['virality_score'].mean():.2f}")
c4.metric("Comments Analyzed", len(comments_df))
c5.metric("Relatable Comments", f"{relatable_pct:.1f}%")

# Export Deliverables
st.sidebar.divider()
st.sidebar.subheader("Export Deliverables")
st.sidebar.download_button("Download clean_posts.csv", posts_df.to_csv(index=False).encode("utf-8"), "clean_posts.csv", "text/csv", use_container_width=True)
if not comments_df.empty:
    st.sidebar.download_button("Download clean_comments.csv", comments_df.to_csv(index=False).encode("utf-8"), "clean_comments.csv", "text/csv", use_container_width=True)
st.sidebar.download_button("Download Strategy Report (.md)", build_report(posts_df, comments_df).encode("utf-8"), "strategy_report.md", "text/markdown", use_container_width=True)

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Growth & Virality",
    "Sentiment & Relatability (NLP)",
    "A/B Comparison",
    "Recommender",
    "Trend Forecasting",
])

with tab1:
    st.subheader("Viral Coefficient & Topic Growth")
    st.dataframe(
        posts_df[["post_id", "topic", "title", "views", "like_rate", "comment_rate", "virality_score", "prediction"]],
        use_container_width=True,
        hide_index=True,
    )

    topic_df = summarize_topics(posts_df)
    g1, g2 = st.columns(2)
    with g1:
        fig, ax = plt.subplots(figsize=(6, 3.8))
        sns.barplot(
            data=topic_df, x="avg_viral_coefficient", y="topic",
            hue="topic", palette="Blues_d", legend=False, ax=ax
        )
        for container in ax.containers:
            ax.bar_label(container, fmt="%.2f", padding=4)
        ax.set_xlabel("Avg Viral Coefficient")
        ax.set_ylabel("")
        ax.set_title("Topic Performance (Organic Growth Potential)", fontweight="bold")
        sns.despine()
        plt.tight_layout()
        st.pyplot(fig)

    with g2:
        has_shares = (posts_df["shares"] > 0).any() and (posts_df["saves"] > 0).any()
        chart_df = posts_df.copy()
        chart_df["short_title"] = chart_df["title"].apply(lambda t: t[:22] + "..." if len(t) > 22 else t)
        fig, ax = plt.subplots(figsize=(6, 3.8))
        if has_shares:
            chart_df["ratio"] = chart_df.apply(lambda r: r["saves"] / r["shares"] if r["shares"] > 0 else 0, axis=1)
            xlabel, title = "Save-to-Share Ratio", "Save-to-Share Ratio by Video"
        else:
            chart_df["ratio"] = chart_df.apply(lambda r: (r["comments_count"] / r["likes"] * 100) if r["likes"] > 0 else 0, axis=1)
            xlabel, title = "Comment-to-Like Ratio (%)", "Active Discussion Ratio (YouTube Fallback)"

        sns.barplot(
            data=chart_df, x="ratio", y="short_title",
            hue="short_title", palette="Greens_d", legend=False, ax=ax
        )
        for container in ax.containers:
            ax.bar_label(container, fmt="%.2f", padding=4)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("")
        ax.set_title(title, fontweight="bold")
        sns.despine()
        plt.tight_layout()
        st.pyplot(fig)

        
    st.divider()
    st.subheader("Statistical Modeling (Scikit-learn & NumPy)")
    ml = run_ml_insights(posts_df)
    if not ml["ready"]:
        st.info(ml["message"])
    else:
        m1, m2, m3 = st.columns(3)
        m1.metric("Model R² Score", f"{ml['r2']:.3f}")
        m2.metric("Like Rate Weight (β₁)", f"{ml['coef_like_rate']:.3f}")
        m3.metric("Comment Rate Weight (β₂)", f"{ml['coef_comment_rate']:.3f}")
        st.dataframe(ml["table"], use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Audience Sentiment & Problem Awareness")
    if comments_df.empty:
        st.info("No comments stored yet.")
    else:
        video_map = dict(zip(posts_df["video_id"], posts_df["title"]))
        selected = st.selectbox(
            "Filter by video",
            options=["All Videos"] + list(video_map.keys()),
            format_func=lambda v: "All Videos" if v == "All Videos" else video_map.get(v, v),
        )
        filtered = comments_df if selected == "All Videos" else comments_df[comments_df["video_id"] == selected]

        sc1, sc2 = st.columns(2)
        with sc1:
            sent_df = filtered["sentiment"].fillna("Unknown").value_counts().reset_index()
            sent_df.columns = ["sentiment", "count"]
            fig, ax = plt.subplots(figsize=(5.2, 3.6))
            sns.barplot(
                data=sent_df, x="sentiment", y="count",
                hue="sentiment", palette={"Positive": "#16a34a", "Neutral": "#64748b", "Negative": "#dc2626", "Unknown": "#94a3b8"},
                legend=False, ax=ax
            )
            for container in ax.containers:
                ax.bar_label(container, padding=3)
            ax.set_xlabel("")
            ax.set_ylabel("Comments")
            ax.set_title("Sentiment Distribution", fontweight="bold")
            sns.despine()
            plt.tight_layout()
            st.pyplot(fig)

        with sc2:
            rel_df = filtered["relatability"].fillna("Unknown").value_counts().reset_index()
            rel_df.columns = ["relatability", "count"]
            fig, ax = plt.subplots(figsize=(5.2, 3.6))
            sns.barplot(
                data=rel_df, x="relatability", y="count",
                hue="relatability", palette={"Relatable": "#2563eb", "Neutral": "#f59e0b", "Unknown": "#94a3b8"},
                legend=False, ax=ax
            )
            for container in ax.containers:
                ax.bar_label(container, padding=3)
            ax.set_xlabel("")
            ax.set_ylabel("Comments")
            ax.set_title("Relatability Breakdown", fontweight="bold")
            sns.despine()
            plt.tight_layout()
            st.pyplot(fig)

        st.dataframe(filtered[["id", "video_id", "author", "comment_text", "sentiment", "relatability"]], use_container_width=True, hide_index=True)

with tab3:
    st.subheader("A/B Video Comparison")
    if len(posts_df) < 2:
        st.info("Add at least 2 videos to run an A/B comparison.")
    else:
        titles = posts_df["title"].tolist()
        col_x, col_y = st.columns(2)
        vid_a = col_x.selectbox("Video A", titles, index=0)
        vid_b = col_y.selectbox("Video B", titles, index=1)
        res = compare_videos(posts_df, vid_a, vid_b)
        st.dataframe(res["table"], use_container_width=True, hide_index=True)
        st.success(res["winner"])

with tab4:
    st.subheader("Engagement Optimization Recommender")
    st.dataframe(generate_recommendations(posts_df), use_container_width=True, hide_index=True)

with tab5:
    st.subheader("Trend Forecasting")
    tc1, tc2 = st.columns(2)
    with tc1:
        kw_df = extract_top_keywords(posts_df, top_n=10)
        if kw_df.empty:
            st.info("Add more videos to extract topic keywords.")
        else:
            fig, ax = plt.subplots(figsize=(5.5, 3.8))
            sns.barplot(
                data=kw_df, x="count", y="keyword",
                hue="keyword", palette="Purples_d", legend=False, ax=ax
            )
            for container in ax.containers:
                ax.bar_label(container, padding=3)
            ax.set_xlabel("Frequency in Titles")
            ax.set_ylabel("")
            ax.set_title("Top Recurring Keywords", fontweight="bold")
            sns.despine()
            plt.tight_layout()
            st.pyplot(fig)
    with tc2:
        trend_df = get_virality_trend(posts_df)
        if len(trend_df) < 2:
            st.info("Add at least 2 videos with different upload dates to view trends.")
        else:
            fig, ax = plt.subplots(figsize=(5.5, 3.8))
            sns.lineplot(
                data=trend_df, x="upload_date", y="virality_score",
                marker="o", linewidth=2.4, color="#0284c7", ax=ax
            )
            ax.set_xlabel("Upload Date")
            ax.set_ylabel("Viral Coefficient")
            ax.set_title("Viral Coefficient Trend by Upload Date", fontweight="bold")
            plt.xticks(rotation=30, ha="right")
            sns.despine()
            plt.tight_layout()
            st.pyplot(fig)