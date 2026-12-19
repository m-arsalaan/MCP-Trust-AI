
import csv
import json
import statistics
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    PROJECT_ROOT
    / "results"
    / "five_baseline_trials.csv"
)

OUTPUT_CSV = (
    PROJECT_ROOT
    / "results"
    / "paired_comparison.csv"
)

OUTPUT_JSON = (
    PROJECT_ROOT
    / "results"
    / "paired_comparison_summary.json"
)

BUDGETS = [5, 10, 15, 20, 30, 40]

# Two-sided 95% t critical value for 29 degrees of freedom (30 paired trials).
T_CRITICAL = 2.04523


def load_results():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            "Five-baseline results not found. "
            "Run the five-baseline experiment first."
        )

    with open(
        INPUT_FILE,
        "r",
        newline="",
        encoding="utf-8"
    ) as file:

        return list(csv.DictReader(file))


def calculate_paired_comparison(rows, budget, metric):

    budget_rows = [
        row for row in rows
        if int(row["budget"]) == budget
    ]

    budget_rows.sort(
        key=lambda row: int(row["trial"])
    )

    differences = []

    for row in budget_rows:

        adaptive = float(
            row[f"adaptive_{metric}"]
        )

        action = float(
            row[f"action_{metric}"]
        )

        differences.append(adaptive - action)

    if len(differences) < 2:
        raise ValueError(
            f"Not enough paired trials for budget {budget}"
        )

    wins = sum(
        difference > 0.000001
        for difference in differences
    )

    losses = sum(
        difference < -0.000001
        for difference in differences
    )

    ties = len(differences) - wins - losses

    mean_difference = statistics.mean(differences)
    std_difference = statistics.stdev(differences)

    standard_error = (
        std_difference / (len(differences) ** 0.5)
    )

    margin = T_CRITICAL * standard_error

    return {
        "budget": budget,
        "trials": len(differences),
        "adaptive_wins": wins,
        "ties": ties,
        "adaptive_losses": losses,
        "mean_improvement": round(mean_difference, 3),
        "standard_deviation": round(std_difference, 3),
        "confidence_interval_lower": round(
            mean_difference - margin, 3
        ),
        "confidence_interval_upper": round(
            mean_difference + margin, 3
        ),
        "trial_differences": [
            round(value, 3)
            for value in differences
        ]
    }


def run_comparison():

    rows = load_results()

    output = []

    print("\nPAIRED ADAPTIVE VS FIXED ACTION-AWARE COMPARISON")
    print("=" * 95)

    for budget in BUDGETS:

        coverage = calculate_paired_comparison(
            rows,
            budget,
            "complete_coverage"
        )

        completeness = calculate_paired_comparison(
            rows,
            budget,
            "completeness"
        )

        result = {
            "budget": budget,
            "trials": coverage["trials"],

            "coverage_improvement_pp":
                coverage["mean_improvement"],

            "coverage_ci_lower":
                coverage["confidence_interval_lower"],

            "coverage_ci_upper":
                coverage["confidence_interval_upper"],

            "coverage_wins":
                coverage["adaptive_wins"],

            "coverage_ties":
                coverage["ties"],

            "coverage_losses":
                coverage["adaptive_losses"],

            "completeness_improvement_pp":
                completeness["mean_improvement"],

            "completeness_ci_lower":
                completeness["confidence_interval_lower"],

            "completeness_ci_upper":
                completeness["confidence_interval_upper"],

            "completeness_wins":
                completeness["adaptive_wins"],

            "completeness_ties":
                completeness["ties"],

            "completeness_losses":
                completeness["adaptive_losses"]
        }

        output.append(result)

        print(f"\nEvidence budget: {budget}")

        print(
            "Complete coverage improvement: "
            f"{coverage['mean_improvement']:+.3f} percentage points"
        )

        print(
            "95% confidence interval: "
            f"[{coverage['confidence_interval_lower']:.3f}, "
            f"{coverage['confidence_interval_upper']:.3f}]"
        )

        print(
            "Trial results (wins / ties / losses): "
            f"{coverage['adaptive_wins']} / "
            f"{coverage['ties']} / "
            f"{coverage['adaptive_losses']}"
        )

        print(
            "Completeness improvement: "
            f"{completeness['mean_improvement']:+.3f} percentage points"
        )

        print(
            "Completeness wins / ties / losses: "
            f"{completeness['adaptive_wins']} / "
            f"{completeness['ties']} / "
            f"{completeness['adaptive_losses']}"
        )

    OUTPUT_CSV.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_CSV,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=output[0].keys()
        )

        writer.writeheader()
        writer.writerows(output)

    with open(
        OUTPUT_JSON,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(output, file, indent=4)

    print("\nComparison results saved:")
    print("results/paired_comparison.csv")
    print("results/paired_comparison_summary.json")


if __name__ == "__main__":
    run_comparison()
