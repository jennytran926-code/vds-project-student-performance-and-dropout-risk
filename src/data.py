import pandas as pd
from paths import DATA_FILE
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

df = pd.read_csv(DATA_FILE)

def apply_filter(age_range, gender, first_generation, family_income_level, course_type, study_mode, semester):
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
df["work_bin"] = pd.cut(df["weekly_work_hours"], bins=[-1, 0, 10, 20, 30, float("inf")], labels = work_labels)

features = {
      "weekly_work_hours": "Weekly work hours",
      "attendance_rate": "Attendance rate",
      "gpa_semester_2": "GPA semester 2",
      "family_income_level": "Family income level",
      "sleep_hours": "Sleep hours",
      "stress_level": "Stress level",
      "missed_deadlines": "Missed deadlines",
      "first_generation": "First generation",
      "scholarship_holder": "Scholarship holder",
      }

income_order = {"Low": 0, "Middle": 1, "High": 2}
def feature_importance(d):
    X = d[list(features)].copy()
    X["family_income_level"] = X["family_income_level"].map(income_order) 
    X = X.dropna()
    y = d.loc[X.index, "dropout"]

    if len(X) < 200 or y.nunique() < 2:    
        return None

    X_std = StandardScaler().fit_transform(X)
    model = LogisticRegression(max_iter=1000).fit(X_std, y)
    return pd.Series(model.coef_[0], index=[features[c] for c in X.columns])




