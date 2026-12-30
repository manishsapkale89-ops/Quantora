<div align="center">

# Quantora
### Data-Driven Social Engagement & Relatability Analytics

<p>
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.13" />
  <img src="https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit Dashboard" />
  <img src="https://img.shields.io/badge/MySQL-TiDB_Cloud-4479A1?style=for-the-badge&logo=mysql&logoColor=white" alt="MySQL TiDB Cloud" />
  <img src="https://img.shields.io/badge/Scikit--Learn-Linear_ML-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white" alt="Scikit-learn" />
</p>
<p>
  <img src="https://img.shields.io/badge/YouTube_Data_API-v3-FF0000?style=for-the-badge&logo=youtube&logoColor=white" alt="YouTube Data API v3" />
  <img src="https://img.shields.io/badge/Pandas-NumPy-150458?style=for-the-badge&logo=pandas&logoColor=white" alt="Pandas and NumPy" />
  <img src="https://img.shields.io/badge/TextBlob-NLP-2563EB?style=for-the-badge" alt="TextBlob NLP" />
  <img src="https://img.shields.io/badge/Matplotlib-Seaborn-11557C?style=for-the-badge" alt="Matplotlib and Seaborn" />
</p>
<p>
  <a href="[https://YOUR-APP-NAME.streamlit.app](https://quantora-qwompv3wxfmpwsrtxq4yjf.streamlit.app/)">
    <img src="https://img.shields.io/badge/Live_Demo-Streamlit_Cloud-10B981?style=for-the-badge&logo=streamlit&logoColor=white" alt="Live Demo" />
  </a>
</p>

<!-- Paste your dragged screenshot link right below this line -->
<img width="1919" height="973" alt="Screenshot_107" src="https://github.com/user-attachments/assets/419bf59f-5a9f-4e7a-bdc7-d7e456d79555" />


<p><strong>YouTube Engagement Analytics</strong> · NLP Sentiment &amp; Relatability Tagging · Viral Coefficient &amp; ML Modeling · Live Streamlit Cloud</p>

</div>

---

## Features & Modules

| Module | File | Description |
| :--- | :--- | :--- |
| **Content Performance Tracker** | `scraping/youtube_scraper.py`, `src/data_processing.py` | Fetches YouTube video statistics and top comments via YouTube Data API v3 with upsert logic (`ON DUPLICATE KEY UPDATE`), deduplication, and safe handling for disabled comments. |
| **Virality Prediction Engine** | `src/virality_prediction.py` | Calculates a weighted **Viral Coefficient** (prioritizing high-value actions over passive likes), classifies topics, computes **NumPy** z-scores/percentiles, and fits a **Scikit-learn** `LinearRegression` model with R² scoring. |
| **Audience Sentiment Analyzer (NLP)** | `src/sentiment_analysis.py` | Analyzes real comments using **TextBlob** polarity (`Positive`, `Neutral`, `Negative`) and custom English + Hinglish problem-awareness triggers (`Relatable` vs. `Neutral`). |
| **A/B Video Comparison** | `src/ab_testing.py` | Dynamically compares any two tracked videos across views, likes, comments, engagement rates, and Viral Coefficient to highlight the stronger performer. |
| **Engagement Optimization Recommender** | `src/engagement_recommender.py` | Generates prescriptive tips per video based on like rate, comment rate, and viral potential. |
| **Growth Visualization & Dashboard** | `dashboard/app.py` | Interactive **Streamlit** interface styled with custom theme (`.streamlit/config.toml`) and **Matplotlib/Seaborn** charts. Orchestrates all modules automatically on click and exports `clean_posts.csv`, `clean_comments.csv`, and `strategy_report.md`. |
| **Trend Forecasting** | `src/trend_forecasting.py` | Extracts top recurring title keywords and visualizes Viral Coefficient trends across upload dates. |

---

## Tech Stack

- **Data Processing:** Python 3.13, Pandas, NumPy
- **APIs / Scraping:** YouTube Data API v3 (`google-api-python-client`)
- **NLP & Text Analysis:** TextBlob
- **Database:** MySQL-compatible **TiDB Cloud Starter** (`mysql-connector-python`)
- **Statistical Modeling:** Scikit-learn (`LinearRegression`, `r2_score`)
- **Visualization:** Matplotlib, Seaborn
- **Frontend & Deployment:** Streamlit Community Cloud
- **Config / Secrets:** `python-dotenv` (local `.env`), Streamlit Secrets (`st.secrets`)

---

## Project Structure

```text
Quantora/
├── .streamlit/
│   └── config.toml                 # Custom Emerald Obsidian dark theme
├── dashboard/
│   └── app.py                      # Streamlit frontend orchestrating all modules
├── database/
│   └── database.sql                # MySQL schema (posts & comments tables)
├── scraping/
│   ├── db_connection.py            # Shared DB helper (.env + Streamlit Secrets)
│   └── youtube_scraper.py          # Standalone YouTube extraction CLI
├── src/
│   ├── ab_testing.py               # Dynamic A/B video comparison
│   ├── data_processing.py          # Cleaning & CSV export pipeline
│   ├── engagement_recommender.py   # Prescriptive content recommendations
│   ├── sentiment_analysis.py       # TextBlob sentiment + relatability NLP
│   ├── trend_forecasting.py        # Keyword frequency & upload-date trends
│   └── virality_prediction.py      # Viral Coefficient, topic ranking & ML model
├── requirements.txt
└── README.md
```

---

## Local Setup

1. **Clone the repository**
   ```bash
   git clone [https://github.com/manishsapkale89-ops/Quantora.git](https://github.com/manishsapkale89-ops/Quantora.git)
   cd Quantora
   ```

2. **Install dependencies**
   ```bash
   python -m pip install -r requirements.txt
   ```

3. **Create a `.env` file in the root directory**
   ```env
   YOUTUBE_API_KEY=your_youtube_data_api_v3_key
   DB_HOST=your_tidb_host
   DB_PORT=4000
   DB_USER=your_tidb_user
   DB_PASSWORD=your_tidb_password
   DB_NAME=quantora_db
   ```

4. **Initialize the database schema**
   Run `database/database.sql` in TiDB Cloud SQL Editor or MySQL Workbench to create the `posts` and `comments` tables.

5. **Run the dashboard**
   ```bash
   python -m streamlit run dashboard/app.py
   ```

---

## Streamlit Community Cloud Deployment

1. Push the repository to GitHub (excluding `.env` and `__pycache__`).
2. Connect `manishsapkale89-ops/Quantora` on **Streamlit Community Cloud** (`share.streamlit.io`).
3. Set **Main file path** to `dashboard/app.py` and **Python version** to `3.13`.
4. Add the following keys under **Advanced settings → Secrets**:
   ```toml
   YOUTUBE_API_KEY = "your_youtube_data_api_v3_key"
   DB_HOST = "your_tidb_host"
   DB_PORT = "4000"
   DB_USER = "your_tidb_user"
   DB_PASSWORD = "your_tidb_password"
   DB_NAME = "quantora_db"
   ```
5. Click **Deploy!**. Visitors can paste any public YouTube URL in the sidebar and run the entire pipeline automatically without supplying an API key.

---

## Methodology Note

The public **YouTube Data API v3** does not expose `shares`, `saves`, or `retention_rate` for arbitrary public videos.
- When `shares`/`saves` data is present in the database, the **Viral Coefficient** weighs shares and saves above passive likes (`4.0 × share_rate + 3.5 × save_rate + 2.0 × comment_rate + 0.5 × like_rate`).
- For public YouTube API videos, it transparently adapts to active discussion vs. passive likes (`5.0 × comment_rate + 0.5 × like_rate`), and the dashboard displays **Comment-to-Like Ratio** as the fallback to Save-to-Share Ratio.

---

## Author

**Manish Sapkale** — [GitHub](https://github.com/manishsapkale89-ops)
