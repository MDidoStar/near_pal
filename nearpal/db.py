"""MongoDB access for NearPal.

Collections
-----------
parents      one document per parent account (holds the only contact info)
children     a parent's kids: first name, age, hobbies (no contact info)
hobbies      shared hobby list; new ones are checked before everyone sees them
connections  a request between two children, accepted/declined by the parents
meetups      AI-suggested meetup plans for an accepted connection
"""
import secrets
from datetime import datetime, timezone

import streamlit as st
from bson import ObjectId
from pymongo import ASCENDING, MongoClient
from pymongo.errors import DuplicateKeyError

from nearpal import similarity
from nearpal.hobbies import ADULT_ONLY, REMOVED, HOBBIES as STARTER_HOBBIES

ADULT_AGE = 18

# Under this age a parent/guardian must manage the account
SELF_SIGNUP_AGE = 15

# People are matched with pals up to AGE_GAP years younger or older (age-1, age, age+1).
# The range never crosses 18: under-18s only meet under-18s, adults only meet adults.
AGE_GAP = 1

# Old fixed groups, kept only so the age_band field on profiles stays filled in.
AGE_BANDS = [(4, 7), (8, 10), (11, 13), (14, 16), (17, 17), (18, 120)]

# People are only ever matched with the same gender. Profiles without a gender
# (created before this field existed) are never matched until it's set.
GENDERS = ["Male", "Female"]


def age_range(age):
    """Youngest and oldest age someone may be matched with: (age-1, age+1), never crossing 18."""
    age = int(age)
    lo, hi = age - AGE_GAP, age + AGE_GAP
    if age < ADULT_AGE:
        hi = min(hi, ADULT_AGE - 1)
    else:
        lo = max(lo, ADULT_AGE)
    return lo, hi


def ages_can_match(a, b):
    lo, hi = age_range(a)
    return lo <= int(b) <= hi


def band_label(band: str) -> str:
    """'14-16' -> '14-16', '17-17' -> '17', '18-120' -> '18+'."""
    lo, _, hi = band.partition("-")
    if not hi:
        return band
    return f"{lo}+" if int(hi) >= 100 else (lo if lo == hi else band)


def age_band(age: int) -> str:
    for lo, hi in AGE_BANDS:
        if lo <= age <= hi:
            return f"{lo}-{hi}"
    return "other"


def now():
    return datetime.now(timezone.utc)


@st.cache_resource(show_spinner=False)
def get_db():
    client = MongoClient(st.secrets["MONGO_URI"], serverSelectionTimeoutMS=8000)
    db = client[st.secrets.get("MONGO_DB_NAME", "nearpal")]
    _setup(db)
    return db


def _setup(db):
    db.parents.create_index([("email", ASCENDING)], unique=True)
    db.parents.create_index([("user_id", ASCENDING)], unique=True, sparse=True)
    for p in db.parents.find({"user_id": {"$exists": False}}, {"_id": 1}):  # older accounts get an ID
        _give_user_id(db, p["_id"])
    db.children.create_index([("parent_id", ASCENDING)])
    db.children.create_index([("city_key", ASCENDING), ("gender", ASCENDING), ("age", ASCENDING)])
    db.hobbies.create_index([("key", ASCENDING)], unique=True)
    db.connections.create_index([("from_child", ASCENDING), ("to_child", ASCENDING)], unique=True)
    # move every profile into the current age bands (needed when the bands change)
    for c in db.children.find({"age": {"$exists": True}}, {"age": 1, "age_band": 1}):
        band = age_band(int(c["age"]))
        if c.get("age_band") != band:
            db.children.update_one({"_id": c["_id"]}, {"$set": {"age_band": band}})
    # delete wrong hobbies and take them off every profile
    removed = [h.lower() for h in REMOVED]
    db.hobbies.delete_many({"key": {"$in": removed}})
    db.children.update_many({}, {"$pull": {"hobbies": {"$in": sorted(REMOVED)}}})
    # add any built-in hobbies the database doesn't have yet (works for existing databases too)
    existing = {h["key"] for h in db.hobbies.find({}, {"key": 1})}
    missing = [h for h in STARTER_HOBBIES if h.lower() not in existing]
    if missing:
        db.hobbies.insert_many(
            [{"name": h, "key": h.lower(), "approved": True, "created_at": now()} for h in missing])
    adult_keys = [h.lower() for h in ADULT_ONLY]
    db.hobbies.update_many({"key": {"$in": adult_keys}}, {"$set": {"min_age": ADULT_AGE}})
    db.hobbies.update_many({"key": {"$nin": adult_keys}, "min_age": {"$exists": True}},
                           {"$unset": {"min_age": ""}})  # hobbies no longer 18+ are shown to everyone


def oid(value):
    return value if isinstance(value, ObjectId) else ObjectId(value)


# ---------- parents ----------
# NearPal IDs: 5 characters, letters and numbers, without look-alikes (0/O, 1/I)
ID_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ID_LENGTH = 5


def _random_id():
    return "".join(secrets.choice(ID_CHARS) for _ in range(ID_LENGTH))


def new_user_id(db):
    """A random ID that no other account has: keep generating until one is free."""
    while True:
        uid = _random_id()
        if db.parents.find_one({"user_id": uid}, {"_id": 1}) is None:
            return uid


def _give_user_id(db, parent_id):
    while True:  # the unique index catches the rare case of two accounts taking the same ID at once
        try:
            db.parents.update_one({"_id": parent_id}, {"$set": {"user_id": new_user_id(db)}})
            return
        except DuplicateKeyError:
            continue


def create_parent(db, doc):
    doc["city_key"] = city_key(doc["country"], doc["governorate"], doc["city"])
    doc["created_at"] = now()
    while True:
        doc["user_id"] = new_user_id(db)
        try:
            return db.parents.insert_one(doc).inserted_id
        except DuplicateKeyError as e:
            if "user_id" not in str(e):  # e.g. the email is taken: a real error
                raise
            doc.pop("_id", None)  # ID taken a moment ago by someone else: try another one


def find_parent_by_email(db, email):
    return db.parents.find_one({"email": email.strip().lower()})


def find_parent_by_user_id(db, user_id):
    uid = "".join(str(user_id).split()).upper()
    return db.parents.find_one({"user_id": uid}) if uid else None


def get_parent(db, parent_id):
    return db.parents.find_one({"_id": oid(parent_id)})


def delete_account(db, parent_id):
    """Delete an account, its kids/profile, their connections and meetups."""
    pid = oid(parent_id)
    conns = db.connections.find({"$or": [{"from_parent": pid}, {"to_parent": pid}]}, {"_id": 1})
    conn_ids = [c["_id"] for c in conns]
    db.meetups.delete_many({"connection_id": {"$in": conn_ids}})
    db.connections.delete_many({"_id": {"$in": conn_ids}})
    db.children.delete_many({"parent_id": pid})
    db.parents.delete_one({"_id": pid})


def all_accounts(db):
    """Name, email, type and ban status of every account (for the admin), newest first."""
    return list(db.parents.find({}, {"name": 1, "email": 1, "account_type": 1, "banned": 1})
                .sort("created_at", -1))


def _remove_connections(db, pid):
    conns = db.connections.find({"$or": [{"from_parent": pid}, {"to_parent": pid}]}, {"_id": 1})
    conn_ids = [c["_id"] for c in conns]
    db.meetups.delete_many({"connection_id": {"$in": conn_ids}})
    db.connections.delete_many({"_id": {"$in": conn_ids}})


def ban_account(db, parent_id, reason=""):
    """Ban an account: it can't log in, its kids/profile disappear from matching,
    and all its requests, pals and meetups are removed so nobody keeps its contact."""
    pid = oid(parent_id)
    db.parents.update_one({"_id": pid}, {"$set": {"banned": True, "ban_reason": reason.strip(),
                                                  "banned_at": now()}})
    db.children.update_many({"parent_id": pid}, {"$set": {"banned": True}})
    _remove_connections(db, pid)


def purge_banned(db):
    """Permanently delete every banned account (run when an admin logs in).
    Only the email is kept, on a blocked list, so the person can't sign up again."""
    removed = 0
    for p in db.parents.find({"banned": True}, {"email": 1, "ban_reason": 1}):
        db.banned_emails.update_one({"_id": p["email"]},
                                    {"$set": {"reason": p.get("ban_reason", ""), "removed_at": now()}},
                                    upsert=True)
        delete_account(db, p["_id"])
        removed += 1
    return removed


def is_email_blocked(db, email):
    return db.banned_emails.find_one({"_id": email.strip().lower()}) is not None


def unban_account(db, parent_id):
    pid = oid(parent_id)
    db.parents.update_one({"_id": pid}, {"$set": {"banned": False},
                                         "$unset": {"ban_reason": "", "banned_at": ""}})
    db.children.update_many({"parent_id": pid}, {"$set": {"banned": False}})


def city_key(country, governorate, city):
    return f"{country}|{governorate}|{city}".lower()


# ---------- hobbies ----------
def approved_hobbies(db, age=None):
    """Approved hobby names. With an age, hobbies with a higher min_age (18+ ones) are hidden."""
    query = {"approved": True}
    if age is not None:
        query["$or"] = [{"min_age": {"$exists": False}}, {"min_age": {"$lte": int(age)}}]
    return [h["name"] for h in db.hobbies.find(query).sort("key", ASCENDING)]


def is_removed_hobby(name):
    return " ".join(name.strip().split()).lower() in {h.lower() for h in REMOVED}


def add_hobby(db, name, approved, created_by):
    """Insert a hobby if new. Returns the existing or new document (None for removed hobbies)."""
    name = " ".join(name.strip().split()).title()
    if is_removed_hobby(name):
        return None
    existing = db.hobbies.find_one({"key": name.lower()})
    if existing:
        return existing
    doc = {"name": name, "key": name.lower(), "approved": approved,
           "created_by": oid(created_by) if created_by else None, "created_at": now()}
    db.hobbies.insert_one(doc)
    return doc


def pending_hobbies(db):
    return list(db.hobbies.find({"approved": False}))


def set_hobby_approved(db, hobby_id, approved: bool):
    if approved:
        db.hobbies.update_one({"_id": oid(hobby_id)}, {"$set": {"approved": True}})
    else:
        db.hobbies.delete_one({"_id": oid(hobby_id)})


# ---------- children ----------
def add_child(db, parent, first_name, age, hobbies, gender):
    if gender not in GENDERS:
        raise ValueError("gender must be one of " + ", ".join(GENDERS))
    return db.children.insert_one({
        "parent_id": parent["_id"],
        "first_name": first_name.strip(),
        "gender": gender,
        "age": int(age),
        "age_band": age_band(int(age)),
        "hobbies": hobbies,
        "country": parent["country"],
        "governorate": parent["governorate"],
        "city": parent["city"],
        "neighborhood": parent["neighborhood"],
        "city_key": parent["city_key"],
        "created_at": now(),
    }).inserted_id


def children_of(db, parent_id):
    return list(db.children.find({"parent_id": oid(parent_id)}))


def update_child_hobbies(db, child_id, parent_id, hobbies):
    db.children.update_one({"_id": oid(child_id), "parent_id": oid(parent_id)},
                           {"$set": {"hobbies": hobbies}})


def set_child_gender(db, child_id, parent_id, gender):
    if gender in GENDERS:
        db.children.update_one({"_id": oid(child_id), "parent_id": oid(parent_id)},
                               {"$set": {"gender": gender}})


def get_child(db, child_id):
    return db.children.find_one({"_id": oid(child_id)})


def delete_child(db, child_id, parent_id):
    child_id = oid(child_id)
    db.children.delete_one({"_id": child_id, "parent_id": oid(parent_id)})
    db.connections.delete_many({"$or": [{"from_child": child_id}, {"to_child": child_id}]})


def find_matches(db, child):
    """People of the same gender and city, aged within 1 year (never crossing 18), with at
    least one same or *similar* hobby (word embeddings, see similarity.py). Sorted by match score."""
    if child.get("gender") not in GENDERS:
        return []
    lo, hi = age_range(child["age"])
    cursor = db.children.find({  # hard safety filters stay in the database query
        "gender": child["gender"],
        "city_key": child["city_key"],
        "age": {"$gte": lo, "$lte": hi},
        "parent_id": {"$ne": child["parent_id"]},
        "banned": {"$ne": True},
    })
    results = []
    for other in cursor:
        pairs = similarity.similar_pairs(child["hobbies"], other["hobbies"])
        if not pairs:
            continue
        same_hood = other.get("neighborhood", "").lower() == child.get("neighborhood", "").lower()
        results.append({"child": other, "shared": similarity.pair_labels(pairs),
                        "score": similarity.match_score(child, other, pairs),
                        "same_neighborhood": same_hood})
    results.sort(key=lambda r: (-r["score"], r["child"]["first_name"]))
    return results


# ---------- connections ----------
def connection_between(db, child_a, child_b):
    a, b = oid(child_a), oid(child_b)
    return db.connections.find_one({"$or": [
        {"from_child": a, "to_child": b}, {"from_child": b, "to_child": a}]})


def send_request(db, from_child, to_child):
    if from_child.get("banned") or to_child.get("banned"):  # banned accounts can't connect
        return None
    if not ages_can_match(from_child["age"], to_child["age"]):  # only age-1 .. age+1, never across 18
        return None
    if from_child.get("gender") not in GENDERS or from_child.get("gender") != to_child.get("gender"):
        return None  # never connect different genders
    if connection_between(db, from_child["_id"], to_child["_id"]):
        return None
    return db.connections.insert_one({
        "from_child": from_child["_id"], "to_child": to_child["_id"],
        "from_parent": from_child["parent_id"], "to_parent": to_child["parent_id"],
        "shared_hobbies": similarity.pair_labels(
            similarity.similar_pairs(from_child["hobbies"], to_child["hobbies"])),
        "status": "pending", "created_at": now(),
    }).inserted_id


def incoming_requests(db, parent_id):
    return list(db.connections.find({"to_parent": oid(parent_id), "status": "pending"}))


def outgoing_requests(db, parent_id):
    return list(db.connections.find({"from_parent": oid(parent_id), "status": "pending"}))


def accepted_connections(db, parent_id):
    pid = oid(parent_id)
    return list(db.connections.find({"status": "accepted", "$or": [{"from_parent": pid}, {"to_parent": pid}]}))


def respond_request(db, connection_id, parent_id, accept: bool):
    db.connections.update_one(
        {"_id": oid(connection_id), "to_parent": oid(parent_id), "status": "pending"},
        {"$set": {"status": "accepted" if accept else "declined", "responded_at": now()}},
    )


# ---------- meetups ----------
def get_meetup(db, connection_id):
    return db.meetups.find_one({"connection_id": oid(connection_id)})


def save_meetup_options(db, connection_id, options):
    db.meetups.update_one(
        {"connection_id": oid(connection_id)},
        {"$set": {"options": options, "chosen": None, "confirmed_by": [], "activities": None,
                  "updated_at": now()}},
        upsert=True,
    )


def choose_meetup_option(db, connection_id, index, parent_id):
    """The parent who picks an option confirms it; the other parent must confirm too."""
    db.meetups.update_one(
        {"connection_id": oid(connection_id)},
        {"$set": {"chosen": index, "confirmed_by": [oid(parent_id)], "activities": None,
                  "updated_at": now()}},
    )


def confirm_meetup(db, connection_id, parent_id):
    db.meetups.update_one(
        {"connection_id": oid(connection_id)},
        {"$addToSet": {"confirmed_by": oid(parent_id)}, "$set": {"updated_at": now()}},
    )


def save_activities(db, connection_id, activities):
    db.meetups.update_one({"connection_id": oid(connection_id)},
                          {"$set": {"activities": activities, "updated_at": now()}})
