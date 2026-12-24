from pathlib import Path
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA = Path(__file__).parent / "data"

projects = pd.read_csv(DATA / "projects.csv")

components = pd.read_csv(DATA / "components.csv")

vectorizer = TfidfVectorizer(
    stop_words="english",
    max_df=0.4
)

matrix = vectorizer.fit_transform(
    projects["description"]
)

def find_projects(text):

    query = vectorizer.transform([text])

    scores = cosine_similarity(
        query,
        matrix
    )[0]

    results = projects.assign(
        similarity=scores
    )

    matches = results[
        results["similarity"] > 0
    ]

    return matches.nlargest(3, "similarity")

def ai_recommend_components(text, *, trace=None):

    matches = find_projects(text)

    if matches.empty:
        return components.iloc[0:0].copy()

    best_match = matches.iloc[0]

    if best_match["similarity"] < 0.25:
        return components.iloc[0:0].copy()

    ids = str(best_match["component_ids"]).split(";")

    ids = [int(component_id) for component_id in ids]

    recommended = components[
        components["id"].isin(ids)
    ]

    if trace is not None:
        trace["project"] = (int(best_match.project_id), best_match.description,
                            float(best_match.similarity))
        for name in recommended.name:
            trace["reasons"].setdefault(name, []).append("Similar project")
    return recommended

if __name__ == "__main__":

    text = input("Describe your project: ")

    matches = find_projects(text)

    print("\nSIMILAR PROJECTS\n")

    for row in matches.itertuples():

        print(
            f"{row.similarity:.3f} | {row.description}"
        )

    recommendations = ai_recommend_components(text)

    print("\nRECOMMENDED COMPONENTS\n")

    if recommendations.empty:

        print("No sufficiently similar project found.")

    else:

        print(
            recommendations[
                ["name", "category", "price_gbp"]
            ].to_string(index=False)
        )

        total = recommendations["price_gbp"].sum()

        print(f"\nEstimated price: £{total:.2f}")
