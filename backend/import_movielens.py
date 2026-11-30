from pathlib import Path
import io
import zipfile
import requests

DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_DIR.mkdir(exist_ok=True)
URL = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"

def main():
    print("Downloading MovieLens latest-small...")
    response = requests.get(URL, timeout=90)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        prefix = "ml-latest-small/"
        for name in ["movies.csv", "ratings.csv", "links.csv", "tags.csv"]:
            source = prefix + name
            if source in archive.namelist():
                (DATA_DIR / name).write_bytes(archive.read(source))
    print(f"Imported CSV files into: {DATA_DIR}")
    print("Restart Flask so the recommendation model reloads.")

if __name__ == "__main__":
    main()
