import os
import requests
from functools import wraps
from pathlib import Path
from flask import Flask, request, jsonify, g
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from dotenv import load_dotenv

from database import init_db, get_db
from recommender import Recommender

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
SECRET = os.getenv("SECRET_KEY", "dev-only-change-me")
TOKEN_SALT = "recommendify-auth"
serializer = URLSafeTimedSerializer(SECRET, salt=TOKEN_SALT)

app = Flask(__name__)
CORS(app, origins=["http://localhost:5173", "http://127.0.0.1:5173"], supports_credentials=True)
init_db()
engine = Recommender()
CONTENT_WEIGHT = float(os.getenv("CONTENT_WEIGHT", "0.45"))
TMDB_KEY = os.getenv("TMDB_API_KEY", "").strip()

def token_for(user):
    return serializer.dumps({"id": user["id"], "email": user["email"]})

def current_user():
    auth = request.headers.get("Authorization", "")
    token = auth.replace("Bearer ", "", 1) if auth.startswith("Bearer ") else ""
    if not token:
        return None
    try:
        data = serializer.loads(token, max_age=60 * 60 * 24 * 7)
    except (BadSignature, SignatureExpired):
        return None
    with get_db() as db:
        row = db.execute("SELECT id,name,email,is_admin FROM users WHERE id=?", (data["id"],)).fetchone()
        return dict(row) if row else None

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            return jsonify({"error": "Please log in to continue."}), 401
        g.user = user
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            return jsonify({"error": "Please log in."}), 401
        if not user["is_admin"]:
            return jsonify({"error": "Administrator access required."}), 403
        g.user = user
        return fn(*args, **kwargs)
    return wrapper

def user_history(user_id):
    with get_db() as db:
        ratings = db.execute("SELECT movie_id,rating FROM ratings WHERE user_id=?", (user_id,)).fetchall()
        favorites = db.execute("SELECT movie_id FROM favorites WHERE user_id=?", (user_id,)).fetchall()
    return [(r["movie_id"], r["rating"]) for r in ratings], [f["movie_id"] for f in favorites]

@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "model_source": engine.source, "movie_count": len(engine.movies), "collaborative_available": engine.item_cf is not None})

@app.post("/api/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    name, email, password = (data.get("name") or "").strip(), (data.get("email") or "").strip().lower(), data.get("password") or ""
    if not name or not email or len(password) < 8:
        return jsonify({"error": "Enter your name, valid email and a password of at least 8 characters."}), 400
    try:
        with get_db() as db:
            cur = db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",
                             (name, email, generate_password_hash(password)))
            user = db.execute("SELECT id,name,email,is_admin FROM users WHERE id=?", (cur.lastrowid,)).fetchone()
        user = dict(user)
        return jsonify({"token": token_for(user), "user": user}), 201
    except Exception:
        return jsonify({"error": "That email may already be registered."}), 409

@app.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    email, password = (data.get("email") or "").strip().lower(), data.get("password") or ""
    with get_db() as db:
        user = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Incorrect email or password."}), 401
    public = {"id": user["id"], "name": user["name"], "email": user["email"], "is_admin": user["is_admin"]}
    return jsonify({"token": token_for(public), "user": public})

@app.get("/api/auth/me")
@login_required
def me():
    return jsonify({"user": g.user})

@app.get("/api/movies")
def movies():
    q = request.args.get("q", "").strip()
    genre = request.args.get("genre", "").strip()
    limit = min(int(request.args.get("limit", 100)), 300)
    return jsonify({"items": engine.list_movies(q, genre, limit), "genres": sorted({g for x in engine.movies["genres"] for g in str(x).replace(",", "|").split("|") if g and g != "(no genres listed)"})})

@app.get("/api/movies/<int:movie_id>")
def movie_detail(movie_id):
    movie = engine.get_movie(movie_id)
    if not movie:
        return jsonify({"error": "Movie not found."}), 404
    with get_db() as db:
        avg = db.execute("SELECT AVG(rating) AS avg_rating, COUNT(*) AS count FROM ratings WHERE movie_id=?", (movie_id,)).fetchone()
    movie["community_rating"] = round(avg["avg_rating"], 2) if avg["avg_rating"] else None
    movie["rating_count"] = avg["count"]
    if TMDB_KEY:
        links_path = BASE_DIR / "data" / "links.csv"
        tmdb_id = None
        if links_path.exists():
            import pandas as pd
            links = pd.read_csv(links_path)
            match = links[links["movieId"] == movie_id]
            if not match.empty and "tmdbId" in match:
                tmdb_id = match.iloc[0]["tmdbId"]
        if tmdb_id:
            try:
                resp = requests.get(f"https://api.themoviedb.org/3/movie/{int(tmdb_id)}",
                                    params={"api_key": TMDB_KEY}, timeout=5)
                if resp.ok:
                    details = resp.json()
                    movie["overview"] = details.get("overview") or movie["overview"]
                    movie["poster"] = ("https://image.tmdb.org/t/p/w500" + details["poster_path"]) if details.get("poster_path") else movie["poster"]
                    movie["runtime"] = details.get("runtime")
                movie["tmdb_attribution"] = "Movie data and images: TMDB"
            except requests.RequestException:
                pass
    return jsonify({"movie": movie})

@app.post("/api/ratings")
@login_required
def rate_movie():
    data = request.get_json(silent=True) or {}
    try:
        movie_id, rating = int(data.get("movie_id")), float(data.get("rating"))
        if not engine.get_movie(movie_id) or not 1 <= rating <= 5:
            raise ValueError()
    except (TypeError, ValueError):
        return jsonify({"error": "Choose a valid movie and a rating from 1 to 5."}), 400
    with get_db() as db:
        db.execute("""INSERT INTO ratings(user_id,movie_id,rating,updated_at) VALUES(?,?,?,CURRENT_TIMESTAMP)
                      ON CONFLICT(user_id,movie_id) DO UPDATE SET rating=excluded.rating,updated_at=CURRENT_TIMESTAMP""",
                   (g.user["id"], movie_id, rating))
    return jsonify({"message": "Rating saved.", "rating": rating})

@app.get("/api/ratings")
@login_required
def my_ratings():
    with get_db() as db:
        rows = db.execute("SELECT movie_id,rating FROM ratings WHERE user_id=? ORDER BY updated_at DESC", (g.user["id"],)).fetchall()
    return jsonify({"items": [{"movie": engine.get_movie(r["movie_id"]), "rating": r["rating"]} for r in rows if engine.get_movie(r["movie_id"])]})

@app.post("/api/favorites/<int:movie_id>")
@login_required
def toggle_favorite(movie_id):
    if not engine.get_movie(movie_id):
        return jsonify({"error": "Movie not found."}), 404
    with get_db() as db:
        existing = db.execute("SELECT 1 FROM favorites WHERE user_id=? AND movie_id=?", (g.user["id"], movie_id)).fetchone()
        if existing:
            db.execute("DELETE FROM favorites WHERE user_id=? AND movie_id=?", (g.user["id"], movie_id))
            saved = False
        else:
            db.execute("INSERT INTO favorites(user_id,movie_id) VALUES(?,?)", (g.user["id"], movie_id))
            saved = True
    return jsonify({"saved": saved})

@app.get("/api/favorites")
@login_required
def favorites():
    with get_db() as db:
        rows = db.execute("SELECT movie_id FROM favorites WHERE user_id=? ORDER BY created_at DESC", (g.user["id"],)).fetchall()
    return jsonify({"items": [engine.get_movie(r["movie_id"]) for r in rows if engine.get_movie(r["movie_id"])]})

@app.get("/api/recommendations")
@login_required
def recommendations():
    ratings, favorites = user_history(g.user["id"])
    alpha = max(0.0, min(1.0, CONTENT_WEIGHT))
    result = engine.recommend(ratings, favorites, alpha=alpha, limit=min(int(request.args.get("limit", 12)), 40))
    result["rated_count"] = len(ratings)
    return jsonify(result)

@app.get("/api/analytics")
@login_required
def analytics():
    with get_db() as db:
        own_ratings = db.execute("SELECT COUNT(*) AS n, AVG(rating) AS avg FROM ratings WHERE user_id=?", (g.user["id"],)).fetchone()
        own_favs = db.execute("SELECT COUNT(*) AS n FROM favorites WHERE user_id=?", (g.user["id"],)).fetchone()
        top_genres = db.execute("""
            SELECT m.genres, COUNT(*) AS n FROM ratings r
            JOIN (SELECT id, '' AS genres FROM users LIMIT 0) x ON 1=0
            GROUP BY m.genres
        """).fetchall() if False else []
        totals = db.execute("SELECT COUNT(*) AS ratings, COUNT(DISTINCT user_id) AS users FROM ratings").fetchone()
    genre_counts = {}
    for row in engine.movies.itertuples():
        genre = str(row.genres).replace(",", "|").split("|")
        if genre:
            genre_counts[genre[0]] = genre_counts.get(genre[0], 0) + 1
    return jsonify({
        "my_ratings": own_ratings["n"], "my_average_rating": round(own_ratings["avg"], 2) if own_ratings["avg"] else 0,
        "my_favorites": own_favs["n"], "catalog_size": len(engine.movies),
        "dataset_ratings": len(engine.ratings), "registered_users": totals["users"],
        "website_ratings": totals["ratings"],
        "genre_distribution": [{"genre": k, "count": v} for k, v in sorted(genre_counts.items(), key=lambda x: -x[1])[:8]]
    })

@app.get("/api/admin/overview")
@admin_required
def admin_overview():
    with get_db() as db:
        users = db.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
        ratings = db.execute("SELECT COUNT(*) n FROM ratings").fetchone()["n"]
        favorites = db.execute("SELECT COUNT(*) n FROM favorites").fetchone()["n"]
        recent = db.execute("SELECT name,email,created_at FROM users ORDER BY id DESC LIMIT 8").fetchall()
        top = db.execute("SELECT movie_id,AVG(rating) avg,COUNT(*) n FROM ratings GROUP BY movie_id HAVING n>=1 ORDER BY n DESC LIMIT 8").fetchall()
    return jsonify({
        "users": users, "ratings": ratings, "favorites": favorites, "movies": len(engine.movies),
        "recent_users": [dict(x) for x in recent],
        "top_rated": [{"movie": engine.get_movie(x["movie_id"]), "average": round(x["avg"], 2), "count": x["n"]} for x in top if engine.get_movie(x["movie_id"])]
    })

@app.post("/api/admin/reload-model")
@admin_required
def reload_model():
    engine.reload()
    return jsonify({"message": "Recommendation model reloaded.", "movie_count": len(engine.movies), "collaborative_available": engine.item_cf is not None})

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    print(f"RECOMMENDIFY AI API running at http://127.0.0.1:{port}")
    print(f"Catalog: {engine.source} | Movies: {len(engine.movies)} | Collaborative model: {'ready' if engine.item_cf is not None else 'not loaded'}")
    app.run(host="127.0.0.1", port=port, debug=True)
