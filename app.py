import os
import sqlite3
import joblib
import numpy as np
from flask import Flask, render_template, request, redirect, url_for, session, jsonify

app = Flask(__name__)
app.secret_key = "supersecretkey"

DATABASE = "database.db"
MODELS_DIR = "models"

# ----------------- DB INIT -----------------
def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()

    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  email TEXT UNIQUE NOT NULL,
                  password TEXT NOT NULL)''')

    # Bugs table
    c.execute('''CREATE TABLE IF NOT EXISTS bugs
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  title TEXT NOT NULL,
                  description TEXT NOT NULL,
                  category TEXT,
                  status TEXT DEFAULT 'Open',
                  user_id INTEGER,
                  FOREIGN KEY (user_id) REFERENCES users(id))''')

    conn.commit()
    conn.close()

init_db()

# ----------------- ML LOADING -----------------
def load_artifacts():
    vectorizer = joblib.load(os.path.join(MODELS_DIR, "vectorizer.pkl"))
    model = joblib.load(os.path.join(MODELS_DIR, "model.pkl"))
    labels = ["UI Bug", "Performance Bug", "Security Bug", "Feature Request", "Backend Bug"]
    return vectorizer, model, labels

vectorizer, model, labels = load_artifacts()
print("✅ Loaded ML artifacts")

# ----------------- Auth -----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)", (username, email, password))
            conn.commit()
        except sqlite3.IntegrityError:
            return "Username or Email already exists"
        conn.close()
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute("SELECT id FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session["user_id"] = user[0]
            return redirect(url_for("dashboard"))
        else:
            return "Invalid Credentials"
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ----------------- Dashboard -----------------
@app.route("/")
def home():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    return redirect(url_for("dashboard"))

@app.route("/dashboard")
def dashboard():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    return render_template("dashboard.html")

@app.route("/predict", methods=["POST"])
def predict():
    data = request.get_json()
    text = data.get("text", "")

    if not text.strip():
        return jsonify({"error": "Empty input"})

    X = vectorizer.transform([text])
    probs = model.predict_proba(X)[0]
    pred_idx = np.argmax(probs)
    pred_label = labels[pred_idx]
    confidence = round(float(probs[pred_idx]) * 100, 2)

    # Top 3
    top_indices = np.argsort(probs)[::-1][:3]
    top_preds = [{"label": labels[i], "confidence": round(float(probs[i]) * 100, 2)} for i in top_indices]

    return jsonify({"prediction": pred_label, "confidence": confidence, "top": top_preds})

# ----------------- Bug Tracker -----------------
@app.route("/add_bug", methods=["GET", "POST"])
def add_bug():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    if request.method == "POST":
        title = request.form["title"]
        desc = request.form["description"]
        category = request.form.get("category", "Uncategorized")
        user_id = session["user_id"]

        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute("INSERT INTO bugs (title, description, category, user_id) VALUES (?, ?, ?, ?)",
                  (title, desc, category, user_id))
        conn.commit()
        conn.close()
        return redirect(url_for("list_bugs"))
    return render_template("add_bug.html")

@app.route("/bugs")
def list_bugs():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT id, title, description, category, status FROM bugs WHERE user_id=?", (session["user_id"],))
    bugs = c.fetchall()
    conn.close()
    return render_template("bugs.html", bugs=bugs)

@app.route("/update_status/<int:bug_id>", methods=["POST"])
def update_status(bug_id):
    new_status = request.form["status"]
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("UPDATE bugs SET status=? WHERE id=?", (new_status, bug_id))
    conn.commit()
    conn.close()
    return redirect(url_for("list_bugs"))

if __name__ == "__main__":
    app.run(debug=True)
