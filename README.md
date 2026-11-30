# RECOMMENDIFY AI — Hybrid Movie Recommendation System

A full-stack B.Tech AI/ML project built with **React + Flask + SQLite + scikit-learn**.
It combines:
- **Content-based filtering:** TF-IDF over movie genres and metadata + cosine similarity.
- **Collaborative filtering:** item-item collaborative similarity learned from the MovieLens user-rating matrix.
- **Hybrid ranking:** normalized content and collaborative scores combined with a configurable weight.

> This is a working starter project, not a production streaming service. MovieLens ratings are research data, not live platform activity. TMDB posters/details are optional and require your own API key.

## Features
- Registration, login and logout
- Browse/search/filter movies
- Movie details and rating (1–5 stars)
- Favorites
- Personalized Top-N hybrid recommendations
- Explanation of recommendation signals
- Analytics dashboard
- Admin dashboard (first registered user can be promoted with the command below)
- MovieLens import script
- Responsive dark cinematic interface

## Requirements
- Windows 10/11, macOS or Linux
- Python 3.10+
- Node.js 18+
- Internet connection for first-time MovieLens download and optional TMDB poster lookup

## 1. Project structure

```text
RECOMMENDIFY_AI/
├── backend/
│   ├── app.py
│   ├── database.py
│   ├── recommender.py
│   ├── import_movielens.py
│   ├── requirements.txt
│   ├── .env.example
│   └── data/
│       └── (MovieLens CSV files are created here)
└── frontend/
    ├── package.json
    ├── index.html
    └── src/
        ├── main.jsx
        ├── App.jsx
        └── styles.css
```

## 2. Backend setup (Windows PowerShell)

Open VS Code, open the `RECOMMENDIFY_AI` folder, then:

```powershell
cd backend
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks activation, run this once in the current terminal:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### Download and import MovieLens

```powershell
python import_movielens.py
```

This downloads the public **MovieLens latest-small** dataset and imports movies and ratings into `backend/data/`. The app reads these files for its recommendation model.

### Start Flask

```powershell
python app.py
```

Backend URL: `http://127.0.0.1:5000`

The API initializes the SQLite database automatically.

## 3. Frontend setup

Open a **second terminal** in VS Code:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`).

## 4. Make your account an administrator

Register normally in the website. Then open a third terminal:

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -c "from database import init_db, get_db; init_db(); db=get_db(); email=input('Account email: ').strip().lower(); db.execute('UPDATE users SET is_admin=1 WHERE email=?',(email,)); db.commit(); print('Admin role updated for', email)"
```

Log out and log in again so the new role is reflected in your session.

## 5. Optional: TMDB posters and movie details

1. Create an account at https://www.themoviedb.org/ and request an API key.
2. Put the key in `backend/.env` as `TMDB_API_KEY=your_key`.
3. Run `python enrich_posters_tmdb.py` from the backend folder to populate poster paths using MovieLens TMDB IDs. This can take a few minutes.
4. Restart Flask.

The frontend uses TMDB image URLs when a poster path is available. Without a key/poster path, it displays a designed fallback card. TMDB attribution and usage are subject to TMDB's terms.

## 6. How the hybrid model works

For a user `u` and candidate movie `i`:

`Hybrid(u,i) = α × Content(u,i) + (1 − α) × Collaborative(u,i)`

- Content score: cosine similarity between a user's liked-movie profile and candidate movie TF-IDF vectors.
- Collaborative score: item-item similarity learned from MovieLens ratings, weighted by the user's own rated movies.
- Default α = 0.45. Change `CONTENT_WEIGHT` in `backend/.env` (0 to 1).
- Scores are normalized to comparable 0–1 ranges before combining.
- If the user has not rated movies, the engine falls back to content/popularity-based recommendations rather than pretending collaborative personalization exists.

The model is intentionally transparent and explainable. It is a classical machine-learning recommender, not a deep-learning model.

## 7. Evaluation

For an academic evaluation, use a held-out test set and report:
- RMSE / MAE for rating prediction (if you implement rating prediction)
- Precision@K, Recall@K and NDCG@K for ranked recommendations

Do not copy illustrative numbers into your report. Calculate metrics from your own train/test split. This starter project includes live product analytics but does not claim benchmark scores.

## 8. Troubleshooting

- **API not reachable:** make sure Flask is running on port 5000.
- **CORS/network error:** use the Vite URL and keep Flask running.
- **No personalized results:** rate at least 3–5 movies first.
- **Collaborative signal unavailable:** run `python import_movielens.py` successfully.
- **Movie posters missing:** add a valid TMDB API key or use the fallback artwork.
- **Port 5000 already in use:** set `PORT=5001` in `.env` and update `VITE_API_URL` in `frontend/.env`.

## Dataset references
- MovieLens: https://grouplens.org/datasets/movielens/
- scikit-learn: https://scikit-learn.org/
- TMDB developer docs: https://developer.themoviedb.org/

## Academic note
Use this project as a learning base. Understand the algorithms, test the system with your own data, cite the datasets and libraries, and explain limitations such as rating sparsity, cold start and popularity bias.
