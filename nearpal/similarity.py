"""Hobby similarity with word embeddings + NearPal match score.

Model and threshold were chosen with tools/evaluate_similarity.py on our
hand-labeled hobby pairs (61 pairs, two rounds):
  round 1: threshold 0.15 looked perfect on 45 pairs, but testing the app showed
           "Chess ≈ Piano" - so we added 16 harder pairs to the dataset.
  round 2: potion-retrieval-32M, threshold 0.19 -> 100% precision, 84% recall,
           92% accuracy (beats potion-base-8M and potion-base-32M).
Never pairing unrelated hobbies matters most for a kids' app, so we tuned for precision.
NEVER_SIMILAR holds the few mistakes the model makes at any threshold.

If the model can't be loaded (e.g. no internet on first run), matching falls
back to exact hobby names, so the app keeps working.
"""
import numpy as np
import streamlit as st

MODEL_NAME = "minishlab/potion-retrieval-32M"
THRESHOLD = 0.19

# Human corrections: pairs that look similar to the model only because of shared words
NEVER_SIMILAR = {frozenset({"arts & crafts", "martial arts"})}

# Match score weights (sum = 1)
W_HOBBY, W_AGE, W_HOOD = 0.60, 0.25, 0.15


@st.cache_resource(show_spinner=False)
def _model():
    try:
        from model2vec import StaticModel
        return StaticModel.from_pretrained(MODEL_NAME)
    except Exception:
        return None


@st.cache_data(show_spinner=False, max_entries=5000)
def _vector(hobby: str):
    model = _model()
    if model is None:
        return None
    v = model.encode([hobby.lower()])[0]
    return v / (np.linalg.norm(v) + 1e-9)


def hobby_similarity(a: str, b: str) -> float:
    a_key, b_key = a.strip().lower(), b.strip().lower()
    if a_key == b_key:
        return 1.0
    if frozenset({a_key, b_key}) in NEVER_SIMILAR:
        return 0.0
    va, vb = _vector(a), _vector(b)
    if va is None or vb is None:
        return 0.0
    return float(np.dot(va, vb))


def similar_pairs(mine, theirs):
    """For each of my hobbies, the most similar of theirs if above the threshold.
    Returns [(my_hobby, their_hobby, similarity)] sorted best first."""
    pairs = []
    for h in mine:
        best = max(((o, hobby_similarity(h, o)) for o in theirs), key=lambda x: x[1], default=None)
        if best and best[1] >= THRESHOLD:
            pairs.append((h, best[0], best[1]))
    return sorted(pairs, key=lambda p: -p[2])


def pair_labels(pairs):
    """Display text: 'Chess' for exact matches, 'Drawing ≈ Painting' for similar ones."""
    return [a if s >= 0.999 else f"{a} ≈ {b}" for a, b, s in pairs]


def match_score(me, other, pairs):
    """0-100 score from hobby similarity, age closeness and neighborhood."""
    credit = sum(1.0 if s >= 0.999 else min(1.0, 0.55 + s) for _, _, s in pairs)
    hobby = min(1.0, credit / max(1, min(len(me["hobbies"]), 3)))
    gap = abs(me["age"] - other["age"])
    age = max(0.0, 1 - gap / (3 if me["age"] < 18 else 15))
    hood = 1.0 if me.get("neighborhood", "").lower() == other.get("neighborhood", "").lower() else 0.4
    return round(100 * (W_HOBBY * hobby + W_AGE * age + W_HOOD * hood))
