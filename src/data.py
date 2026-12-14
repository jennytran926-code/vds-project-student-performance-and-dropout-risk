import pandas as pd
from paths import DATA_FILE
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

df = pd.read_csv(DATA_FILE)


def apply_filter(
    age_range,
    gender,
    first_generation,
    family_income_level,
    course_type,
    study_mode,
    semester,
):
    d = df
    if gender:
        d = d[d["gender"] == gender]
    if first_generation is not None:
        d = d[d["first_generation"] == first_generation]
    if family_income_level:
        d = d[d["family_income_level"] == family_income_level]
    if course_type:
        d = d[d["course_type"] == course_type]
    if study_mode:
        d = d[d["study_mode"] == study_mode]
    if semester:
        d = d[d["semester"] == semester]
    d = d[d["age"].between(*age_range)]

    return d


work_labels = ["0", "1-10", "11-20", "21-30", "30+"]
df["work_bin"] = pd.cut(
    df["weekly_work_hours"], bins=[-1, 0, 10, 20, 30, float("inf")], labels=work_labels
)

TARGET = "dropout"
income_order = {"Low": 0, "Middle": 1, "High": 2}

REDUNDANT_R = 0.7
TOP_K = 10
ACRONYMS = {"gpa": "GPA", "lms": "LMS"}
ID_COLUMNS = [c for c in df.select_dtypes("number") if df[c].nunique() == len(df)]


def model_matrix(d: pd.DataFrame) -> pd.DataFrame:
    X = d.select_dtypes("number").copy()
    X["family_income_level"] = d["family_income_level"].map(income_order)
    return X.drop(columns=[TARGET, *ID_COLUMNS])


def prettify_colnames(col: str) -> str:
    """weekly_work_hours -> 'Weekly work hours', gpa_semester_1 -> 'GPA semester 1'"""
    label = " ".join(ACRONYMS.get(w, w) for w in col.split("_"))
    return label[0].upper() + label[1:]


def fit_coefficients(X: pd.DataFrame, y: pd.Series) -> pd.Series:
    X_std = StandardScaler().fit_transform(X)
    model = LogisticRegression(max_iter=1000).fit(X_std, y)
    return pd.Series(model.coef_[0], index=X.columns)


def select_features(d: pd.DataFrame) -> list[str]:
    # keep only features that are not highly correlated with each other, and return the top K most relevant features
    X = model_matrix(d).dropna()
    y = d.loc[X.index, TARGET]
    corr = X.corr().abs()
    by_relevance = X.corrwith(y).abs().sort_values(ascending=False).index

    kept: list[str] = []
    for col in by_relevance:
        if all(corr.loc[col, k] < REDUNDANT_R for k in kept):
            kept.append(col)

    coefs = fit_coefficients(X[kept], y)
    return list(coefs.abs().nlargest(TOP_K).index)


features = {col: prettify_colnames(col) for col in select_features(df)}


def feature_importance(d):
    X = model_matrix(d)[list(features)].dropna()
    X = X.loc[
        :, X.nunique() > 1
    ]  # remove features that have only one value after filtering
    y = d.loc[X.index, TARGET]

    if len(X) < 200 or y.nunique() < 2:
        return None

    coefs = fit_coefficients(X, y)
    return coefs.rename(features)
