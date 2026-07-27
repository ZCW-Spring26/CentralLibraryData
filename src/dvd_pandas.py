import pandas as pd
from pathlib import Path
import ast

movies_file = Path("data/movies-archive/movies_metadata.csv")
credit_file = Path("data/movies-archive/credits.csv")
json_file = Path("data/dvdout_panda.json")
missing_file = Path("data/dvdout_missing.json")

GENRE_RATING_MAP = {
    "Horror": "R",
    "Crime": "R",
    "War": "R",
    "Thriller": "R",
    "Action": "PG-13",
    "Adventure": "PG-13",
    "Science Fiction": "PG-13",
    "Fantasy": "PG-13",
    "Mystery": "PG-13",
    "Drama": "PG-13",
    "Romance": "PG-13",
    "Comedy": "PG",
    "Family": "PG",
    "Animation": "PG",
    "Music": "PG",
    "History": "PG",
    "Documentary": "G",
}

# order matters - most restrictive first
RATING_PRIORITY = ["R", "PG-13", "PG", "G"]


def get_director(crew_string):
    try:
        crew_list = ast.literal_eval(crew_string)
    except (ValueError, SyntaxError):
        return "Unknown"

    for member in crew_list:
        if member.get("job") == "Director":
            return member.get("name")
    return "Unknown"


def get_genres(genres_string):
    try:
        genres_list = ast.literal_eval(genres_string)
        if not isinstance(genres_list, list):
            return "Unknown"
        names = []
        for g in genres_list:
            if isinstance(g, dict) and "name" in g:
                names.append(str(g["name"]))
        return ", ".join(names) if names else "Unknown"
    except (ValueError, SyntaxError):
        return "Unknown"


def get_rating_from_genre(genre_string):
    if not genre_string or genre_string == "Unknown":
        return "NR"

    genre_list = [g.strip() for g in genre_string.split(",")]
    matched_ratings = {GENRE_RATING_MAP[g] for g in genre_list if g in GENRE_RATING_MAP}

    if not matched_ratings:
        return "NR"

    for rating in RATING_PRIORITY:
        if rating in matched_ratings:
            return rating

    return "NR"


if __name__ == "__main__":
    movies_df = pd.read_csv(movies_file, low_memory=False)
    credits_df = pd.read_csv(credit_file)

    # id columns must match types to merge cleanly
    movies_df["id"] = movies_df["id"].astype(str)
    credits_df["id"] = credits_df["id"].astype(str)
    credits_df["director"] = credits_df["crew"].apply(get_director)

    merged_df = movies_df.merge(
        credits_df[["id", "director"]],
        on="id",
        how="left"
    )

    merged_df["director"] = merged_df["director"].fillna("Unknown")
    merged_df["genre"] = merged_df["genres"].apply(get_genres)
    merged_df["rating"] = merged_df["genre"].apply(get_rating_from_genre)
    merged_df = merged_df.rename(columns={"id": "recordID"})

    output_df = merged_df[["recordID", "title", "director", "runtime", "rating", "genre"]]
    output_df = output_df.rename(columns={"runtime": "duration"})

    output_df.to_json(json_file, orient="records", indent=4)

    print(f"Total movies written: {len(output_df)}")

    # write out movies missing genre or rating for review
    missing_df = output_df[
        (output_df["genre"] == "Unknown") | (output_df["rating"] == "NR")
    ]
    missing_df.to_json(missing_file, orient="records", indent=4)