import os
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

# A small catalog keeps the interface usable before MovieLens is imported.
STARTER_MOVIES = [
    (1, "The Shawshank Redemption", 1994, "Drama", "Two imprisoned men bond over years of hope and friendship."),
    (2, "The Dark Knight", 2008, "Action|Crime|Drama", "A masked hero faces a criminal mastermind in Gotham."),
    (3, "Inception", 2010, "Action|Sci-Fi|Thriller", "A thief enters dreams to steal and plant ideas."),
    (4, "Interstellar", 2014, "Adventure|Drama|Sci-Fi", "Explorers travel beyond Earth in search of humanity's future."),
    (5, "The Matrix", 1999, "Action|Sci-Fi", "A hacker discovers reality is a simulated system."),
    (6, "The Grand Budapest Hotel", 2014, "Comedy|Drama", "A hotel concierge and lobby boy become involved in an adventure."),
    (7, "Spirited Away", 2001, "Animation|Adventure|Fantasy", "A young girl enters a mysterious world of spirits."),
    (8, "Parasite", 2019, "Comedy|Drama|Thriller", "Two families become entangled across a sharp social divide."),
    (9, "The Social Network", 2010, "Drama", "The creation of a social networking company changes friendships."),
    (10, "Mad Max: Fury Road", 2015, "Action|Adventure|Sci-Fi", "Survivors cross a dangerous post-apocalyptic wasteland."),
    (11, "Arrival", 2016, "Drama|Sci-Fi|Mystery", "A linguist works to communicate with visitors from space."),
    (12, "Whiplash", 2014, "Drama|Music", "A young drummer faces an intense music instructor."),
    (13, "The Martian", 2015, "Adventure|Drama|Sci-Fi", "An astronaut uses science and ingenuity to survive on Mars."),
    (14, "Knives Out", 2019, "Comedy|Crime|Mystery", "A detective investigates a family's complicated mystery."),
    (15, "Coco", 2017, "Animation|Adventure|Family", "A boy journeys into the Land of the Dead through music."),
    (16, "Spider-Man: Into the Spider-Verse", 2018, "Action|Adventure|Animation", "A teenager discovers a multiverse of heroes."),
    (17, "Get Out", 2017, "Horror|Mystery|Thriller", "A weekend visit reveals unsettling secrets."),
    (18, "La La Land", 2016, "Comedy|Drama|Music", "An aspiring actor and jazz musician pursue their dreams."),
    (19, "The Lord of the Rings: The Fellowship of the Ring", 2001, "Adventure|Fantasy", "A group begins a quest to protect a powerful ring."),
    (20, "Finding Nemo", 2003, "Animation|Adventure|Comedy", "A cautious fish crosses the ocean to find his son."),
    (21, "Everything Everywhere All at Once", 2022, "Action|Adventure|Comedy|Sci-Fi", "An ordinary woman faces a multiverse-spanning crisis."),
    (22, "Dune", 2021, "Adventure|Drama|Sci-Fi", "A young heir travels to a desert planet of great importance."),
    (23, "The Prestige", 2006, "Drama|Mystery|Sci-Fi", "Two rival magicians become consumed by competition."),
    (24, "Paddington 2", 2017, "Adventure|Comedy|Family", "A kind bear brings a community together."),
    (25, "The Silence of the Lambs", 1991, "Crime|Drama|Thriller", "An FBI trainee seeks help solving a disturbing case."),
]

class Recommender:
    def __init__(self):
        self.movies = pd.DataFrame()
        self.ratings = pd.DataFrame()
        self.tfidf = None
        self.content_matrix = None
        self.item_cf = None
        self.movie_ids = []
        self.id_to_idx = {}
        self.source = "starter catalog"
        self.reload()

    def reload(self):
        movies_path = DATA_DIR / "movies.csv"
        ratings_path = DATA_DIR / "ratings.csv"
        if movies_path.exists():
            movies = pd.read_csv(movies_path)
            # MovieLens movies.csv columns: movieId,title,genres
            if "movieId" in movies.columns:
                movies = movies.rename(columns={"movieId": "id"})
            if "id" not in movies.columns:
                movies["id"] = range(1, len(movies) + 1)
            if "genres" not in movies.columns:
                movies["genres"] = ""
            if "year" not in movies.columns:
                movies["year"] = movies["title"].astype(str).str.extract(r"\((\d{4})\)").fillna("")
            if "overview" not in movies.columns:
                movies["overview"] = ""
            if "poster_path" not in movies.columns:
                movies["poster_path"] = ""
            self.movies = movies
            self.source = "MovieLens"
        else:
            self.movies = pd.DataFrame(STARTER_MOVIES, columns=["id", "title", "year", "genres", "overview"])
            self.movies["poster_path"] = ""
            self.source = "starter catalog — import MovieLens for full dataset"

        if ratings_path.exists():
            ratings = pd.read_csv(ratings_path)
            self.ratings = ratings if {"userId", "movieId", "rating"}.issubset(ratings.columns) else pd.DataFrame()
        else:
            self.ratings = pd.DataFrame()

        self.movies["id"] = pd.to_numeric(self.movies["id"], errors="coerce")
        self.movies = self.movies.dropna(subset=["id"]).copy()
        self.movies["id"] = self.movies["id"].astype(int)
        for col in ["title", "genres", "overview", "poster_path"]:
            if col not in self.movies:
                self.movies[col] = ""
            self.movies[col] = self.movies[col].fillna("").astype(str)
        if "year" not in self.movies:
            self.movies["year"] = ""
        self.movies["year"] = self.movies["year"].fillna("").astype(str)
        self.movies["features"] = (
            self.movies["genres"].str.replace("|", " ", regex=False) + " " +
            self.movies["title"] + " " + self.movies["overview"]
        )
        self.movie_ids = self.movies["id"].tolist()
        self.id_to_idx = {mid: idx for idx, mid in enumerate(self.movie_ids)}

        self.tfidf = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1)
        self.content_matrix = self.tfidf.fit_transform(self.movies["features"].tolist())

        self.item_cf = None
        if not self.ratings.empty:
            valid = self.ratings[self.ratings["movieId"].isin(self.movie_ids)]
            if not valid.empty:
                pivot = valid.pivot_table(index="userId", columns="movieId", values="rating", fill_value=0)
                # Center ratings by each user's mean; zero means no observed preference.
                means = pivot.replace(0, np.nan).mean(axis=1).fillna(0)
                centered = pivot.sub(means, axis=0).fillna(0)
                item_vectors = centered.T.values
                sim = cosine_similarity(item_vectors)
                self.item_cf = pd.DataFrame(sim, index=pivot.columns.astype(int), columns=pivot.columns.astype(int))

    def movie_dict(self, row):
        poster = str(row.get("poster_path", "") or "")
        if poster and poster.lower() != "nan" and poster.startswith("/"):
            poster = "https://image.tmdb.org/t/p/w500" + poster
        elif not poster.lower().startswith("http"):
            poster = ""
        return {
            "id": int(row["id"]),
            "title": str(row["title"]),
            "year": str(row.get("year", "")),
            "genres": [g for g in str(row.get("genres", "")).replace(",", "|").split("|") if g and g != "(no genres listed)"],
            "overview": str(row.get("overview", "")),
            "poster": poster,
        }

    def list_movies(self, q="", genre="", limit=100):
        df = self.movies
        if q:
            df = df[df["title"].str.contains(q, case=False, na=False)]
        if genre:
            df = df[df["genres"].str.contains(genre, case=False, na=False)]
        return [self.movie_dict(row) for _, row in df.head(limit).iterrows()]

    def get_movie(self, movie_id):
        rows = self.movies[self.movies["id"] == int(movie_id)]
        return self.movie_dict(rows.iloc[0]) if not rows.empty else None

    def content_scores(self, rated_movies):
        # rated_movies: list of (movie_id, rating); positive ratings form a weighted profile.
        scores = np.zeros(len(self.movies), dtype=float)
        valid = [(int(mid), float(r)) for mid, r in rated_movies if int(mid) in self.id_to_idx]
        if not valid:
            return scores
        profile = None
        for mid, rating in valid:
            vec = self.content_matrix[self.id_to_idx[mid]]
            weight = max(0.0, rating - 2.5)
            if weight == 0:
                continue
            profile = vec.multiply(weight) if profile is None else profile + vec.multiply(weight)
        if profile is None:
            return scores
        profile = profile / max(1.0, sum(max(0.0, r - 2.5) for _, r in valid))
        return cosine_similarity(profile, self.content_matrix).ravel()

    def collaborative_scores(self, rated_movies):
        scores = np.zeros(len(self.movies), dtype=float)
        if self.item_cf is None or not rated_movies:
            return scores
        weighted = np.zeros(len(self.movies), dtype=float)
        denom = np.zeros(len(self.movies), dtype=float)
        for mid, rating in rated_movies:
            mid = int(mid)
            if mid not in self.item_cf.index:
                continue
            preference = float(rating) - 3.0
            sims = self.item_cf.loc[mid]
            for candidate, sim in sims.items():
                idx = self.id_to_idx.get(int(candidate))
                if idx is None or int(candidate) == mid:
                    continue
                weighted[idx] += float(sim) * preference
                denom[idx] += abs(float(sim))
        raw = np.divide(weighted, denom, out=np.zeros_like(weighted), where=denom > 0)
        # Map signed preference estimates to 0..1.
        scores = np.clip((raw + 2.0) / 4.0, 0, 1)
        return scores

    @staticmethod
    def normalize(scores):
        scores = np.asarray(scores, dtype=float)
        if scores.size == 0:
            return scores
        lo, hi = np.min(scores), np.max(scores)
        if hi - lo < 1e-9:
            return np.zeros_like(scores)
        return (scores - lo) / (hi - lo)

    def recommend(self, rated_movies, favorites, alpha=0.45, limit=10):
        content = self.normalize(self.content_scores(rated_movies))
        collaborative = self.normalize(self.collaborative_scores(rated_movies))
        has_cf = self.item_cf is not None and any(int(mid) in self.id_to_idx for mid, _ in rated_movies)
        # If no user history, use a content/popularity-safe fallback; don't fake personalization.
        if not rated_movies:
            popularity = np.zeros(len(self.movies))
            if not self.ratings.empty:
                counts = self.ratings.groupby("movieId")["rating"].count()
                popularity = np.array([np.log1p(counts.get(mid, 0)) for mid in self.movie_ids])
                popularity = self.normalize(popularity)
            hybrid = 0.75 * popularity + 0.25 * content
            mode = "Popular picks — rate movies to personalize"
        elif not has_cf:
            hybrid = content
            mode = "Content-based fallback — import MovieLens ratings for collaborative signal"
        else:
            hybrid = alpha * content + (1 - alpha) * collaborative
            mode = "Hybrid: content + collaborative"
        rated_ids = {int(mid) for mid, _ in rated_movies}
        excluded = rated_ids | {int(x) for x in favorites}
        ranked = np.argsort(-hybrid)
        results = []
        for idx in ranked:
            mid = self.movie_ids[idx]
            if mid in excluded:
                continue
            movie = self.movie_dict(self.movies.iloc[idx])
            movie["score"] = round(float(hybrid[idx]), 4)
            movie["content_score"] = round(float(content[idx]), 4)
            movie["collaborative_score"] = round(float(collaborative[idx]), 4)
            movie["reason"] = (
                "Matches the genres and descriptions of movies you rated highly."
                if rated_movies else "Popular starting point. Rate a few movies to personalize your feed."
            )
            results.append(movie)
            if len(results) >= limit:
                break
        return {"items": results, "mode": mode, "alpha": alpha, "collaborative_available": self.item_cf is not None}
