#working-directory/server/app.py
from flask import Flask, render_template, jsonify, request
import mysql.connector
import threading
import time
import os
import pandas as pd
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import RegexpTokenizer
from nltk.sentiment.vader import SentimentIntensityAnalyzer
import matplotlib.pyplot as plt
import seaborn as sns

app = Flask(__name__, static_folder='../static', template_folder='../templates')

app.secret_key = 'your_secret_key_here'


# Fetch 20 random shorts
def get_random_shorts():
    mydb = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Mohan123",
        database="shorts"
    )
    cursor = mydb.cursor()
    cursor.execute("SELECT short FROM allShorts ORDER BY RAND() LIMIT 20")
    shorts = cursor.fetchall()
    cursor.close()
    mydb.close()
    return [s[0] for s in shorts]

# Fetch emotion for a given video
def get_emotion(video_link):
    mydb = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Mohan@123.",
        database="shorts"
    )
    cursor = mydb.cursor()
    cursor.execute("SELECT emotion FROM allShorts WHERE short = %s", (video_link,))
    result = cursor.fetchone()
    cursor.close()
    mydb.close()
    return result[0] if result else None

# Create feedback table if not exists
def create_feedback_table():
    mydb = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Mohan@123.",
        database="shorts"
    )
    cursor = mydb.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id INT AUTO_INCREMENT PRIMARY KEY,
            short TEXT,
            emotion VARCHAR(255),
            comment TEXT,
            liked BOOLEAN,
            disliked BOOLEAN
        )
    """)
    mydb.commit()
    cursor.close()
    mydb.close()

# Save feedback
def save_feedback(short, emotion, comment, liked, disliked):
    create_feedback_table()
    mydb = mysql.connector.connect(
        host="localhost",
        user="root",
        password="***********",
        database="shorts"
    )
    cursor = mydb.cursor()
    cursor.execute("INSERT INTO feedback (short, emotion, comment, liked, disliked) VALUES (%s, %s, %s, %s, %s)",
                   (short, emotion, comment, liked, disliked))
    mydb.commit()
    cursor.close()
    mydb.close()

fetched_shorts = []

def fetch_shorts_periodically():
    global fetched_shorts
    while True:
        try:
            fetched_shorts = get_random_shorts()
            print("✅ Shorts updated.")
        except Exception as e:
            print("❌ Error:", e)
        time.sleep(10)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/get_shorts')
def get_shorts():
    return jsonify(fetched_shorts)

@app.route('/submit_feedback', methods=['POST'])
def submit_feedback():
    data = request.json
    short = data.get("video")
    liked = data.get("liked", False)
    disliked = data.get("disliked", False)
    comment = data.get("comment", "")
    emotion = get_emotion(short)
    save_feedback(short, emotion, comment, liked, disliked)
    return jsonify({"message": "Feedback saved successfully"})

@app.route('/analyze_sentiment')
def analyze_sentiment():
    nltk.download('stopwords')
    nltk.download('vader_lexicon')
    stop_words = set(stopwords.words('english'))
    tokenizer = RegexpTokenizer(r'\w+')

    def connect_db():
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="Mohan@123.",
            database="shorts"
        )

    db = connect_db()
    df = pd.read_sql("SELECT * FROM feedback", con=db)
    db.close()

    df['cleaned'] = df['comment'].fillna("").apply(
        lambda x: ' '.join([word for word in tokenizer.tokenize(x.lower()) if word not in stop_words])
    )

    sia = SentimentIntensityAnalyzer()
    df['score'] = df['cleaned'].apply(lambda x: sia.polarity_scores(x)['compound'] if x.strip() else 0)
    df['sentiment'] = df['score'].apply(lambda s: 'positive' if s > 0 else ('negative' if s < 0 else 'neutral'))

    df['liked_numeric'] = df['liked'].apply(lambda x: 1 if x else 0)
    df['disliked_numeric'] = df['disliked'].apply(lambda x: 1 if x else 0)
    df['adjusted'] = df.apply(lambda r: -1.0 if r['disliked_numeric'] == 1 else (
        min(1.0, r['score'] + 0.1) if r['liked_numeric'] == 1 and r['score'] >= 0 else r['score']
    ), axis=1)
    df['adjusted_sentiment'] = df['adjusted'].apply(lambda s: 'positive' if s > 0 else ('negative' if s < 0 else 'neutral'))

    order = df.groupby('emotion')['adjusted'].mean().sort_values(ascending=False).index.tolist()

    if not os.path.exists("static/sentiment_plots"):
        os.makedirs("static/sentiment_plots")

    n_emotions = len(order)
    n_cols = 2
    n_rows = (n_emotions + n_cols - 1) // n_cols

    fig, axes = plt.subplots(n_rows * 2, n_cols, figsize=(18, n_rows * 6))
    fig.tight_layout(pad=5.0)
    fig.suptitle("Emotion-wise Sentiment Analysis", fontsize=20)

    for i, emotion in enumerate(order):
        row = (i // n_cols) * 2
        col = i % n_cols
        subset = df[df['emotion'] == emotion]

        sns.countplot(data=subset, x='adjusted_sentiment', ax=axes[row][col], palette='pastel')
        axes[row][col].set_title(f"{emotion} Sentiment Count")
        axes[row][col].set_xlabel("")
        axes[row][col].set_ylabel("")

        sns.kdeplot(subset['adjusted'], fill=True, ax=axes[row + 1][col], color='skyblue')
        axes[row + 1][col].set_title(f"{emotion} Score Density")
        axes[row + 1][col].set_xlabel("Adjusted Score")
        axes[row + 1][col].set_ylabel("Density")

    plot_path = "static/sentiment_plots/summary.png"
    plt.subplots_adjust(top=0.95)
    plt.savefig(plot_path)
    plt.close(fig)

    return jsonify({
        "sentiment_data": df[['short', 'emotion', 'comment', 'liked', 'disliked', 'adjusted_sentiment']].to_dict(orient='records'),
        "plot_urls": ["/static/sentiment_plots/summary.png"]
    })



if __name__ == '__main__':
    threading.Thread(target=fetch_shorts_periodically, daemon=True).start()
    app.run(host='0.0.0.0', port=5000, debug=True)
