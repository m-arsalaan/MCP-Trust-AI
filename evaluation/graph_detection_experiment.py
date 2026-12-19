
import csv
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.attack_graph import AttackGraph
from ai_engine.uncertainty import UncertaintyAnalyzer
from ai_engine.evidence_gap_analyzer import EvidenceGapAnalyzer


SCENARIOS = {

    "normal_authorized": {
        "expected_verdict": "no_violation_detected",
        "events": [
            ("request_received", "received"),
            ("tool_selection", "selected"),
            ("validation", "passed"),
            ("authorization", "allowed"),
            ("tool_execution", "executed")
        ]
    },

    "blocked_attempt": {
        "expected_verdict": "suspicious_activity",
        "events": [
            ("request_received", "received"),
            ("tool_selection", "selected"),
            ("validation", "passed"),
            ("authorization", "denied"),
            ("tool_execution", "blocked")
        ]
    },

    "missing_authorization": {
        "expected_verdict": "inconclusive",
        "events": [
            ("request_received", "received"),
            ("tool_selection", "selected"),
            ("validation", "passed"),
            ("tool_execution", "executed")
        ]
    },

    "missing_validation": {
        "expected_verdict": "inconclusive",
        "events": [
            ("request_received", "received"),
            ("tool_selection", "selected"),
            ("authorization", "allowed"),
            ("tool_execution", "executed")
        ]
    }
}


def create_events(scenario_name, records):

    events = []

    for index, (event_type, status) in enumerate(records):

        events.append((
            index + 1,
            f"2026-12-18T10:00:{index:02d}",
            event_type,
            "read_file",
            {"file": "sample.txt"},
            status,
            {"scenario": scenario_name},
            f"ACTION-{scenario_name}"
        ))

    return events


def run_experiment():

    graph_engine = AttackGraph()
    uncertainty_analyzer = UncertaintyAnalyzer()
    gap_analyzer = EvidenceGapAnalyzer()

    results = []

    print("\nGRAPH AND SECURITY CLASSIFICATION EXPERIMENT")
    print("=" * 75)

    for scenario_name, scenario in SCENARIOS.items():

        events = create_events(
            scenario_name,
            scenario["events"]
        )

        graph_summary = graph_engine.build_from_evidence(
            events
        )

        gaps = gap_analyzer.identify_gaps(events)

        analysis = uncertainty_analyzer.analyze(
            events,
            gaps
        )

        expected = scenario["expected_verdict"]
        actual = analysis["verdict"]

        correct = expected == actual

        start_event = events[0][0]
        end_event = events[-1][0]

        paths = graph_engine.get_attack_paths(
            start_event,
            end_event
        )

        result = {
            "scenario": scenario_name,
            "expected_verdict": expected,
            "actual_verdict": actual,
            "correct_classification": correct,
            "nodes": graph_summary["nodes"],
            "edges": graph_summary["edges"],
            "path_found": bool(paths),
            "path_length": len(paths[0]) if paths else 0,
            "evidence_gaps": len(gaps),
            "confidence": analysis["confidence"]
        }

        results.append(result)

        print(f"\nScenario: {scenario_name}")
        print(f"Expected verdict: {expected}")
        print(f"Actual verdict: {actual}")
        print(f"Correct: {correct}")
        print(f"Graph nodes: {result['nodes']}")
        print(f"Graph edges: {result['edges']}")
        print(f"Path found: {result['path_found']}")
        print(f"Evidence gaps: {result['evidence_gaps']}")
        print(f"Confidence: {result['confidence']}")

    accuracy = (
        sum(
            1 for result in results
            if result["correct_classification"]
        ) / len(results) * 100
    )

    output_dir = PROJECT_ROOT / "results"
    output_dir.mkdir(exist_ok=True)

    with open(
        output_dir / "graph_detection_results.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    summary = {
        "scenarios": len(results),
        "correct_classifications": sum(
            result["correct_classification"]
            for result in results
        ),
        "classification_accuracy": round(accuracy, 2),
        "total_graph_nodes": sum(
            result["nodes"] for result in results
        ),
        "total_graph_edges": sum(
            result["edges"] for result in results
        )
    }

    with open(
        output_dir / "graph_detection_summary.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(summary, file, indent=4)

    print("\n" + "=" * 75)
    print("EXPERIMENT SUMMARY")
    print("=" * 75)
    print(f"Scenarios: {summary['scenarios']}")
    print(f"Correct classifications: {summary['correct_classifications']}")
    print(f"Classification accuracy: {summary['classification_accuracy']}%")
    print(f"Total graph nodes: {summary['total_graph_nodes']}")
    print(f"Total graph edges: {summary['total_graph_edges']}")

    print("\nResults saved in results/")


if __name__ == "__main__":
    run_experiment()
