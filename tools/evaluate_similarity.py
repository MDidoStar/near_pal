"""Evaluate hobby-similarity models and pick the best threshold.

We hand-labeled hobby pairs as similar (1) or not similar (0), then measure how
well each embedding model separates them at different cosine-similarity thresholds.

Run:  python tools/evaluate_similarity.py
"""
import sys

import numpy as np
from model2vec import StaticModel

MODELS = ["minishlab/potion-base-8M", "minishlab/potion-base-32M", "minishlab/potion-retrieval-32M"]

# (hobby A, hobby B, label) - 1 = kids who like A would enjoy meeting kids who like B
PAIRS = [
    ("Football", "Soccer", 1), ("Drawing", "Painting", 1), ("Drawing", "Sketching", 1),
    ("Coding", "Programming", 1), ("Coding", "Robotics", 1), ("Chess", "Board Games", 1),
    ("Video Games", "Gaming", 1), ("Video Games", "Minecraft", 1), ("Music", "Piano", 1),
    ("Music", "Guitar", 1), ("Music", "Singing", 1), ("Dancing", "Ballet", 1),
    ("Reading", "Books", 1), ("Reading", "Writing Stories", 1), ("Swimming", "Diving", 1),
    ("Cycling", "Biking", 1), ("Basketball", "Volleyball", 1), ("Tennis", "Badminton", 1),
    ("Martial Arts", "Karate", 1), ("Martial Arts", "Taekwondo", 1), ("Gymnastics", "Acrobatics", 1),
    ("Arts & Crafts", "Origami", 1), ("Lego & Building", "Building Blocks", 1),
    ("Science Experiments", "Chemistry", 1), ("Photography", "Filmmaking", 1),
    ("Football", "Piano", 0), ("Chess", "Swimming", 0), ("Coding", "Ballet", 0),
    ("Drawing", "Basketball", 0), ("Reading", "Karate", 0), ("Music", "Chemistry", 0),
    ("Video Games", "Gardening", 0), ("Swimming", "Programming", 0), ("Tennis", "Origami", 0),
    ("Dancing", "Chess", 0), ("Photography", "Football", 0), ("Cycling", "Singing", 0),
    ("Gymnastics", "Coding", 0), ("Lego & Building", "Swimming", 0), ("Board Games", "Diving", 0),
    ("Science Experiments", "Ballet", 0), ("Basketball", "Reading", 0), ("Painting", "Robotics", 0),
    ("Martial Arts", "Piano", 0), ("Arts & Crafts", "Football", 0),
    # Round 2: mistakes we found while testing the app, added to the dataset
    ("Chess", "Piano", 0), ("Chess", "Ballet", 0), ("Chess", "Tennis", 0), ("Piano", "Karate", 0),
    ("Painting", "Ballet", 0), ("Dancing", "Karate", 0), ("Basketball", "Video Games", 0),
    ("Swimming", "Tennis", 0), ("Gymnastics", "Robotics", 0), ("Ballet", "Karate", 0),
    ("Dancing", "Gymnastics", 1), ("Lego & Building", "Robotics", 1), ("Music", "Ballet", 1),
    ("Gymnastics", "Ballet", 1), ("Robotics", "Science Experiments", 1), ("Piano", "Guitar", 1),
]


def cosine(a, b):
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


def evaluate(model_name):
    model = StaticModel.from_pretrained(model_name)
    words = sorted({w for a, b, _ in PAIRS for w in (a, b)})
    vecs = dict(zip(words, model.encode(words)))
    scores = np.array([cosine(vecs[a], vecs[b]) for a, b, _ in PAIRS])
    labels = np.array([y for _, _, y in PAIRS])
    best = (0, 0)
    for t in np.arange(0.05, 0.90, 0.01):
        acc = float(((scores >= t) == labels).mean())
        if acc > best[0]:
            best = (acc, round(float(t), 2))
    return best, scores, labels


if __name__ == "__main__":
    results = {}
    for name in MODELS:
        (acc, thr), scores, labels = evaluate(name)
        results[name] = (acc, thr)
        print(f"{name:35s} best accuracy {acc:.0%} at threshold {thr}")
        print(f"{'':35s} avg similar={scores[labels == 1].mean():.2f}  avg not-similar={scores[labels == 0].mean():.2f}")
    if "-v" in sys.argv:
        best_model = max(results, key=lambda k: results[k][0])
        (acc, thr), scores, labels = evaluate(best_model)
        print(f"\nMistakes for {best_model} at {thr}:")
        for (a, b, y), s in zip(PAIRS, scores):
            if (s >= thr) != bool(y):
                print(f"  {a} / {b}: score {s:.2f}, label {y}")
