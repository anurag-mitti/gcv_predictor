"""
Phase 4 & 5 Complete CUDA Training, Domain Adaptation, Ablation, and Split-Conformal Uncertainty Pipeline.

Runs ONLY when invoked explicitly (uses GPU CUDA for XGBoost `hist`, CatBoost `GPU`, and PyTorch GFEN).
"""

import json
import sys
import time
from pathlib import Path
import joblib
import numpy as np
import optuna
import pandas as pd
import xgboost as xgb
import lightgbm as lgb
from catboost import CatBoostRegressor
from sklearn.linear_model import HuberRegressor, RidgeCV
from sklearn.metrics import (
    accuracy_score,
    mean_absolute_error,
    mean_absolute_percentage_error,
    r2_score,
    root_mean_squared_error,
)
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import RobustScaler
from sklearn.svm import SVR

optuna.logging.set_verbosity(optuna.logging.WARNING)

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.data_harvest.basis_converter import KCAL_PER_MJ
from src.features.proximate_features import build_proximate_features, compute_cil_grade, get_monotonic_constraints
from src.models.gfen_net import train_and_extract_gfen_embeddings

DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def eval_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    rmse = float(root_mean_squared_error(y_true, y_pred))
    mae = float(mean_absolute_error(y_true, y_pred))
    mape = float(mean_absolute_percentage_error(y_true, y_pred) * 100.0)
    r2 = float(r2_score(y_true, y_pred))
    g_true = [compute_cil_grade(v)[0] for v in y_true]
    g_pred = [compute_cil_grade(v)[0] for v in y_pred]
    cil_acc = float(accuracy_score(g_true, g_pred) * 100.0)
    return {
        "n": int(len(y_true)),
        "rmse_kcal": round(rmse, 2),
        "rmse_mj": round(rmse / KCAL_PER_MJ, 3),
        "mae_kcal": round(mae, 2),
        "mae_mj": round(mae / KCAL_PER_MJ, 3),
        "mape_pct": round(mape, 2),
        "r2": round(r2, 4),
        "cil_grade_acc_pct": round(cil_acc, 2),
    }


def make_domain_weights(df_sub: pd.DataFrame, w_ind: float, w_dhanbad: float, w_hi_ash: float) -> np.ndarray:
    w = np.ones(len(df_sub), dtype=np.float64)
    is_ind = df_sub["is_indian"].values == 1
    is_jh = df_sub["is_dhanbad_jharia"].values == 1
    is_hi = (df_sub["Standard Ash"].values > 35.0) & is_ind
    w[is_ind] = w_ind
    w[is_hi] *= w_hi_ash
    w[is_jh] = w_dhanbad
    return w


def main():
    t_start = time.time()
    print("=" * 80)
    print(" PHASE 4: CUDA-ACCELERATED INDIAN & DHANBAD/JHARIA GCV BENCHMARK SUITE")
    print("=" * 80)

    df = pd.read_csv(DATA_DIR / "v2_master_coal_corpus_split.csv")
    X_all = build_proximate_features(df, include_region_basis=True)
    feat_names = X_all.columns.tolist()
    mono_tuple = get_monotonic_constraints(feat_names)

    # Split masks
    m_tr = df["split"].isin(["global_train", "indian_train"]).values
    m_ind_tr = (df["split"] == "indian_train").values
    m_cal = (df["split"] == "indian_cal").values
    m_test = (df["split"] == "indian_test").values

    df_tr = df[m_tr].reset_index(drop=True)
    X_tr = X_all.loc[m_tr].reset_index(drop=True)
    y_tr = df_tr["GCV"].values
    anc_tr = X_tr["Prior_Physics_Anchor"].values

    df_ind_tr = df[m_ind_tr].reset_index(drop=True)
    X_ind_tr = X_all.loc[m_ind_tr].reset_index(drop=True)
    y_ind_tr = df_ind_tr["GCV"].values
    groups_ind_tr = df_ind_tr["pair_group_id"].values

    df_cal = df[m_cal].reset_index(drop=True)
    X_cal = X_all.loc[m_cal].reset_index(drop=True)
    y_cal = df_cal["GCV"].values
    anc_cal = X_cal["Prior_Physics_Anchor"].values

    df_test = df[m_test].reset_index(drop=True)
    X_test = X_all.loc[m_test].reset_index(drop=True)
    y_test = df_test["GCV"].values
    anc_test = X_test["Prior_Physics_Anchor"].values

    sub_jh = (df_test["region"] == "Jharia/Dhanbad").values
    sub_ha = (df_test["Standard Ash"] > 35.0).values

    results_table = []

    def log_res(model_name: str, preds_test: np.ndarray):
        all_ind = eval_metrics(y_test, preds_test)
        jh_res = eval_metrics(y_test[sub_jh], preds_test[sub_jh])
        ha_res = eval_metrics(y_test[sub_ha], preds_test[sub_ha])
        print(
            f"[{model_name:36s}] All_Ind RMSE={all_ind['rmse_kcal']:6.2f} (R2={all_ind['r2']:.4f}, CIL={all_ind['cil_grade_acc_pct']:5.1f}%) | "
            f"Jharia RMSE={jh_res['rmse_kcal']:6.2f} | Ash>35% RMSE={ha_res['rmse_kcal']:6.2f}"
        )
        results_table.append({
            "model": model_name,
            "all_india_test": all_ind,
            "jharia_dhanbad_test": jh_res,
            "high_ash_gt35_test": ha_res,
        })

    # 1. Empirical & Calibrated Linear Physics Baselines
    print("\n--- 1. Physics Baselines ---")
    log_res("1a. Majumder (2008) Formula", X_test["Prior_Majumder_kcal"].values)
    log_res("1b. CFRI Dhanbad Statutory", X_test["Prior_CFRI_Regime"].values)
    log_res("1c. Physics Anchor (Blend)", anc_test)

    scaler_lin = RobustScaler().fit(X_ind_tr)
    huber_ind = HuberRegressor(max_iter=1000, alpha=1.0).fit(scaler_lin.transform(X_ind_tr), y_ind_tr)
    log_res("1d. Robust Huber (Indian Only)", huber_ind.predict(scaler_lin.transform(X_test)))

    # 2. Optuna Domain-Weighting + Monotonic GPU XGBoost Tuning (on Indian GroupKFold)
    print("\n--- 2. Optuna Tuning Transfer Weights & GPU Monotonic XGBoost ---")
    gkf = GroupKFold(n_splits=5)

    def xgb_objective(trial):
        w_ind = trial.suggest_float("w_ind", 4.0, 20.0)
        w_dh = trial.suggest_float("w_dhanbad", 10.0, 40.0)
        w_ha = trial.suggest_float("w_hi_ash", 1.0, 3.5)
        params = {
            "n_estimators": trial.suggest_int("n_estimators", 500, 1400, step=150),
            "learning_rate": trial.suggest_float("learning_rate", 0.015, 0.06, log=True),
            "max_depth": trial.suggest_int("max_depth", 4, 8),
            "subsample": trial.suggest_float("subsample", 0.72, 0.95),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.65, 0.95),
            "reg_alpha": trial.suggest_float("reg_alpha", 0.01, 10.0, log=True),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.1, 15.0, log=True),
            "monotone_constraints": mono_tuple,
            "tree_method": "hist",
            "device": "cuda",
            "random_state": 42,
        }
        # Validate strictly on Indian CV folds using Global_train + out-of-fold Indian_train
        X_glob = X_all[df["split"] == "global_train"]
        df_glob = df[df["split"] == "global_train"]
        y_glob_res = df_glob["GCV"].values - X_glob["Prior_Physics_Anchor"].values
        w_glob = np.ones(len(df_glob))

        oof_preds = np.zeros(len(df_ind_tr))
        y_ind_res = y_ind_tr - X_ind_tr["Prior_Physics_Anchor"].values
        w_ind_full = make_domain_weights(df_ind_tr, w_ind, w_dh, w_ha)

        for tr_idx, va_idx in gkf.split(X_ind_tr, y_ind_tr, groups_ind_tr):
            X_fit = pd.concat([X_glob, X_ind_tr.iloc[tr_idx]], axis=0)
            y_fit = np.concatenate([y_glob_res, y_ind_res[tr_idx]])
            w_fit = np.concatenate([w_glob, w_ind_full[tr_idx]])
            m = xgb.XGBRegressor(**params)
            m.fit(X_fit, y_fit, sample_weight=w_fit)
            oof_preds[va_idx] = X_ind_tr.iloc[va_idx]["Prior_Physics_Anchor"].values + m.predict(X_ind_tr.iloc[va_idx])

        return root_mean_squared_error(y_ind_tr, oof_preds)

    study_xgb = optuna.create_study(direction="minimize")
    study_xgb.optimize(xgb_objective, n_trials=24, timeout=240)
    bp = study_xgb.best_params
    print(f"Best Indian CV RMSE={study_xgb.best_value:.2f} | Best domain weights & XGB params: {bp}")

    w_tr_opt = make_domain_weights(df_tr, bp["w_ind"], bp["w_dhanbad"], bp["w_hi_ash"])
    xgb_mono_params = {
        "n_estimators": bp["n_estimators"],
        "learning_rate": bp["learning_rate"],
        "max_depth": bp["max_depth"],
        "subsample": bp["subsample"],
        "colsample_bytree": bp["colsample_bytree"],
        "reg_alpha": bp["reg_alpha"],
        "reg_lambda": bp["reg_lambda"],
        "monotone_constraints": mono_tuple,
        "tree_method": "hist",
        "device": "cuda",
        "random_state": 42,
    }

    # Ablation A/B: Impact of 44 Physics Features & Indian Domain Weighting (using tuned XGB hyperparameters)
    print("\n--- Ablations: Feature Set & Domain Weighting ---")
    base_4_cols = ["Moisture", "Standard Ash", "Volatile Matter", "Fixed Carbon"]
    xgb_unweighted_params = {k: v for k, v in xgb_mono_params.items() if k != "monotone_constraints"}
    m_abl_4p_unw = xgb.XGBRegressor(**xgb_unweighted_params).fit(X_tr[base_4_cols], y_tr)
    log_res("Abl-A. 4-Prox XGB (Unweighted)", m_abl_4p_unw.predict(X_test[base_4_cols]))

    m_abl_44_unw = xgb.XGBRegressor(**xgb_mono_params).fit(X_tr, y_tr)
    log_res("Abl-B. 44-Feat MonoXGB (Unweighted)", m_abl_44_unw.predict(X_test))

    # Paradigm 2: Monotonicity-Constrained Direct GCV (CUDA)
    m_xgb_mono_direct = xgb.XGBRegressor(**xgb_mono_params).fit(X_tr, y_tr, sample_weight=w_tr_opt)
    p_xgb_mono_direct_cal = m_xgb_mono_direct.predict(X_cal)
    p_xgb_mono_direct_test = m_xgb_mono_direct.predict(X_test)
    log_res("2a. Monotonic XGBoost (GPU Direct)", p_xgb_mono_direct_test)

    # Monotonic GPU CatBoost (Direct)
    cb_mono_constraints = [c for c in mono_tuple]
    m_cb_mono = CatBoostRegressor(
        iterations=1200, learning_rate=0.03, depth=6, l2_leaf_reg=4.0,
        monotone_constraints=cb_mono_constraints, task_type="CPU", random_seed=42, verbose=0
    ).fit(X_tr, y_tr, sample_weight=w_tr_opt)
    p_cb_mono_cal = m_cb_mono.predict(X_cal)
    p_cb_mono_test = m_cb_mono.predict(X_test)
    log_res("2b. Monotonic CatBoost (Weighted)", p_cb_mono_test)

    # Paradigm 3: Physics-Residual Learning (XGBoost & LightGBM on delta over Prior_Physics_Anchor)
    y_tr_res = y_tr - anc_tr
    m_xgb_res = xgb.XGBRegressor(**xgb_mono_params).fit(X_tr, y_tr_res, sample_weight=w_tr_opt)
    p_xgb_res_cal = anc_cal + m_xgb_res.predict(X_cal)
    p_xgb_res_test = anc_test + m_xgb_res.predict(X_test)
    log_res("3a. Physics-Residual XGBoost (GPU)", p_xgb_res_test)

    m_lgb_res = lgb.LGBMRegressor(
        n_estimators=900, learning_rate=0.025, num_leaves=36,
        subsample=0.82, colsample_bytree=0.80, reg_alpha=0.5, reg_lambda=2.0,
        monotone_constraints=list(mono_tuple), random_state=42, verbose=-1
    ).fit(X_tr, y_tr_res, sample_weight=w_tr_opt)
    p_lgb_res_cal = anc_cal + m_lgb_res.predict(X_cal)
    p_lgb_res_test = anc_test + m_lgb_res.predict(X_test)
    log_res("3b. Physics-Residual LightGBM", p_lgb_res_test)

    # Paradigm 4 & 5: CUDA PyTorch GFEN + Multi-Task Auxiliary C/H/O Distillation -> GFEN-XGBoost Hybrid
    print("\n--- 4/5. CUDA GFEN Multi-Task Auxiliary Distillation + GFEN-XGBoost Hybrid ---")
    scaler_nn = RobustScaler().fit(X_tr)
    X_tr_sc = scaler_nn.transform(X_tr)
    X_cal_sc = scaler_nn.transform(X_cal)
    X_test_sc = scaler_nn.transform(X_test)
    aux_cho_tr = df_tr[["ult_C", "ult_H", "ult_O"]].to_numpy(dtype=np.float64)

    gfen_net, gfen_preds, gfen_embs = train_and_extract_gfen_embeddings(
        X_train_scaled=X_tr_sc,
        anchor_train=anc_tr,
        y_train=y_tr,
        sample_weights=w_tr_opt,
        X_eval_sets={"tr": X_tr_sc, "cal": X_cal_sc, "test": X_test_sc},
        anchor_eval_sets={"tr": anc_tr, "cal": anc_cal, "test": anc_test},
        aux_cho_train=aux_cho_tr,
        ash_idx=feat_names.index("Standard Ash"),
        moist_idx=feat_names.index("Moisture"),
        epochs=110,
        device_str="cuda",
    )
    log_res("4a. GFEN MultiTask Neural (CUDA)", gfen_preds["test"])

    # Concatenate GFEN 16-D embeddings with engineered proximate features -> XGBoost Residual
    emb_cols = [f"GFEN_E{i}" for i in range(gfen_embs["tr"].shape[1])]
    mono_hybrid = mono_tuple + tuple([0] * len(emb_cols))
    X_tr_hyb = pd.concat([X_tr, pd.DataFrame(gfen_embs["tr"], columns=emb_cols)], axis=1)
    X_cal_hyb = pd.concat([X_cal, pd.DataFrame(gfen_embs["cal"], columns=emb_cols)], axis=1)
    X_test_hyb = pd.concat([X_test, pd.DataFrame(gfen_embs["test"], columns=emb_cols)], axis=1)

    hyb_params = dict(xgb_mono_params)
    hyb_params["monotone_constraints"] = mono_hybrid
    m_gfen_xgb = xgb.XGBRegressor(**hyb_params).fit(X_tr_hyb, y_tr_res, sample_weight=w_tr_opt)
    p_hyb_cal = anc_cal + m_gfen_xgb.predict(X_cal_hyb)
    p_hyb_test = anc_test + m_gfen_xgb.predict(X_test_hyb)
    log_res("4b. GFEN-XGBoost Residual Hybrid", p_hyb_test)

    # Ablation C: GFEN without Multi-Task Auxiliary C/H/O Distillation
    _, gfen_noaux_preds, _ = train_and_extract_gfen_embeddings(
        X_train_scaled=X_tr_sc,
        anchor_train=anc_tr,
        y_train=y_tr,
        sample_weights=w_tr_opt,
        X_eval_sets={"test": X_test_sc},
        anchor_eval_sets={"test": anc_test},
        aux_cho_train=None,
        ash_idx=feat_names.index("Standard Ash"),
        moist_idx=feat_names.index("Moisture"),
        epochs=110,
        device_str="cuda",
    )
    log_res("Abl-C. GFEN Neural (No Aux C/H/O)", gfen_noaux_preds["test"])

    # Paradigm 5b: Physics-Residual SVR-RBF (calibrated on Indian + weighted high-ash)
    svr_scaler = RobustScaler().fit(X_ind_tr)
    m_svr_res = SVR(C=150.0, epsilon=15.0, kernel="rbf").fit(
        svr_scaler.transform(X_ind_tr), y_ind_tr - X_ind_tr["Prior_Physics_Anchor"].values
    )
    p_svr_cal = anc_cal + m_svr_res.predict(svr_scaler.transform(X_cal))
    p_svr_test = anc_test + m_svr_res.predict(svr_scaler.transform(X_test))
    log_res("5. Physics-Residual SVR-RBF (India)", p_svr_test)

    # Paradigm 6: Non-Negative Ridge Meta-Ensemble + Split Conformal Prediction (calibrated strictly on indian_cal)
    print("\n--- 6. Super-Ensemble Stacking & Split Conformal Prediction ---")
    stack_cal = np.column_stack([p_xgb_res_cal, p_lgb_res_cal, p_cb_mono_cal, p_hyb_cal, gfen_preds["cal"], p_svr_cal])
    stack_test = np.column_stack([p_xgb_res_test, p_lgb_res_test, p_cb_mono_test, p_hyb_test, gfen_preds["test"], p_svr_test])

    # Non-negative ridge meta-learner fit strictly on indian_cal out-of-sample predictions
    from sklearn.linear_model import Ridge
    best_alpha, best_r, best_meta = 10.0, 1e9, None
    for a in np.logspace(-1, 4, 30):
        # Leave-one-out / 5-fold on indian_cal
        gkf_cal = GroupKFold(n_splits=5)
        oof_c = np.zeros(len(y_cal))
        for tc, vc in gkf_cal.split(stack_cal, y_cal, df_cal["pair_group_id"].values):
            rm = Ridge(alpha=float(a), positive=True).fit(stack_cal[tc], y_cal[tc])
            oof_c[vc] = rm.predict(stack_cal[vc])
        rmse_c = root_mean_squared_error(y_cal, oof_c)
        if rmse_c < best_r:
            best_r = rmse_c
            best_alpha = float(a)

    meta_ridge = Ridge(alpha=best_alpha, positive=True).fit(stack_cal, y_cal)
    # Also derive Split-Conformal quantiles from 5-fold OOF residuals on indian_cal
    oof_cal_stack = np.zeros(len(y_cal))
    gkf_cal = GroupKFold(n_splits=5)
    for tc, vc in gkf_cal.split(stack_cal, y_cal, df_cal["pair_group_id"].values):
        rm = Ridge(alpha=best_alpha, positive=True).fit(stack_cal[tc], y_cal[tc])
        oof_cal_stack[vc] = rm.predict(stack_cal[vc])

    abs_res_cal = np.abs(y_cal - oof_cal_stack)
    n_c = len(abs_res_cal)
    q90 = float(np.quantile(abs_res_cal, min(1.0, np.ceil((n_c + 1) * 0.90) / n_c)))
    q95 = float(np.quantile(abs_res_cal, min(1.0, np.ceil((n_c + 1) * 0.95) / n_c)))

    p_ens_test = meta_ridge.predict(stack_test)
    log_res("6. Super-Ensemble Stack (v1)", p_ens_test)

    cov90 = float(np.mean(np.abs(y_test - p_ens_test) <= q90) * 100.0)
    cov95 = float(np.mean(np.abs(y_test - p_ens_test) <= q95) * 100.0)
    print(f"Split Conformal Coverage on Held-Out Indian Test: 90% CI (+-{q90:.1f} kcal)={cov90:.1f}%, 95% CI (+-{q95:.1f} kcal)={cov95:.1f}%")
    print(f"Meta-Learner Weights: {np.round(meta_ridge.coef_, 4)} (alpha={best_alpha:.2f})")

    # Save diagnostic test predictions & artifacts for Phase 5 error analysis
    out_diag = df_test.copy()
    out_diag["pred_v1"] = p_ens_test
    out_diag["err_v1"] = out_diag["pred_v1"] - out_diag["GCV"]
    out_diag["abs_err_v1"] = np.abs(out_diag["err_v1"])
    out_diag.to_csv(DATA_DIR / "v2_indian_test_predictions_v1.csv", index=False)

    bundle = {
        "xgb_res": m_xgb_res,
        "lgb_res": m_lgb_res,
        "cb_mono": m_cb_mono,
        "gfen_xgb": m_gfen_xgb,
        "gfen_scaler": scaler_nn,
        "gfen_state": gfen_net.state_dict(),
        "gfen_config": {"in_dim": X_tr_sc.shape[1], "hidden_dim": 128, "embed_dim": 16, "n_blocks": 3, "use_aux_head": True},
        "svr_res": m_svr_res,
        "svr_scaler": svr_scaler,
        "meta_ridge": meta_ridge,
        "q90_kcal": q90,
        "q95_kcal": q95,
        "feature_names": feat_names,
        "best_domain_params": bp,
    }
    joblib.dump(bundle, MODELS_DIR / "v1_indian_suite.joblib", compress=3)

    summary = {
        "runtime_sec": round(time.time() - t_start, 2),
        "best_domain_params": bp,
        "meta_weights": [round(float(x), 4) for x in meta_ridge.coef_],
        "conformal": {"q90_kcal": round(q90, 2), "q95_kcal": round(q95, 2), "emp_cov90": round(cov90, 2), "emp_cov95": round(cov95, 2)},
        "results": results_table,
    }
    with open(MODELS_DIR / "v1_benchmark_results.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nSaved Phase 4 results in {time.time() - t_start:.1f}s.")


if __name__ == "__main__":
    main()
