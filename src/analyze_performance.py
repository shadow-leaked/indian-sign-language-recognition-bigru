from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
    balanced_accuracy_score,
    matthews_corrcoef,
    cohen_kappa_score
)

# ============================================================
# PROJECT CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "docs" / "results"

DEVELOPER = "Aribam Aditya Sharma"
PROJECT = "Indian Sign Language Recognition - BiGRU"

RUNS = {
    "baseline": {
        "path": ROOT / "outputs/new_model/test_evaluation/test_predictions.csv",
        "name": "Baseline BiGRU",
        "split": "Test"
    },
    "control": {
        "path": ROOT / "outputs/optimized/control/validation_predictions.csv",
        "name": "Control BiGRU",
        "split": "Validation"
    },
    "optimized": {
        "path": ROOT / "outputs/optimized/v2/validation_predictions.csv",
        "name": "Optimized BiGRU",
        "split": "Validation"
    }
}

# ============================================================
# VISUAL DESIGN
# ============================================================

BG = "#080F1D"
PANEL = "#111F32"
CYAN = "#22D3EE"
PURPLE = "#A78BFA"
GREEN = "#34D399"
AMBER = "#F59E0B"
RED = "#FB7185"
WHITE = "#F1F5F9"
MUTED = "#94A3B8"
GRID = "#26384D"

plt.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor": PANEL,
    "savefig.facecolor": BG,
    "axes.edgecolor": GRID,
    "axes.labelcolor": WHITE,
    "axes.titlecolor": WHITE,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "text.color": WHITE,
    "grid.color": GRID,
    "grid.alpha": 0.4,
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "legend.facecolor": PANEL,
    "legend.edgecolor": GRID,
    "legend.labelcolor": WHITE,
    "svg.fonttype": "none"
})


def create_figure(width=12, height=7):
    return plt.subplots(figsize=(width, height))


def save_figure(fig, folder, name):
    folder.mkdir(parents=True, exist_ok=True)

    fig.text(
        0.02, 0.012,
        PROJECT + " | " + DEVELOPER,
        fontsize=8,
        color=MUTED
    )

    fig.tight_layout(rect=(0, 0.035, 1, 1))

    for extension in ("png", "svg"):
        fig.savefig(
            folder / f"{name}.{extension}",
            dpi=300,
            bbox_inches="tight",
            pad_inches=0.2
        )

    plt.close(fig)
    print(f"[GENERATED] {folder.name}/{name}")


def find_column(df, candidates, required=True):
    lookup = {
        str(c).strip().lower(): c
        for c in df.columns
    }

    for candidate in candidates:
        if candidate.lower() in lookup:
            return lookup[candidate.lower()]

    if required:
        raise ValueError(
            f"Required column not found. "
            f"Expected one of {candidates}. "
            f"Available columns: {list(df.columns)}"
        )

    return None


# ============================================================
# LOAD AND VALIDATE PREDICTIONS
# ============================================================

def load_predictions(path):
    df = pd.read_csv(path, encoding="utf-8-sig")

    actual_col = find_column(df, [
        "actual_label", "true_label", "actual",
        "true", "target", "y_true", "label",
        "ground_truth"
    ])

    predicted_col = find_column(df, [
        "predicted_label", "prediction",
        "predicted", "pred", "y_pred",
        "pred_label"
    ])

    confidence_col = find_column(df, [
        "confidence", "probability",
        "max_probability", "max_prob",
        "score", "pred_confidence"
    ], required=False)

    if df.empty:
        raise ValueError("Prediction file is empty.")

    if df[[actual_col, predicted_col]].isna().any().any():
        raise ValueError("Missing actual or predicted labels.")

    actual = df[actual_col].astype(str).str.strip()
    predicted = df[predicted_col].astype(str).str.strip()

    confidence = None

    if confidence_col is not None:
        values = pd.to_numeric(
            df[confidence_col],
            errors="coerce"
        ).to_numpy()

        if (
            np.isfinite(values).all()
            and ((values >= 0) & (values <= 1)).all()
        ):
            confidence = values
        else:
            print("[WARNING] Invalid confidence values. "
                  "Confidence charts skipped.")

    return df, actual, predicted, confidence


# ============================================================
# PERFORMANCE METRICS
# ============================================================

def calculate_metrics(actual, predicted, labels):
    return {
        "samples": int(len(actual)),
        "classes": int(len(labels)),
        "correct_predictions": int(
            (actual == predicted).sum()
        ),
        "incorrect_predictions": int(
            (actual != predicted).sum()
        ),
        "accuracy": float(
            accuracy_score(actual, predicted)
        ),
        "balanced_accuracy": float(
            balanced_accuracy_score(actual, predicted)
        ),
        "macro_precision": float(
            precision_score(
                actual, predicted,
                labels=labels,
                average="macro",
                zero_division=0
            )
        ),
        "macro_recall": float(
            recall_score(
                actual, predicted,
                labels=labels,
                average="macro",
                zero_division=0
            )
        ),
        "macro_f1": float(
            f1_score(
                actual, predicted,
                labels=labels,
                average="macro",
                zero_division=0
            )
        ),
        "weighted_f1": float(
            f1_score(
                actual, predicted,
                average="weighted",
                zero_division=0
            )
        ),
        "cohen_kappa": float(
            cohen_kappa_score(actual, predicted)
        ),
        "matthews_correlation": float(
            matthews_corrcoef(actual, predicted)
        )
    }


# ============================================================
# CONFUSION MATRIX
# ============================================================

def plot_confusion(actual, predicted, labels,
                   folder, title, normalized=False):

    matrix = confusion_matrix(
        actual,
        predicted,
        labels=labels,
        normalize="true" if normalized else None
    )

    fig, ax = create_figure(19, 17)

    image = ax.imshow(
        matrix,
        cmap="magma",
        interpolation="nearest",
        vmin=0,
        vmax=1 if normalized else None
    )

    fig.colorbar(image, ax=ax, fraction=0.035, pad=0.02)

    ax.set_xticks(np.arange(len(labels)))
    ax.set_yticks(np.arange(len(labels)))

    ax.set_xticklabels(
        labels,
        rotation=90,
        fontsize=8
    )

    ax.set_yticklabels(labels, fontsize=8)

    ax.set_xlabel("Predicted Sign")
    ax.set_ylabel("Actual Sign")

    suffix = (
        "Normalized Confusion Matrix"
        if normalized
        else "Confusion Matrix"
    )

    ax.set_title(f"{title}\n{suffix}", fontsize=19, pad=18)

    for row in range(len(labels)):
        for col in range(len(labels)):
            value = matrix[row, col]

            if value > 0:
                annotation = (
                    f"{value:.0%}"
                    if normalized
                    else str(int(value))
                )

                color = (
                    BG if value > matrix.max() * 0.75
                    else WHITE
                )

                ax.text(
                    col, row,
                    annotation,
                    ha="center",
                    va="center",
                    fontsize=6,
                    color=color
                )

    name = (
        "confusion_matrix_normalized"
        if normalized
        else "confusion_matrix"
    )

    save_figure(fig, folder, name)


# ============================================================
# OVERALL PERFORMANCE
# ============================================================

def plot_overall(metrics, folder, title):
    names = [
        "Accuracy",
        "Macro Precision",
        "Macro Recall",
        "Macro F1",
        "Weighted F1"
    ]

    values = [
        metrics["accuracy"],
        metrics["macro_precision"],
        metrics["macro_recall"],
        metrics["macro_f1"],
        metrics["weighted_f1"]
    ]

    fig, ax = create_figure(12, 7)

    bars = ax.bar(
        names,
        np.array(values) * 100,
        color=[CYAN, PURPLE, GREEN, AMBER, RED],
        width=0.58
    )

    ax.set_ylim(0, 110)
    ax.set_ylabel("Performance (%)")
    ax.set_title(
        f"{title}\nClassification Performance",
        fontsize=20,
        pad=20
    )

    ax.grid(axis="y")
    ax.set_axisbelow(True)

    ax.bar_label(
        bars,
        labels=[f"{v:.2%}" for v in values],
        padding=6,
        fontsize=13,
        color=WHITE
    )

    save_figure(fig, folder, "overall_performance")


# ============================================================
# PER-CLASS METRICS
# ============================================================

def plot_per_class(report, metric, folder, title):
    data = report.sort_values(metric, ascending=True)

    fig, ax = create_figure(
        13, max(10, len(data) * 0.33)
    )

    values = data[metric].to_numpy()

    colors = [
        GREEN if v >= 0.9
        else CYAN if v >= 0.75
        else AMBER if v >= 0.5
        else RED
        for v in values
    ]

    bars = ax.barh(
        data.index,
        values * 100,
        color=colors,
        height=0.7
    )

    ax.set_xlim(0, 113)
    ax.set_xlabel(f"{metric.upper()} (%)")
    ax.set_title(
        f"{title}\n{metric.upper()} by Sign Class",
        fontsize=19,
        pad=18
    )

    ax.grid(axis="x")
    ax.set_axisbelow(True)

    ax.bar_label(
        bars,
        labels=[f"{v:.0%}" for v in values],
        padding=4,
        fontsize=8
    )

    save_figure(
        fig,
        folder,
        f"{metric}_per_class"
    )


# ============================================================
# CLASS DISTRIBUTION
# ============================================================

def plot_distribution(actual, folder, title):
    counts = actual.value_counts().sort_index()

    fig, ax = create_figure(16, 7)

    ax.bar(
        counts.index,
        counts.values,
        color=CYAN,
        width=0.7
    )

    ax.tick_params(axis="x", rotation=90)
    ax.set_ylabel("Number of Samples")
    ax.set_title(
        f"{title}\nEvaluation Class Distribution",
        fontsize=19,
        pad=18
    )

    ax.grid(axis="y")
    ax.set_axisbelow(True)

    save_figure(fig, folder, "class_distribution")


# ============================================================
# MOST FREQUENT CLASSIFICATION ERRORS
# ============================================================

def plot_errors(actual, predicted, folder, title):
    errors = pd.DataFrame({
        "actual": actual,
        "predicted": predicted
    })

    errors = errors[
        errors["actual"] != errors["predicted"]
    ]

    pairs = (
        errors.groupby(["actual", "predicted"])
        .size()
        .reset_index(name="count")
        .sort_values("count", ascending=False)
    )

    pairs.to_csv(
        folder / "confused_sign_pairs.csv",
        index=False
    )

    if pairs.empty:
        print("[INFO] No classification errors.")
        return

    top = pairs.head(15).sort_values("count")

    names = (
        top["actual"] + " -> " + top["predicted"]
    )

    fig, ax = create_figure(
        13, max(5, len(top) * 0.55)
    )

    bars = ax.barh(
        names,
        top["count"],
        color=RED
    )

    ax.bar_label(bars, padding=5)

    ax.set_xlim(0, top["count"].max() + 1)
    ax.set_xlabel("Misclassification Count")

    ax.set_title(
        f"{title}\nMost Confused Sign Pairs",
        fontsize=19,
        pad=18
    )

    ax.grid(axis="x")
    ax.set_axisbelow(True)

    save_figure(fig, folder, "confused_sign_pairs")


# ============================================================
# CONFIDENCE DISTRIBUTION
# ============================================================

def plot_confidence(actual, predicted,
                    confidence, folder, title):

    correct = (actual == predicted).to_numpy()

    fig, ax = create_figure(12, 7)

    bins = np.linspace(0, 1, 21)

    ax.hist(
        confidence[correct],
        bins=bins,
        color=GREEN,
        alpha=0.75,
        label="Correct predictions"
    )

    ax.hist(
        confidence[~correct],
        bins=bins,
        color=RED,
        alpha=0.75,
        label="Incorrect predictions"
    )

    ax.set_xlim(0, 1)
    ax.set_xlabel("Softmax Confidence")
    ax.set_ylabel("Number of Predictions")

    ax.set_title(
        f"{title}\nPrediction Confidence Distribution",
        fontsize=19,
        pad=18
    )

    ax.legend()
    ax.grid(axis="y")

    save_figure(fig, folder, "confidence_distribution")


# ============================================================
# CONFIDENCE THRESHOLD ANALYSIS
# ============================================================

def plot_threshold(actual, predicted,
                   confidence, folder, title):

    correct = (actual == predicted).to_numpy()
    rows = []

    for threshold in np.linspace(0, 0.99, 100):
        accepted = confidence >= threshold
        count = int(accepted.sum())

        rows.append({
            "threshold": float(threshold),
            "accepted_samples": count,
            "coverage": float(accepted.mean()),
            "accepted_accuracy": (
                float(correct[accepted].mean())
                if count > 0
                else np.nan
            )
        })

    data = pd.DataFrame(rows)

    data.to_csv(
        folder / "confidence_threshold_analysis.csv",
        index=False
    )

    fig, ax = create_figure(12, 7)

    ax.plot(
        data["threshold"],
        data["accepted_accuracy"] * 100,
        color=GREEN,
        linewidth=2.5,
        label="Accuracy among accepted predictions"
    )

    ax.plot(
        data["threshold"],
        data["coverage"] * 100,
        color=CYAN,
        linewidth=2.5,
        label="Prediction coverage"
    )

    ax.set_ylim(0, 105)
    ax.set_xlabel("Confidence Threshold")
    ax.set_ylabel("Percentage (%)")

    ax.set_title(
        f"{title}\nConfidence Threshold Trade-off",
        fontsize=19,
        pad=18
    )

    ax.legend()
    ax.grid(True)

    save_figure(
        fig, folder,
        "confidence_threshold_analysis"
    )


# ============================================================
# ANALYZE INDIVIDUAL MODEL
# ============================================================

def analyze_run(key, config):
    path = config["path"]

    if not path.is_file():
        print(f"[MISSING] {path.relative_to(ROOT)}")
        return None

    folder = RESULTS / key
    folder.mkdir(parents=True, exist_ok=True)

    df, actual, predicted, confidence = (
        load_predictions(path)
    )

    labels = sorted(
        set(actual) | set(predicted)
    )

    title = (
        f'{config["name"]} - '
        f'{config["split"]} Evaluation'
    )

    metrics = calculate_metrics(
        actual, predicted, labels
    )

    metrics["model"] = config["name"]
    metrics["evaluation_split"] = config["split"]

    with open(
        folder / "performance_metrics.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(metrics, file, indent=4)

    report = pd.DataFrame(
        classification_report(
            actual,
            predicted,
            labels=labels,
            output_dict=True,
            zero_division=0
        )
    ).transpose().loc[labels]

    report.to_csv(
        folder / "per_class_metrics.csv",
        index_label="class"
    )

    plot_confusion(
        actual, predicted, labels,
        folder, title
    )

    plot_confusion(
        actual, predicted, labels,
        folder, title,
        normalized=True
    )

    plot_overall(metrics, folder, title)

    for metric in ["precision", "recall", "f1-score"]:
        plot_per_class(
            report, metric, folder, title
        )

    plot_distribution(actual, folder, title)
    plot_errors(actual, predicted, folder, title)

    if confidence is not None:
        plot_confidence(
            actual, predicted,
            confidence, folder, title
        )

        plot_threshold(
            actual, predicted,
            confidence, folder, title
        )
    else:
        print("[INFO] Confidence data unavailable.")

    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)

    for name, value in metrics.items():
        if isinstance(value, float):
            print(f"{name:25s}: {value:.4f}")
        else:
            print(f"{name:25s}: {value}")

    print()

    return {
        "metrics": metrics,
        "data": df,
        "actual": actual,
        "predicted": predicted
    }


# ============================================================
# CONTROL VS OPTIMIZED MODEL COMPARISON
# ============================================================

def compare_models(control, optimized):

    if control is None or optimized is None:
        print("[SKIPPED] Comparison requires both runs.")
        return

    left = control["data"]
    right = optimized["data"]

    candidates = [
        "dataset_index", "sample_id",
        "index", "video_id", "feature_path"
    ]

    left_id = find_column(
        left, candidates, required=False
    )

    right_id = find_column(
        right, candidates, required=False
    )

    if left_id is None or right_id is None:
        print("[SKIPPED] Cannot verify matching sample IDs.")
        return

    a = pd.DataFrame({
        "id": left[left_id].astype(str),
        "actual": control["actual"]
    })

    b = pd.DataFrame({
        "id": right[right_id].astype(str),
        "actual": optimized["actual"]
    })

    if (
        a["id"].duplicated().any()
        or b["id"].duplicated().any()
    ):
        print("[SKIPPED] Duplicate sample IDs.")
        return

    a = a.sort_values("id").reset_index(drop=True)
    b = b.sort_values("id").reset_index(drop=True)

    if not a.equals(b):
        print("[SKIPPED] Validation samples do not match.")
        return

    folder = RESULTS / "comparison"
    folder.mkdir(parents=True, exist_ok=True)

    keys = [
        "accuracy",
        "macro_precision",
        "macro_recall",
        "macro_f1"
    ]

    names = [
        "Accuracy",
        "Precision",
        "Recall",
        "F1 Score"
    ]

    c = [
        control["metrics"][key] * 100
        for key in keys
    ]

    o = [
        optimized["metrics"][key] * 100
        for key in keys
    ]

    comparison = pd.DataFrame({
        "metric": names,
        "control_percent": c,
        "optimized_percent": o,
        "change_percentage_points": (
            np.array(o) - np.array(c)
        )
    })

    comparison.to_csv(
        folder / "model_comparison.csv",
        index=False
    )

    fig, ax = create_figure(13, 8)

    x = np.arange(len(names))
    width = 0.32

    bars1 = ax.bar(
        x - width / 2,
        c,
        width,
        color=PURPLE,
        label="Control"
    )

    bars2 = ax.bar(
        x + width / 2,
        o,
        width,
        color=CYAN,
        label="Optimized"
    )

    ax.bar_label(
        bars1,
        fmt="%.2f%%",
        padding=5,
        fontsize=10
    )

    ax.bar_label(
        bars2,
        fmt="%.2f%%",
        padding=5,
        fontsize=10
    )

    ax.set_xticks(x)
    ax.set_xticklabels(names)
    ax.set_ylim(0, 115)

    ax.set_ylabel("Validation Performance (%)")

    ax.set_title(
        "Control vs Optimized BiGRU\n"
        "Matched Validation Samples",
        fontsize=20,
        pad=20
    )

    ax.legend()
    ax.grid(axis="y")
    ax.set_axisbelow(True)

    save_figure(fig, folder, "model_comparison")

    print("\nMODEL COMPARISON")
    print(comparison.to_string(index=False))


# ============================================================
# COPY EXISTING TRAINING CURVES
# ============================================================

def export_training_curves():
    import shutil

    mapping = {
        "control": "control",
        "v2": "optimized"
    }

    for source_name, target_name in mapping.items():
        source = (
            ROOT / "outputs/optimized" / source_name
        )

        target = RESULTS / target_name
        target.mkdir(parents=True, exist_ok=True)

        for extension in ["png", "svg"]:
            file = source / f"training_curves.{extension}"

            if file.is_file():
                shutil.copy2(file, target / file.name)
                print(f"[COPIED] {target_name}/{file.name}")


# ============================================================
# MAIN EXECUTION
# ============================================================

def main():
    RESULTS.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print(PROJECT)
    print("Developer:", DEVELOPER)
    print("Performance Visualization Pipeline")
    print("=" * 70)

    results = {}
    failures = []

    for key, config in RUNS.items():
        try:
            results[key] = analyze_run(key, config)

        except Exception as error:
            results[key] = None
            failures.append(key)
            print(f"[ERROR] {key}: {error}")

    compare_models(
        results.get("control"),
        results.get("optimized")
    )

    export_training_curves()

    print("\n" + "=" * 70)
    print("PERFORMANCE ANALYSIS SUMMARY")
    print("=" * 70)

    for key, result in results.items():
        if result is not None:
            print(f"[COMPLETED] {key}")
        else:
            print(f"[NOT COMPLETED] {key}")

    print("\nGraphics directory:", RESULTS)

    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
