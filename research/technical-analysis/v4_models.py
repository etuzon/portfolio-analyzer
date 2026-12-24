"""Offline, bounded learners. Persist numeric split trees, never Python pickles."""

import json
import tempfile
from pathlib import Path

import numpy as np
from scipy.special import logit
from sklearn.ensemble import GradientBoostingClassifier

import engine
from v3_ml import preprocess, transform, tree_state

BOOSTERS = ("lightgbm", "xgboost", "catboost")
MEMBERS = ("combined", *BOOSTERS)
DEPTHS = (1, 2)
SEED = engine.SEED
COUNT = 40
RATE = 0.04
PRIOR = 200
EDGES = (0.45, 0.50, 0.55)
TEMPERATURE = 100


def regime_id(matrix):
    # Missing context always uses the pooled model.
    ret, vol = matrix[:, 4], matrix[:, 5]
    return np.select(
        [~np.isfinite(ret + vol), vol >= 0.015, ret > 0.02, ret < -0.02], [-1, 3, 2, 0], default=1
    )


def fit(name, columns, x, y, evaluate, depth=2, save=True):
    """Fit on x,y alone. Return native-library forecasts plus portable parameters."""
    raw = x[:, columns]
    med, scale = preprocess(raw)
    train = scale.transform(transform(raw, med))
    future = scale.transform(transform(evaluate[:, columns], med))
    state = {
        "columns": columns,
        "depth": depth,
        "medians": med.tolist(),
        "means": scale.mean_.tolist(),
        "scales": scale.scale_.tolist(),
        "kind": name,
    }
    if name == "lightgbm":
        import lightgbm as lgb

        model = lgb.train(
            {
                "objective": "binary",
                "max_depth": depth,
                "num_leaves": 2**depth,
                "learning_rate": RATE,
                "min_data_in_leaf": 30,
                "deterministic": True,
                "force_col_wise": True,
                "verbosity": -1,
                "num_threads": 1,
                "seed": SEED,
            },
            lgb.Dataset(train, label=y),
            num_boost_round=COUNT,
        )
        output = model.predict(future, num_threads=1)
        if save:
            state["trees"] = [t["tree_structure"] for t in model.dump_model()["tree_info"]]
    elif name == "xgboost":
        import xgboost as xgb

        model = xgb.XGBClassifier(
            n_estimators=COUNT,
            learning_rate=RATE,
            max_depth=depth,
            min_child_weight=7.5,
            random_state=SEED,
            base_score=0.5,
            n_jobs=1,
            tree_method="hist",
        ).fit(train, y)
        output = model.predict_proba(future)[:, 1]
        if save:
            state["trees"] = [json.loads(t) for t in model.get_booster().get_dump(dump_format="json")]
    elif name == "catboost":
        from catboost import CatBoostClassifier

        model = CatBoostClassifier(
            iterations=COUNT,
            learning_rate=RATE,
            depth=depth,
            random_seed=SEED,
            verbose=False,
            thread_count=1,
            allow_writing_files=False,
            bootstrap_type="No",
            random_strength=0,
        ).fit(train, y)
        output = model.predict_proba(future, thread_count=1)[:, 1]
        if save:
            with tempfile.TemporaryDirectory() as tmp:
                file = Path(tmp) / "model.json"
                model.save_model(str(file), format="json")
                raw_state = json.loads(file.read_bytes())
            state["trees"] = raw_state["oblivious_trees"]
            state["scale_and_bias"] = raw_state["scale_and_bias"]
    else:
        model = GradientBoostingClassifier(**engine.PLANS[2][2]).fit(train, y)
        output = model.predict_proba(future)[:, 1]
        if save:
            state.update(
                intercept=float(logit(y.mean())),
                rate=model.learning_rate,
                trees=[tree_state(t, False) for t in model.estimators_[:, 0]],
            )
    return state, output.astype(float)
