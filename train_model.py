import pandas as pd
import os, json, joblib, re
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(APP_DIR, "data", "seed_tickets.csv")
MODELS_DIR = os.path.join(APP_DIR, "models")
os.makedirs(MODELS_DIR, exist_ok=True)

def clean_text(s: str) -> str:
    s = s.lower()
    s = re.sub(r"[^a-z0-9\\s]", " ", s)
    s = re.sub(r"\\s+", " ", s).strip()
    return s

def main():
    print("➡ Loading dataset...")
    df = pd.read_csv(DATA)
    print("Dataset shape:", df.shape)

    df["text_clean"] = df["text"].astype(str).map(clean_text)

    labels = sorted(df["label"].unique())
    label_to_idx = {lab: i for i, lab in enumerate(labels)}
    idx_to_label = {i: lab for lab, i in label_to_idx.items()}

    X_train, X_test, y_train, y_test = train_test_split(
        df["text_clean"], df["label"].map(label_to_idx),
        test_size=0.2, random_state=42, stratify=df["label"]
    )

    print("➡ Training model...")
    vectorizer = TfidfVectorizer(ngram_range=(1,2), max_features=5000)
    X_train_vec = vectorizer.fit_transform(X_train)

    clf = LogisticRegression(max_iter=1000)
    clf.fit(X_train_vec, y_train)

    X_test_vec = vectorizer.transform(X_test)
    y_pred = clf.predict(X_test_vec)
    print("➡ Evaluation:")
    print(classification_report(y_test, y_pred, target_names=labels))

    # Save artifacts
    joblib.dump(vectorizer, os.path.join(MODELS_DIR, "vectorizer.pkl"))
    joblib.dump(clf, os.path.join(MODELS_DIR, "model.pkl"))
    with open(os.path.join(MODELS_DIR, "labels.json"), "w", encoding="utf-8") as f:
        json.dump({str(i): lab for i, lab in idx_to_label.items()}, f, indent=2)

    print("✅ Saved model artifacts in models/")

if __name__ == "__main__":
    main()
