
import csv
import json
import random
import statistics
import sys
from pathlib import Path
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.security_analyzer import SecurityAnalyzer
from ai_engine.evidence_selector import EvidenceSelector
from ai_engine.evidence_gap_analyzer import EvidenceGapAnalyzer


BUDGETS = [5, 10, 15, 20, 30, 40]
TRIALS = 30
TOTAL_ACTIONS = 40


class BenchmarkEvidenceStore:

    def __init__(self, events):
        self.events = events

    def get_events_by_action_id(self, action_id):

        return [
            event for event in self.events
            if len(event) > 7 and event[7] == action_id
        ]


def create_dataset():

    events = []
    event_id = 1

    for i in range(TOTAL_ACTIONS):

        action_id = f"BENCH-ACTION-{i + 1}"

        records = [
            ("request_received", "received"),
            ("tool_selection", "selected"),
            ("validation", "passed"),
            ("authorization", "allowed"),
            ("tool_execution", "executed")
        ]

        for event_type, status in records:

            events.append((
                event_id,
                f"2026-12-18T10:{i % 60:02d}:00",
                event_type,
                "read_file",
                {"file": f"file_{i + 1}.txt"},
                status,
                {"benchmark": True},
                action_id
            ))

            event_id += 1

    return events


def hide_evidence(events, seed):

    rng = random.Random(seed)
    visible = []

    for event in events:

        if event[2] in ("validation", "authorization"):

            if rng.random() < 0.40:
                continue

        visible.append(event)

    return visible


def evaluate_metrics(events):

    groups = {}

    for event in events:

        action_id = event[7] if len(event) > 7 else None

        if action_id:
            groups.setdefault(action_id, []).append(event)

    execution_actions = set()
    complete_actions = set()

    for action_id, records in groups.items():

        executions = [
            event for event in records
            if (
                event[2] == "tool_execution"
                and event[5] == "executed"
            )
        ]

        if not executions:
            continue

        execution_actions.add(action_id)

        tool = executions[0][3]

        validation = any(
            event[2] == "validation"
            and event[3] == tool
            and event[5] == "passed"
            for event in records
        )

        authorization = any(
            event[2] == "authorization"
            and event[3] == tool
            and event[5] == "allowed"
            for event in records
        )

        if validation and authorization:
            complete_actions.add(action_id)

    selected_count = len(execution_actions)
    complete_count = len(complete_actions)

    return {
        "execution_actions": selected_count,
        "complete_actions": complete_count,

        "completeness": (
            complete_count / selected_count * 100
            if selected_count else 0
        ),

        "coverage": (
            selected_count / TOTAL_ACTIONS * 100
        ),

        "complete_coverage": (
            complete_count / TOTAL_ACTIONS * 100
        )
    }


def fixed_relevance_selection(events, budget, selector, query):

    ranked = selector.rank_evidence(events, query)

    return [
        event for score, event in ranked
        if score > 0
    ][:budget]


def fixed_diverse_selection(events, budget, selector, query):

    ranked = selector.rank_diverse_evidence(
        events,
        query
    )

    return [
        event for score, event in ranked
        if score > 0
    ][:budget]


def fixed_action_selection(events, budget, selector, query):

    execution_events = [
        event for event in events
        if (
            event[2] == "tool_execution"
            and event[5] == "executed"
        )
    ]

    ranked_executions = selector.rank_evidence(
        execution_events,
        query
    )

    execution_scores = {
        event[7]: score
        for score, event in ranked_executions
        if len(event) > 7 and event[7]
    }

    groups = {}

    for event in events:

        action_id = event[7] if len(event) > 7 else None

        if action_id:
            groups.setdefault(action_id, []).append(event)

    ranked_groups = []

    for action_id, records in groups.items():

        if action_id not in execution_scores:
            continue

        ranked_groups.append((
            execution_scores[action_id],
            action_id,
            records
        ))

    ranked_groups.sort(
        key=lambda item: item[0],
        reverse=True
    )

    selected = []

    for score, action_id, records in ranked_groups:

        if len(selected) + len(records) > budget:
            continue

        selected.extend(records)

    return selected


def random_selection(events, budget, seed):

    rng = random.Random(seed)
    shuffled = list(events)
    rng.shuffle(shuffled)

    return shuffled[:budget]


def count_recovered_events(selected_events, visible_events):

    visible_ids = {
        event[0]
        for event in visible_events
    }

    return sum(
        1 for event in selected_events
        if event[0] not in visible_ids
    )


def run_experiment():

    full_dataset = create_dataset()

    selector = EvidenceSelector()
    gap_analyzer = EvidenceGapAnalyzer()

    query = "security investigation read_file"

    trial_results = []

    for seed in range(TRIALS):

        visible_events = hide_evidence(
            full_dataset,
            seed
        )

        random.Random(seed).shuffle(visible_events)

        store = BenchmarkEvidenceStore(full_dataset)

        for budget in BUDGETS:

            relevance_events = fixed_relevance_selection(
                visible_events,
                budget,
                selector,
                query
            )

            diverse_events = fixed_diverse_selection(
                visible_events,
                budget,
                selector,
                query
            )

            action_events = fixed_action_selection(
                visible_events,
                budget,
                selector,
                query
            )

            random_events = random_selection(
                visible_events,
                budget,
                seed * 1000 + budget
            )

            adaptive_analyzer = SecurityAnalyzer(
                evidence_store=store
            )

            adaptive_result = adaptive_analyzer.analyze(
                visible_events,
                query,
                evidence_limit=budget
            )

            adaptive_events = adaptive_result["selected_events"]

            methods = {
                "relevance": relevance_events,
                "diverse": diverse_events,
                "action": action_events,
                "random": random_events,
                "adaptive": adaptive_events
            }

            metrics = {
                name: evaluate_metrics(events)
                for name, events in methods.items()
            }

            gaps = {
                name: len(
                    gap_analyzer.identify_gaps(events)
                )
                for name, events in methods.items()
            }

            row = {
                "trial": seed + 1,
                "budget": budget
            }

            for name, result in metrics.items():

                row[f"{name}_completeness"] = result["completeness"]
                row[f"{name}_coverage"] = result["coverage"]
                row[f"{name}_complete_coverage"] = result["complete_coverage"]
                row[f"{name}_selected"] = len(methods[name])
                row[f"{name}_gaps"] = gaps[name]

            row["adaptive_hidden_recovered"] = count_recovered_events(
                adaptive_events,
                visible_events
            )

            row["adaptive_additional_evidence"] = (
                adaptive_result["acquired_evidence_count"]
            )

            trial_results.append(row)

    method_names = [
        "relevance",
        "diverse",
        "action",
        "random",
        "adaptive"
    ]

    metric_fields = []

    for name in method_names:

        metric_fields.extend([
            f"{name}_completeness",
            f"{name}_coverage",
            f"{name}_complete_coverage",
            f"{name}_selected",
            f"{name}_gaps"
        ])

    metric_fields.extend([
        "adaptive_hidden_recovered",
        "adaptive_additional_evidence"
    ])

    summary = []

    for budget in BUDGETS:

        rows = [
            row for row in trial_results
            if row["budget"] == budget
        ]

        result = {
            "budget": budget,
            "trials": len(rows)
        }

        for field in metric_fields:

            values = [
                row[field]
                for row in rows
            ]

            result[field] = round(
                statistics.mean(values),
                2
            )

            result[f"{field}_std"] = round(
                statistics.stdev(values),
                2
            )

        summary.append(result)

    results_dir = PROJECT_ROOT / "results"
    results_dir.mkdir(exist_ok=True)

    with open(
        results_dir / "five_baseline_trials.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=trial_results[0].keys()
        )

        writer.writeheader()
        writer.writerows(trial_results)

    with open(
        results_dir / "five_baseline_summary.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(summary, file, indent=4)

    print("\nFIVE-BASELINE ADAPTIVE EVIDENCE EXPERIMENT")
    print("=" * 100)

    for result in summary:

        print(f"\nEvidence budget: {result['budget']}")

        print(
            f"{'Method':<20}"
            f"{'Completeness':>14}"
            f"{'Coverage':>12}"
            f"{'Complete coverage':>21}"
            f"{'Selected':>12}"
        )

        for name, label in [
            ("relevance", "Fixed relevance"),
            ("diverse", "Fixed diverse"),
            ("action", "Fixed action-aware"),
            ("random", "Random baseline"),
            ("adaptive", "Adaptive")
        ]:

            print(
                f"{label:<20}"
                f"{result[name + '_completeness']:>13.2f}%"
                f"{result[name + '_coverage']:>11.2f}%"
                f"{result[name + '_complete_coverage']:>20.2f}%"
                f"{result[name + '_selected']:>12.2f}"
            )

        print(
            "\nAverage evidence gaps "
            "(relevance/diverse/action/random/adaptive): "
            f"{result['relevance_gaps']} / "
            f"{result['diverse_gaps']} / "
            f"{result['action_gaps']} / "
            f"{result['random_gaps']} / "
            f"{result['adaptive_gaps']}"
        )

        print(
            "Adaptive hidden records recovered: "
            f"{result['adaptive_hidden_recovered']}"
        )

        print(
            "Adaptive additional evidence acquired: "
            f"{result['adaptive_additional_evidence']}"
        )

    print("\nResults saved:")
    print("results/five_baseline_trials.csv")
    print("results/five_baseline_summary.json")


if __name__ == "__main__":
    run_experiment()
