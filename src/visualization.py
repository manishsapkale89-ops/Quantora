import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("data/processed/clean_posts.csv")

print("Dataset Loaded Successfully")
print(df)

# Views Bar Chart

plt.figure(figsize=(8,5))

plt.bar(df["title"], df["views"])

plt.title("Views per Post")
plt.xlabel("Post Title")
plt.ylabel("Views")

plt.show()

# Likes graph

plt.figure(figsize=(8,5))

plt.bar(df["title"], df["likes"])

plt.title("Likes per Post")
plt.xlabel("Post Title")
plt.ylabel("Likes")

plt.show()

# Total Engagement graph

plt.figure(figsize=(8,5))

plt.bar(df["title"], df["total_engagement"])

plt.title("Total Engagement")
plt.xlabel("Post Title")
plt.ylabel("Total Engagement")

plt.show()

# Pie Chart

plt.figure(figsize=(6,6))

plt.pie(
    df["views"],
    labels=df["title"],
    autopct="%1.1f%%"
)

plt.title("Views Distribution")

plt.show()

# Views vs Likes graph

plt.figure(figsize=(8,5))

plt.bar(df["title"], df["views"], label="Views")
plt.bar(df["title"], df["likes"], label="Likes")

plt.title("Views vs Likes")
plt.xlabel("Post")
plt.ylabel("Count")
plt.legend()

plt.show()

# Shares graph

plt.figure(figsize=(8,5))

plt.bar(df["title"], df["shares"])

plt.title("Shares Per Post")
plt.xlabel("Post")
plt.ylabel("Shares")

plt.show()

# Comments graph

plt.figure(figsize=(8,5))

plt.bar(df["title"], df["comments_count"])

plt.title("Comments Per Post")
plt.xlabel("Post")
plt.ylabel("Comments")

plt.show()

df["like_rate"] = (df["likes"] / df["views"]) * 100

# Like Rate graph

plt.figure(figsize=(8,5))

plt.plot(df["title"], df["like_rate"], marker="o")

plt.title("Like Rate")

plt.ylabel("Percentage")

plt.show()