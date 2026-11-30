from pathlib import Path
import os, time
import pandas as pd
import requests
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env")
KEY = os.getenv("TMDB_API_KEY", "").strip()
DATA = BASE / "data"

def main():
    if not KEY:
        raise SystemExit("Add TMDB_API_KEY to backend/.env first.")
    movies_file, links_file = DATA / "movies.csv", DATA / "links.csv"
    if not movies_file.exists() or not links_file.exists():
        raise SystemExit("Run python import_movielens.py first.")
    movies, links = pd.read_csv(movies_file), pd.read_csv(links_file)
    if "poster_path" not in movies:
        movies["poster_path"] = ""
    merged = movies.merge(links[["movieId", "tmdbId"]], on="movieId", how="left")
    total = len(merged)
    for n, row in merged.iterrows():
        if pd.notna(row.get("poster_path")) and str(row.get("poster_path")).strip():
            continue
        tmdb_id = row.get("tmdbId")
        if pd.isna(tmdb_id):
            continue
        try:
            response = requests.get(
                f"https://api.themoviedb.org/3/movie/{int(tmdb_id)}",
                params={"api_key": KEY}, timeout=10
            )
            if response.ok:
                movies.loc[movies["movieId"] == row["movieId"], "poster_path"] = response.json().get("poster_path") or ""
        except requests.RequestException as exc:
            print("Skipped", row["title"], exc)
        if n % 100 == 0:
            print(f"Checked {n}/{total} movies")
        time.sleep(0.05)
    movies.to_csv(movies_file, index=False)
    print("Poster paths saved to", movies_file)
    print("Restart Flask to reload the catalog.")

if __name__ == "__main__":
    main()
