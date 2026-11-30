"""ML Readiness Lab: Automated training, evaluation, and downstream utility scoring."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, mean_squared_error, precision_score, r2_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder


class MLReadinessLab:
    """Trains real machine learning models on synthetic datasets to evaluate ML utility and readiness."""

    def train_and_evaluate(
        self,
        records: List[Dict[str, Any]],
        target_column: str,
        model_name: str = "random_forest",
        task_type: str = "auto",
        test_size: float = 0.2,
        seed: int = 42,
    ) -> Dict[str, Any]:
        """Train scikit-learn model and calculate evaluation metrics, confusion matrix, and feature importances."""
        if not records:
            raise ValueError("Dataset records cannot be empty.")

        df = pd.DataFrame(records)
        if target_column not in df.columns:
            raise ValueError(f"Target column '{target_column}' not found in dataset columns: {list(df.columns)}")

        # Drop columns that are pure IDs or unique timestamps
        cols_to_drop = [target_column]
        for col in df.columns:
            if col == target_column:
                continue
            col_lower = col.lower()
            if "id" in col_lower or "timestamp" in col_lower or "date" in col_lower or "uuid" in col_lower:
                cols_to_drop.append(col)

        feature_cols = [c for c in df.columns if c not in cols_to_drop]
        if not feature_cols:
            # Fallback if all got dropped
            feature_cols = [c for c in df.columns if c != target_column][:5]

        X_raw = df[feature_cols].copy()
        y_raw = df[target_column].copy()

        # Handle nulls & feature encoding
        for c in X_raw.columns:
            if not pd.api.types.is_numeric_dtype(X_raw[c]):
                X_raw[c] = X_raw[c].fillna("UNKNOWN")
                le = LabelEncoder()
                X_raw[c] = le.fit_transform(X_raw[c].astype(str))
            else:
                med = float(X_raw[c].median()) if not pd.isna(X_raw[c].median()) else 0.0
                X_raw[c] = X_raw[c].fillna(med)

        # Determine task type
        is_classification = False
        if task_type == "classification":
            is_classification = True
        elif task_type == "regression":
            is_classification = False
        else:
            # Auto detect
            unique_targets = y_raw.nunique()
            if not pd.api.types.is_numeric_dtype(y_raw) or unique_targets <= 10 or str(y_raw.dtype) == "bool":
                is_classification = True
            else:
                is_classification = False

        if is_classification:
            target_encoder = LabelEncoder()
            y = target_encoder.fit_transform(y_raw.astype(str))
            classes = [str(c) for c in target_encoder.classes_]
            if len(classes) < 2:
                # If only 1 class, fallback to regression
                is_classification = False
                y = pd.to_numeric(y_raw, errors="coerce").fillna(0).values
                classes = []
        else:
            y = pd.to_numeric(y_raw, errors="coerce").fillna(0).values
            classes = []

        X = X_raw.values

        # Train/Test split
        if len(df) < 5:
            X_train, X_test, y_train, y_test = X, X, y, y
        else:
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=test_size, random_state=seed
            )

        # Select & fit model
        model_name_clean = model_name.lower()
        if is_classification:
            if "gradient" in model_name_clean:
                model = GradientBoostingClassifier(n_estimators=40, random_state=seed)
                algorithm_label = "Gradient Boosting Classifier"
            elif "logistic" in model_name_clean:
                model = LogisticRegression(max_iter=300, random_state=seed)
                algorithm_label = "Logistic Regression"
            else:
                model = RandomForestClassifier(n_estimators=50, max_depth=8, random_state=seed)
                algorithm_label = "Random Forest Classifier"

            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)

            acc = float(accuracy_score(y_test, y_pred))
            prec = float(precision_score(y_test, y_pred, average="weighted", zero_division=0))
            rec = float(recall_score(y_test, y_pred, average="weighted", zero_division=0))
            f1 = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))

            # Confusion Matrix
            from sklearn.metrics import confusion_matrix
            cm = confusion_matrix(y_test, y_pred).tolist()

            metrics = {
                "accuracy": round(acc, 4),
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1_score": round(f1, 4),
                "classes": classes,
                "confusion_matrix": cm,
            }
        else:
            if "gradient" in model_name_clean:
                model = GradientBoostingRegressor(n_estimators=40, random_state=seed)
                algorithm_label = "Gradient Boosting Regressor"
            elif "ridge" in model_name_clean:
                model = Ridge(random_state=seed)
                algorithm_label = "Ridge Regression"
            else:
                model = RandomForestRegressor(n_estimators=50, max_depth=8, random_state=seed)
                algorithm_label = "Random Forest Regressor"

            model.fit(X_train, y_train)
            y_pred = model.predict(X_test)

            r2 = float(r2_score(y_test, y_pred))
            mse = float(mean_squared_error(y_test, y_pred))
            rmse = float(math.sqrt(mse))
            mae = float(mean_absolute_error(y_test, y_pred))

            metrics = {
                "r2_score": round(r2, 4),
                "rmse": round(rmse, 4),
                "mae": round(mae, 4),
                "classes": [],
            }

        # Feature importances
        feature_importances = []
        if hasattr(model, "feature_importances_"):
            importances = model.feature_importances_
            for feat, imp in zip(feature_cols, importances):
                feature_importances.append({"feature": feat, "importance": round(float(imp), 4)})
            feature_importances.sort(key=lambda x: x["importance"], reverse=True)
        elif hasattr(model, "coef_"):
            coefs = np.abs(model.coef_)
            if coefs.ndim > 1:
                coefs = np.mean(coefs, axis=0)
            for feat, imp in zip(feature_cols, coefs):
                feature_importances.append({"feature": feat, "importance": round(float(imp), 4)})
            feature_importances.sort(key=lambda x: x["importance"], reverse=True)

        return {
            "task_type": "classification" if is_classification else "regression",
            "algorithm": algorithm_label,
            "target_column": target_column,
            "train_samples_count": len(X_train),
            "test_samples_count": len(X_test),
            "metrics": metrics,
            "feature_importances": feature_importances,
            "overall_ml_utility_score": round((metrics.get("f1_score", metrics.get("r2_score", 0.8)) or 0.8) * 100, 1),
        }
