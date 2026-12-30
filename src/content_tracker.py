import pandas as pd

# Load cleaned data
df = pd.read_csv("data/processed/clean_posts.csv")

# -------------------------
# Basic Analytics
# -------------------------

# Engagement Rate
df["engagement_rate"] = (
    df["likes"] +
    df["comments_count"] +
    df["shares"]
) / df["views"] * 100

# Like Rate
df["like_rate"] = (
    df["likes"] / df["views"]
) * 100

# Share Rate
df["share_rate"] = (
    df["shares"] / df["views"]
) * 100

# Comment Rate
df["comment_rate"] = (
    df["comments_count"] / df["views"]
) * 100

print("\nDataset\n")
print(df)

print("\nHighest Viewed Post")
print(df.loc[df["views"].idxmax()])

print("\nMost Engaging Post")
print(df.loc[df["total_engagement"].idxmax()])

df.to_csv("data/processed/clean_posts.csv", index=False)