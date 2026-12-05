import pandas as pd
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import pickle
import os

CSV_FILE = "gesture_dataset.csv"
MODEL_FILE = "gesture_model.pkl"

def main():
    if not os.path.exists(CSV_FILE):
        print("Dataset not found! Run data_collector.py first.")
        return

    print("Loading data...")
    df = pd.read_csv(CSV_FILE)
    X = df.drop('label', axis=1)
    y = df['label']

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    print("Training 3-Layer MLP Classifier...")
    mlp = MLPClassifier(hidden_layer_sizes=(64, 32, 16), max_iter=1000, activation='relu', random_state=42)
    mlp.fit(X_train, y_train)

    predictions = mlp.predict(X_test)
    accuracy = accuracy_score(y_test, predictions)
    print(f"Model Accuracy: {accuracy * 100:.2f}%")

    with open(MODEL_FILE, 'wb') as f:
        pickle.dump(mlp, f)
    print(f"Model saved to {MODEL_FILE}")

if __name__ == "__main__":
    main()