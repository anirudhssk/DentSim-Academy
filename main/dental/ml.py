"""Random Forest performance model and the dental signal definitions.

The target is the student's overall *performance* (0-100).  We treat the
problem as classification: the model predicts which 5-point performance band
an attempt belongs to, and the band probabilities are combined into a
continuous expected score.  An isotonic calibrator (fitted on a held-out
split) turns that expectation into the final performance value used by the
results page and by the root-canal unlock gate.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
REFERENCE_CSV = DATA_DIR / "dentistry_training_data.csv"
TRAINING_CSV = DATA_DIR / "simulation_training_data.csv"

# Order matters: this is the vector order used by the model.
FEATURES = [
    "instrument_selection_accuracy_pct",
    "depth_deviation_mm_simulated",
    "overdrill_events_simulated",
    "pressure_violation_events_simulated",
    "missed_anaesthesia_check_simulated",
    "bleeding_control_delay_sec_simulated",
    "hesitation_count",
    "tool_changes",
    "warning_ack_rate_pct",
    "procedure_time_sec",
    "high_risk_attempt",
]

FEATURE_INFO: dict[str, dict[str, Any]] = {
    "instrument_selection_accuracy_pct": {
        "label": "Instrument selection accuracy",
        "short": "Instrument choice",
        "unit": "%",
        "target": 92.0,
        "higher_better": True,
        "tip": "Pick the exact instrument named in the current step, first time.",
    },
    "depth_deviation_mm_simulated": {
        "label": "Depth deviation",
        "short": "Depth control",
        "unit": " mm",
        "target": 0.35,
        "higher_better": False,
        "tip": "Keep the tip on the green target and approach along the guide axis.",
    },
    "overdrill_events_simulated": {
        "label": "Over-drill events",
        "short": "Over-drill",
        "unit": "",
        "target": 0.0,
        "higher_better": False,
        "tip": "Release as soon as the depth gauge reaches the target.",
    },
    "pressure_violation_events_simulated": {
        "label": "Pressure violations",
        "short": "Pressure control",
        "unit": "",
        "target": 0.0,
        "higher_better": False,
        "tip": "Move the pointer slowly while holding; jerks count as excess force.",
    },
    "missed_anaesthesia_check_simulated": {
        "label": "Missed anaesthesia checks",
        "short": "Safety checks",
        "unit": "",
        "target": 0.0,
        "higher_better": False,
        "tip": "Complete the allergy, history and aspiration checks before injecting.",
    },
    "bleeding_control_delay_sec_simulated": {
        "label": "Bleeding-control delay",
        "short": "Bleeding control",
        "unit": " s",
        "target": 3.0,
        "higher_better": False,
        "tip": "Apply gauze pressure immediately after the tooth is delivered.",
    },
    "hesitation_count": {
        "label": "Hesitations",
        "short": "Composure",
        "unit": "",
        "target": 1.0,
        "higher_better": False,
        "tip": "Keep a steady rhythm; long pauses are recorded as hesitation.",
    },
    "tool_changes": {
        "label": "Tool changes",
        "short": "Efficiency",
        "unit": "",
        "target": 6.0,
        "higher_better": False,
        "tip": "Return each tool to the carrier and choose the next one deliberately.",
    },
    "warning_ack_rate_pct": {
        "label": "Warning acknowledgement",
        "short": "Awareness",
        "unit": "%",
        "target": 95.0,
        "higher_better": True,
        "tip": "Read and acknowledge every safety warning prompt.",
    },
    "procedure_time_sec": {
        "label": "Procedure time",
        "short": "Pace",
        "unit": " s",
        "target": 150.0,
        "higher_better": False,
        "tip": "Work steadily. Unnecessary delays lower efficiency without improving safety.",
    },
    "high_risk_attempt": {
        "label": "High-risk attempts",
        "short": "Risk discipline",
        "unit": "",
        "target": 0.0,
        "higher_better": False,
        "tip": "Never work on the wrong site or force an instrument against resistance.",
    },
}

# Five clinically meaningful performance classes.  The classifier predicts the
# class; its probabilities are combined with the training-set mean score of
# each class to produce the continuous performance value.
CLASS_EDGES = [60.0, 70.0, 80.0, 90.0]
CLASS_LABELS = ["Unsafe", "Needs remediation", "Developing", "Proficient", "Excellent"]
RANDOM_STATE = 42


def class_for_score(score: float) -> int:
    return int(np.digitize([float(score)], CLASS_EDGES)[0])


# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------

def band_for_score(score: float) -> str:
    if score >= 90:
        return "Excellent"
    if score >= 80:
        return "Proficient"
    if score >= 70:
        return "Developing"
    if score >= 60:
        return "Needs remediation"
    return "Unsafe"


def band_class(score: float) -> str:
    if score >= 90:
        return "excellent"
    if score >= 80:
        return "proficient"
    if score >= 70:
        return "developing"
    return "poor"


def _safe_features(features: dict[str, Any]) -> dict[str, float]:
    clean: dict[str, float] = {}
    for key in FEATURES:
        try:
            value = float(features.get(key, 0) or 0)
        except (TypeError, ValueError):
            value = 0.0
        clean[key] = float(np.clip(value, 0, 600))
    return clean


def _feature_vector(features: dict[str, Any]) -> np.ndarray:
    clean = _safe_features(features)
    return np.array([[clean[key] for key in FEATURES]], dtype=float)


def metric_health(key: str, value: float) -> float:
    """Return 0-100 health for one signal (higher is better)."""
    info = FEATURE_INFO[key]
    target = float(info["target"])
    value = float(value)
    if info["higher_better"]:
        return float(np.clip((value / max(target, 1e-6)) * 100.0, 0, 100))
    if target <= 0:
        if value <= 0:
            return 100.0
        if key in ("depth_deviation_mm_simulated",):
            return float(np.clip(100 - value * 55, 0, 100))
        return float(np.clip(100 - value * 30, 0, 100))
    if value <= target:
        return 100.0
    span = target if target > 1 else 1.0
    return float(np.clip(100 - ((value - target) / span) * 55, 0, 100))


# ---------------------------------------------------------------------------
# Synthetic training data
# ---------------------------------------------------------------------------

def write_reference_dataset() -> None:
    """Write the exact dataset supplied in the brief (100 rows)."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if REFERENCE_CSV.exists():
        return
    np.random.seed(42)
    n_samples = 100
    data = {
        "procedure_type": np.random.choice(
            ["Root Canal", "Extraction", "Filling", "Scaling", "Crown Prep"], n_samples
        ),
        "instrument_selection": np.random.randint(4, 11, n_samples),
        "procedure_time": np.random.randint(10, 90, n_samples),
        "over_drill": np.random.randint(0, 6, n_samples),
        "anesthesia_handling": np.random.randint(4, 11, n_samples),
        "bleeding_control": np.random.randint(4, 11, n_samples),
        "warning_counter": np.random.randint(0, 8, n_samples),
    }
    df = pd.DataFrame(data)
    df["performance"] = (
        (df["instrument_selection"] * 3)
        + (df["anesthesia_handling"] * 3)
        + (df["bleeding_control"] * 3)
        + (100 - df["over_drill"] * 8)
        + (100 - df["warning_counter"] * 5)
        + np.random.normal(0, 5, n_samples)
    ).clip(0, 100).astype(int)
    df.to_csv(REFERENCE_CSV, index=False)


def _generate_training_frame(n: int = 3200) -> pd.DataFrame:
    """Expand the supplied dataset into the 11 simulator signals.

    The supplied CSV describes five procedure types with six summary scores.
    The simulator emits eleven finer-grained signals, so each row is mapped
    deterministically (plus measurement noise) and the performance target is
    recomputed from those mapped signals with clinically weighted penalties.
    This keeps the direction of every effect from the supplied dataset while
    producing a target with a usable 0-100 spread.
    """
    rng = np.random.default_rng(RANDOM_STATE)
    procedure_types = np.array(["Root Canal", "Extraction", "Filling", "Scaling", "Crown Prep"])
    time_factor = {"Root Canal": 1.35, "Extraction": 0.95, "Filling": 0.8, "Scaling": 0.72, "Crown Prep": 1.1}

    procedure = rng.choice(procedure_types, n)
    instrument_selection = rng.integers(4, 11, n)
    procedure_time_min = rng.integers(10, 91, n)
    over_drill = rng.integers(0, 6, n)
    anesthesia_handling = rng.integers(4, 11, n)
    bleeding_control = rng.integers(4, 11, n)
    warning_counter = rng.integers(0, 8, n)

    accuracy = np.clip(instrument_selection * 10 + rng.normal(0, 2.0, n), 0, 100)
    depth_dev = np.clip(
        0.04 + over_drill * 0.19 + (10 - anesthesia_handling) * 0.035 + rng.normal(0, 0.07, n),
        0,
        2.6,
    )
    pressure = np.clip(
        np.round((10 - anesthesia_handling) / 2.0 + warning_counter / 3.0 + rng.normal(0, 0.8, n)),
        0,
        None,
    )
    missed = (anesthesia_handling <= 5).astype(int) + (anesthesia_handling <= 3).astype(int)
    bleed_delay = np.clip((10 - bleeding_control) * 1.7 + rng.normal(0, 1.1, n), 0, 30)
    hesitation = np.clip(
        np.round(warning_counter + (10 - instrument_selection) / 2.0 + rng.normal(0, 0.9, n)), 0, None
    )
    tool_changes = np.clip(
        np.round(2 + (10 - instrument_selection) + (10 - anesthesia_handling) / 2.0 + rng.normal(0, 1.0, n)),
        1,
        None,
    )
    warning_ack = np.clip(100 - warning_counter * 11 + rng.normal(0, 4, n), 0, 100)
    proc_time = np.clip(
        procedure_time_min * 60 * np.array([time_factor[p] for p in procedure]) + rng.normal(0, 85, n),
        25,
        620,
    )
    high_risk = (
        (over_drill >= 4) | (anesthesia_handling <= 4) | (warning_counter >= 6) | (bleeding_control <= 4)
    ).astype(int)

    # Add deliberately poor, early-exit/zero-accuracy, and excellent cases so every band (0-100) is well represented.
    worst_n, early_n, poor_n, best_n = 260, 260, 420, 160
    accuracy = np.concatenate([
        accuracy,
        rng.uniform(0, 25, worst_n),
        rng.uniform(0, 25, early_n),
        rng.uniform(15, 65, poor_n),
        rng.normal(99, 1.2, best_n),
    ])
    depth_dev = np.concatenate([
        depth_dev,
        rng.uniform(1.2, 2.5, worst_n),
        rng.uniform(1.0, 1.8, early_n),
        rng.uniform(0.45, 1.6, poor_n),
        rng.normal(0.12, 0.05, best_n),
    ])
    over_drill = np.concatenate([
        over_drill,
        rng.integers(2, 6, worst_n),
        np.zeros(early_n, dtype=int),
        rng.integers(0, 4, poor_n),
        np.zeros(best_n, dtype=int),
    ])
    pressure = np.concatenate([
        pressure,
        rng.integers(2, 8, worst_n),
        np.zeros(early_n),
        rng.integers(0, 5, poor_n),
        np.zeros(best_n),
    ])
    missed = np.concatenate([
        missed,
        rng.integers(1, 3, worst_n),
        rng.integers(0, 2, early_n),
        rng.integers(0, 2, poor_n),
        np.zeros(best_n, dtype=int),
    ])
    bleed_delay = np.concatenate([
        bleed_delay,
        rng.uniform(10, 30, worst_n),
        np.zeros(early_n),
        rng.uniform(2, 16, poor_n),
        rng.normal(1.0, 0.6, best_n),
    ])
    hesitation = np.concatenate([
        hesitation,
        rng.integers(3, 11, worst_n),
        rng.integers(0, 2, early_n),
        rng.integers(1, 6, poor_n),
        np.zeros(best_n),
    ])
    tool_changes = np.concatenate([
        tool_changes,
        rng.integers(1, 16, worst_n),
        np.zeros(early_n),
        rng.integers(0, 12, poor_n),
        rng.integers(2, 5, best_n),
    ])
    warning_ack = np.concatenate([
        warning_ack,
        rng.uniform(0, 35, worst_n),
        np.zeros(early_n),
        rng.uniform(0, 75, poor_n),
        rng.normal(99, 1.5, best_n),
    ])
    proc_time = np.concatenate([
        proc_time,
        rng.uniform(20, 480, worst_n),
        rng.uniform(1, 20, early_n),
        rng.uniform(15, 360, poor_n),
        rng.normal(110, 25, best_n),
    ])
    high_risk = np.concatenate([
        high_risk,
        rng.integers(1, 4, worst_n),
        rng.integers(0, 2, early_n),
        rng.integers(0, 3, poor_n),
        np.zeros(best_n, dtype=int),
    ])

    accuracy = np.clip(accuracy, 0, 100)
    depth_dev = np.clip(depth_dev, 0, 2.6)
    pressure = np.clip(pressure, 0, None)
    bleed_delay = np.clip(bleed_delay, 0, 35)
    hesitation = np.clip(hesitation, 0, None)
    tool_changes = np.clip(tool_changes, 1, None)
    warning_ack = np.clip(warning_ack, 0, 100)
    proc_time = np.clip(proc_time, 20, 650)

    score = (
        30.0 * (accuracy / 100.0)
        + 12.0 * (1 - np.minimum(depth_dev / 1.5, 1))
        + 10.0 * (1 - np.minimum(over_drill / 3.0, 1))
        + 10.0 * (1 - np.minimum(pressure / 5.0, 1))
        + 6.0 * (1 - np.minimum(missed / 2.0, 1))
        + 5.0 * (1 - np.minimum(bleed_delay / 12.0, 1))
        + 6.0 * (1 - np.minimum(hesitation / 6.0, 1))
        + 4.0 * (1 - np.minimum(tool_changes / 12.0, 1))
        + 8.0 * (warning_ack / 100.0)
        + 4.0 * (1 - np.minimum(proc_time / 300.0, 1))
        + 5.0 * (1 - np.minimum(high_risk / 3.0, 1))
        + rng.normal(0, 2.2, len(accuracy))
    )
    # Prevent incomplete/zero-accuracy runs from scoring high due to 0-error defaults
    acc_gate = np.where(accuracy < 50.0, 0.25 + 0.75 * (accuracy / 50.0), 1.0)
    score = np.clip(score * acc_gate, 0, 100)

    frame = pd.DataFrame(
        {
            "instrument_selection_accuracy_pct": np.round(accuracy, 1),
            "depth_deviation_mm_simulated": np.round(depth_dev, 2),
            "overdrill_events_simulated": over_drill.astype(int),
            "pressure_violation_events_simulated": pressure.astype(int),
            "missed_anaesthesia_check_simulated": missed.astype(int),
            "bleeding_control_delay_sec_simulated": np.round(bleed_delay, 1),
            "hesitation_count": hesitation.astype(int),
            "tool_changes": tool_changes.astype(int),
            "warning_ack_rate_pct": np.round(warning_ack, 1),
            "procedure_time_sec": proc_time.astype(int),
            "high_risk_attempt": high_risk.astype(int),
            "performance": np.round(score, 1),
        }
    )
    frame["performance_band"] = np.array([class_for_score(value) for value in frame["performance"]])
    return frame


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------

class PerformanceModel:
    def __init__(self) -> None:
        write_reference_dataset()
        frame = _generate_training_frame()
        if not TRAINING_CSV.exists():
            frame.to_csv(TRAINING_CSV, index=False)

        X = frame[FEATURES].to_numpy(dtype=float)
        y = frame["performance"].to_numpy(dtype=float)
        y_class = frame["performance_band"].to_numpy(dtype=int)

        X_train, X_rest, y_train, y_rest, c_train, c_rest = train_test_split(
            X, y, y_class, test_size=0.30, random_state=RANDOM_STATE, stratify=y_class
        )
        X_cal, X_test, y_cal, y_test, c_cal, c_test = train_test_split(
            X_rest, y_rest, c_rest, test_size=0.50, random_state=RANDOM_STATE, stratify=c_rest
        )

        self.classifier = RandomForestClassifier(
            n_estimators=260,
            max_depth=14,
            min_samples_leaf=2,
            max_features="sqrt",
            class_weight="balanced_subsample",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        )
        self.classifier.fit(X_train, c_train)
        self.class_means = np.array(
            [float(y_train[c_train == cls].mean()) if np.any(c_train == cls) else 50.0 for cls in range(5)]
        )

        # Combine predicted class probabilities into an expected score.
        cal_proba = self.classifier.predict_proba(X_cal)
        cal_expected = cal_proba @ self.class_means[self.classifier.classes_]
        self.calibrator = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=100)
        self.calibrator.fit(cal_expected, y_cal)

        test_proba = self.classifier.predict_proba(X_test)
        test_expected = test_proba @ self.class_means[self.classifier.classes_]
        test_cal = self.calibrator.predict(test_expected)
        self.metrics = {
            "band_accuracy": float(accuracy_score(c_test, self.classifier.predict(X_test))),
            "mae": float(np.mean(np.abs(test_cal - y_test))),
            "n_train": int(len(X_train)),
            "n_total": int(len(frame)),
            "trees": int(self.classifier.n_estimators),
            "classes": int(len(self.classifier.classes_)),
        }
        self.feature_importance = dict(
            sorted(
                zip(FEATURES, self.classifier.feature_importances_.tolist()),
                key=lambda item: item[1],
                reverse=True,
            )
        )

    def predict(self, features: dict[str, Any]) -> dict[str, Any]:
        vector = _feature_vector(features)
        proba = self.classifier.predict_proba(vector)[0]
        expected = float(proba @ self.class_means[self.classifier.classes_])
        calibrated = float(self.calibrator.predict(np.array([expected]))[0])
        performance = round(float(np.clip(calibrated, 0, 100)), 1)
        probabilities = {
            CLASS_LABELS[int(cls)]: round(float(p), 4)
            for cls, p in zip(self.classifier.classes_, proba)
        }
        clean = _safe_features(features)
        return {
            "performance": performance,
            "band": band_for_score(performance),
            "probabilities": probabilities,
            "confidence": round(float(np.max(proba)), 4),
            "feedback": analyse(clean),
            "feature_importance": self.feature_importance,
        }


@lru_cache(maxsize=1)
def get_model() -> PerformanceModel:
    return PerformanceModel()


def predict_performance(features: dict[str, Any]) -> dict[str, Any]:
    return get_model().predict(features)


def model_info() -> dict[str, Any]:
    model = get_model()
    return dict(model.metrics)


# ---------------------------------------------------------------------------
# Coaching
# ---------------------------------------------------------------------------

_MESSAGES = {
    "instrument_selection_accuracy_pct": {
        "low": "You reached for the wrong instrument too often. Re-read the step prompt before picking from the carrier.",
        "ok": "Instrument choice is solid. Keep confirming the step before you pick.",
    },
    "depth_deviation_mm_simulated": {
        "low": "Your tip wandered off the target. Zoom to the tooth and follow the green guide axis slowly.",
        "ok": "Depth control is close to target. Small, steady movements will tighten it further.",
    },
    "overdrill_events_simulated": {
        "low": "You drilled past the planned depth. Release the mouse the moment the gauge is full.",
        "ok": "You respected the depth stop. That is exactly the habit to keep.",
    },
    "pressure_violation_events_simulated": {
        "low": "Excess pointer speed was logged as pressure. Slow the movement while the button is held.",
        "ok": "Pressure stayed controlled.",
    },
    "missed_anaesthesia_check_simulated": {
        "low": "A safety check was skipped. Allergy, history and aspiration checks are never optional.",
        "ok": "Safety checks were completed before injecting.",
    },
    "bleeding_control_delay_sec_simulated": {
        "low": "Gauze pressure came late. Have the gauze ready before you deliver the tooth.",
        "ok": "Bleeding was controlled promptly.",
    },
    "hesitation_count": {
        "low": "Long pauses were recorded. Rehearse the step order so your hands keep moving with purpose.",
        "ok": "Your rhythm was composed.",
    },
    "tool_changes": {
        "low": "Too many instrument swaps. Plan the sequence and return each tool to its slot once.",
        "ok": "Instrument handling was efficient.",
    },
    "warning_ack_rate_pct": {
        "low": "You left safety warnings unacknowledged. Read the safety feed and press Ack every time.",
        "ok": "You acknowledged the warnings raised during the case.",
    },
    "procedure_time_sec": {
        "low": "The procedure ran long. Practise the sequence so you are not searching for the next step.",
        "ok": "Pace was appropriate for a training attempt.",
    },
    "high_risk_attempt": {
        "low": "A high-risk action was recorded (wrong site, wrong direction or forced instrument). Treat this as a never-event.",
        "ok": "No high-risk actions were recorded.",
    },
}


def analyse(features: dict[str, Any]) -> list[dict[str, Any]]:
    """Return per-signal health plus coaching, weakest first."""
    clean = _safe_features(features)
    items: list[dict[str, Any]] = []
    for key in FEATURES:
        info = FEATURE_INFO[key]
        value = clean[key]
        health = metric_health(key, value)
        items.append(
            {
                "key": key,
                "label": info["label"],
                "short": info["short"],
                "value": value,
                "unit": info["unit"],
                "target": info["target"],
                "higher_better": info["higher_better"],
                "health": round(health, 1),
                "message": _MESSAGES[key]["ok"] if health >= 75 else _MESSAGES[key]["low"],
                "severity": "good" if health >= 80 else "watch" if health >= 55 else "critical",
            }
        )
    return sorted(items, key=lambda item: item["health"])


def weaknesses(features: dict[str, Any], limit: int = 3) -> list[dict[str, Any]]:
    return [item for item in analyse(features) if item["health"] < 80][:limit]


def strengths(features: dict[str, Any], limit: int = 3) -> list[dict[str, Any]]:
    return sorted(analyse(features), key=lambda item: item["health"], reverse=True)[:limit]


def skill_axes(features: dict[str, Any]) -> list[dict[str, Any]]:
    """Six human-readable axes for the radar chart."""
    clean = _safe_features(features)
    return [
        {"axis": "Instrument choice", "value": metric_health("instrument_selection_accuracy_pct", clean["instrument_selection_accuracy_pct"])},
        {"axis": "Depth control", "value": metric_health("depth_deviation_mm_simulated", clean["depth_deviation_mm_simulated"]) * 0.6 + metric_health("overdrill_events_simulated", clean["overdrill_events_simulated"]) * 0.4},
        {"axis": "Safety", "value": np.mean([
            metric_health("pressure_violation_events_simulated", clean["pressure_violation_events_simulated"]),
            metric_health("missed_anaesthesia_check_simulated", clean["missed_anaesthesia_check_simulated"]),
            metric_health("high_risk_attempt", clean["high_risk_attempt"]),
        ])},
        {"axis": "Efficiency", "value": np.mean([
            metric_health("procedure_time_sec", clean["procedure_time_sec"]),
            metric_health("tool_changes", clean["tool_changes"]),
        ])},
        {"axis": "Awareness", "value": metric_health("warning_ack_rate_pct", clean["warning_ack_rate_pct"])},
        {"axis": "Composure", "value": np.mean([
            metric_health("hesitation_count", clean["hesitation_count"]),
            metric_health("bleeding_control_delay_sec_simulated", clean["bleeding_control_delay_sec_simulated"]),
        ])},
    ]


if __name__ == "__main__":
    write_reference_dataset()
    model = get_model()
    print(json.dumps(model.metrics, indent=2))
    demo = {
        "instrument_selection_accuracy_pct": 97,
        "depth_deviation_mm_simulated": 0.24,
        "overdrill_events_simulated": 0,
        "pressure_violation_events_simulated": 0,
        "missed_anaesthesia_check_simulated": 0,
        "bleeding_control_delay_sec_simulated": 2,
        "hesitation_count": 1,
        "tool_changes": 4,
        "warning_ack_rate_pct": 100,
        "procedure_time_sec": 128,
        "high_risk_attempt": 0,
    }
    print(json.dumps({k: v for k, v in model.predict(demo).items() if k != "probabilities"}, indent=2))
