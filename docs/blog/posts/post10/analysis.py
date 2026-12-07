from pathlib import Path
from urllib.request import urlretrieve

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).resolve().parent
SOURCE = "https://jse.amstat.org/v19n3/decock/AmesHousing.txt"
SEED = 6400
NUMERIC = [
    "Overall Qual", "Overall Cond", "Gr Liv Area", "Lot Area", "Year Built",
    "Year Remod/Add", "Total Bsmt SF", "Full Bath", "Garage Cars", "Fireplaces",
]
CATEGORICAL = ["Neighborhood", "Bldg Type", "House Style", "Kitchen Qual", "Central Air"]


def main():
    data_path = ROOT / "data" / "AmesHousing.txt"
    data_path.parent.mkdir(exist_ok=True)
    if not data_path.exists():
        urlretrieve(SOURCE, data_path)
    output = ROOT / "results"
    output.mkdir(exist_ok=True)
    data = pd.read_csv(data_path, sep="\t")
    train = data.loc[data["Yr Sold"] < 2010].reset_index(drop=True)
    test = data.loc[data["Yr Sold"] == 2010]
    features = NUMERIC + CATEGORICAL
    x_train, y_train = train[features], train["SalePrice"]
    x_test, y_test = test[features], test["SalePrice"]

    years = train["Yr Sold"].to_numpy()
    cv = [(np.flatnonzero(years < year), np.flatnonzero(years == year))
          for year in (2007, 2008, 2009)]
    preprocessing = ColumnTransformer([
        ("numeric", SimpleImputer(strategy="median"), NUMERIC),
        ("categorical", Pipeline([
            ("fill", SimpleImputer(strategy="most_frequent")),
            ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]), CATEGORICAL),
    ])
    candidates = {
        "Random forest": (RandomForestRegressor(n_estimators=150, random_state=SEED), {
            "model__max_features": [0.5, 1.0], "model__min_samples_leaf": [1, 4],
        }),
        "Gradient boosting": (GradientBoostingRegressor(random_state=SEED), {
            "model__max_depth": [2, 3], "model__learning_rate": [0.04, 0.08],
            "model__n_estimators": [200, 400],
        }),
    }
    fitted = {}
    tuning = []
    for name, (model, grid) in candidates.items():
        pipeline = Pipeline([("preprocess", preprocessing), ("model", model)])
        search = GridSearchCV(pipeline, grid, scoring="neg_mean_absolute_error", cv=cv, n_jobs=2)
        search.fit(x_train, y_train)
        fitted[name] = search.best_estimator_
        tuning.append({"Model": name, "CV MAE": -search.best_score_, **search.best_params_})
    pd.DataFrame(tuning).to_csv(output / "tuning.csv", index=False)

    selected = min(tuning, key=lambda entry: entry["CV MAE"])["Model"]
    benchmark = DummyRegressor(strategy="median").fit(x_train, y_train)
    metrics = []
    for name, model in {"Training median": benchmark, **fitted}.items():
        prediction = model.predict(x_test)
        metrics.append({
            "Model": name, "MAE": mean_absolute_error(y_test, prediction),
            "RMSE": root_mean_squared_error(y_test, prediction),
        })
    scores = pd.DataFrame(metrics)
    scores.to_csv(output / "test_metrics.csv", index=False)
    table = [
        "| Model | Test MAE | Test RMSE |",
        "|:--|--:|--:|",
    ]
    for row in scores.itertuples(index=False):
        table.append(f"| {row.Model} | ${row.MAE:,.0f} | ${row.RMSE:,.0f} |")
    (output / "test_table.md").write_text("\n".join(table) + "\n", encoding="utf-8")

    importance = permutation_importance(
        fitted[selected], x_test, y_test, scoring="neg_mean_absolute_error",
        n_repeats=20, random_state=SEED,
    )
    ranked = pd.DataFrame({
        "Feature": features, "Increase in MAE": importance.importances_mean,
        "Shuffle SD": importance.importances_std,
    }).sort_values("Increase in MAE", ascending=False)
    ranked.to_csv(output / "importance.csv", index=False)

    top = ranked.head(8).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    ax.barh(top["Feature"], top["Increase in MAE"], color="#236b79")
    ax.set(title=f"What drives the {selected.lower()} predictions?",
           xlabel="Increase in test MAE after shuffling one feature (USD)")
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)
    fig.savefig(output / "feature_importance.png", dpi=180)
    plt.close(fig)
    print(f"Training sales: {len(train)} | Test sales: {len(test)} | Selected: {selected}")
    print(scores.to_string(index=False))
    print(pd.DataFrame(tuning).to_string(index=False))
    print(ranked.head().to_string(index=False))


if __name__ == "__main__":
    main()
