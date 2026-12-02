from IPython.display import display
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import joblib

from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    log_loss
)

PROJECT_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
OUTPUT_DIR = PROJECT_DIR / "outputs"
MODEL_DIR = PROJECT_DIR / "models"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

FEATURES = [f"f{i}" for i in range(12)]
SEED = 20261201

read_columns = [
    "sample_row_id", "feature_group",
    *FEATURES, "treatment", "conversion"
]

train = pd.read_csv(
    PROCESSED_DIR / "train.csv.gz",
    usecols=read_columns,
    dtype={"feature_group": "string"}
)

valid = pd.read_csv(
    PROCESSED_DIR / "validation.csv.gz",
    usecols=read_columns,
    dtype={"feature_group": "string"}
)

print("训练集：", train.shape)
print("验证集：", valid.shape)

def make_model():
    return Pipeline([
        ("scaler", StandardScaler()),
        ("logistic", LogisticRegression(
            C=1.0,
            solver="lbfgs",
            max_iter=1000,
            class_weight=None,
            random_state=SEED
        ))
    ])

model_treated = make_model()
model_control = make_model()

treated_mask = train["treatment"].eq(1)
control_mask = train["treatment"].eq(0)

print(
    "处理组训练记录与转化数：",
    int(treated_mask.sum()),
    int(train.loc[treated_mask, "conversion"].sum())
)

print(
    "对照组训练记录与转化数：",
    int(control_mask.sum()),
    int(train.loc[control_mask, "conversion"].sum())
)

# 将不收敛警告转成错误，避免忽略训练问题
with warnings.catch_warnings():
    warnings.simplefilter("error", ConvergenceWarning)

    model_treated.fit(
        train.loc[treated_mask, FEATURES],
        train.loc[treated_mask, "conversion"]
    )
    print("处理组模型训练完成")

    model_control.fit(
        train.loc[control_mask, FEATURES],
        train.loc[control_mask, "conversion"]
    )
    print("对照组模型训练完成")

valid_scores = valid[
    ["sample_row_id", "feature_group", "treatment", "conversion"]
].copy()

valid_scores["p1"] = model_treated.predict_proba(
    valid[FEATURES]
)[:, 1]

valid_scores["p0"] = model_control.predict_proba(
    valid[FEATURES]
)[:, 1]

valid_scores["uplift_score"] = (
    valid_scores["p1"] - valid_scores["p0"]
)

assert valid_scores["sample_row_id"].is_unique

assert np.isfinite(
    valid_scores[["p1", "p0", "uplift_score"]].to_numpy()
).all()

assert valid_scores["p1"].between(0, 1).all()
assert valid_scores["p0"].between(0, 1).all()

display(
    valid_scores[["p1", "p0", "uplift_score"]].describe(
        percentiles=[0.01, 0.1, 0.5, 0.9, 0.99]
    )
)

prediction_checks = []

for treatment, score_column in [(1, "p1"), (0, "p0")]:
    mask = valid_scores["treatment"].eq(treatment)

    y = valid_scores.loc[mask, "conversion"]
    prediction = valid_scores.loc[mask, score_column]

    # 基线：始终预测对应训练组的平均转化率
    train_rate = train.loc[
        train["treatment"].eq(treatment), "conversion"
    ].mean()

    constant_prediction = np.full(len(y), train_rate)

    prediction_checks.append({
        "treatment": treatment,
        "records": len(y),
        "events": int(y.sum()),
        "actual_rate": y.mean(),
        "mean_prediction": prediction.mean(),
        "roc_auc": roc_auc_score(y, prediction),
        "average_precision": average_precision_score(y, prediction),
        "log_loss": log_loss(y, prediction, labels=[0, 1]),
        "constant_log_loss": log_loss(
            y, constant_prediction, labels=[0, 1]
        )
    })

prediction_checks = pd.DataFrame(prediction_checks)
display(prediction_checks)

joblib.dump(
    model_treated,
    MODEL_DIR / "logistic_treated.joblib"
)

joblib.dump(
    model_control,
    MODEL_DIR / "logistic_control.joblib"
)

valid_scores.to_csv(
    PROCESSED_DIR / "validation_scores.csv.gz",
    index=False,
    compression="gzip"
)

prediction_checks.to_csv(
    OUTPUT_DIR / "baseline_prediction_checks.csv",
    index=False,
    encoding="utf-8-sig"
)

print("模型与验证集评分已保存")