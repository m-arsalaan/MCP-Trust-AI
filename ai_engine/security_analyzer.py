
from ai_engine.attack_graph import AttackGraph
from ai_engine.evidence_selector import EvidenceSelector
from ai_engine.uncertainty import UncertaintyAnalyzer
from ai_engine.evidence_gap_analyzer import EvidenceGapAnalyzer


class SecurityAnalyzer:

    def __init__(self, evidence_store=None, confirmation_policy=None):

        self.graph = AttackGraph()
        self.selector = EvidenceSelector()
        self.uncertainty = UncertaintyAnalyzer()
        self.gap_analyzer = EvidenceGapAnalyzer()

        self.evidence_store = evidence_store
        self.confirmation_policy = confirmation_policy

    def get_action_id(self, event):

        return event[7] if len(event) > 7 else None

    def get_event_key(self, event):

        if isinstance(event[0], int):
            return ("id", event[0])

        return ("event", repr(event))

    def acquire_action_evidence(self, action_id, all_events):

        acquired = [
            event for event in all_events
            if self.get_action_id(event) == action_id
        ]

        if self.evidence_store is not None:
            acquired.extend(
                self.evidence_store.get_events_by_action_id(action_id)
            )

        unique_events = {}

        for event in acquired:
            unique_events[self.get_event_key(event)] = event

        return list(unique_events.values())

    def analyze(self, events, query, evidence_limit=10):

        evidence_limit = max(1, evidence_limit)

        unique_events = {
            self.get_event_key(event): event
            for event in events
        }

        all_events = list(unique_events.values())

        ranked_events = self.selector.rank_investigation_evidence(
            all_events,
            query
        )

        relevant_events = [
            event for score, event in ranked_events
            if score > 0
        ]

        initial_limit = max(1, evidence_limit // 2)

        selected_events = relevant_events[:initial_limit]

        selected_keys = {
            self.get_event_key(event)
            for event in selected_events
        }

        acquisition_log = []
        acquired_count = 0
        requested_action_ids = set()

        for round_number in range(1, 4):

            remaining_budget = evidence_limit - len(selected_events)

            if remaining_budget <= 0:
                break

            gaps = self.gap_analyzer.identify_gaps(
                selected_events,
                self.confirmation_policy
            )

            gap_action_ids = [
                gap["action_id"]
                for gap in gaps
                if gap.get("action_id")
            ]

            incomplete_action_ids = (
                self.gap_analyzer.identify_acquisition_candidates(
                    selected_events
                )
            )

            action_ids = list(dict.fromkeys(
                gap_action_ids + incomplete_action_ids
            ))

            if not action_ids:
                break

            new_events = []
            candidate_keys = set()
            round_action_ids = []

            for action_id in action_ids:

                if action_id in requested_action_ids:
                    continue

                requested_action_ids.add(action_id)
                round_action_ids.append(action_id)

                recovered = self.acquire_action_evidence(
                    action_id,
                    all_events
                )

                for event in recovered:

                    key = self.get_event_key(event)

                    if key not in selected_keys and key not in candidate_keys:
                        new_events.append(event)
                        candidate_keys.add(key)

            if not new_events:
                break

            ranked_new = self.selector.rank_investigation_evidence(
                new_events,
                query
            )

            ordered_new = [
                event for score, event in ranked_new
            ]

            ranked_keys = {
                self.get_event_key(event)
                for event in ordered_new
            }

            unranked_new = [
                event for event in new_events
                if self.get_event_key(event) not in ranked_keys
            ]

            ordered_new.extend(unranked_new)

            added = ordered_new[:remaining_budget]

            if not added:
                break

            selected_events.extend(added)

            for event in added:
                selected_keys.add(self.get_event_key(event))

            acquired_count += len(added)

            acquisition_log.append({
                "round": round_number,
                "action_ids": round_action_ids,
                "events_acquired": len(added)
            })

        remaining_budget = evidence_limit - len(selected_events)

        if remaining_budget > 0:

            for score, event in ranked_events:

                if score <= 0:
                    continue

                key = self.get_event_key(event)

                if key in selected_keys:
                    continue

                selected_events.append(event)
                selected_keys.add(key)

                remaining_budget -= 1

                if remaining_budget == 0:
                    break

        final_gaps = self.gap_analyzer.identify_gaps(
            selected_events,
            self.confirmation_policy
        )

        confidence = self.selector.calculate_evidence_confidence(
            selected_events
        )

        graph_summary = self.graph.build_from_evidence(
            selected_events
        )

        analysis = self.uncertainty.analyze(
            selected_events,
            final_gaps
        )

        return {
            "verdict": analysis["verdict"],
            "confidence": analysis["confidence"],
            "evidence_strength": confidence,
            "reason": analysis["reason"],
            "selected_evidence_count": len(selected_events),
            "graph": graph_summary,
            "selected_events": selected_events,
            "evidence_gaps": final_gaps,
            "acquired_evidence_count": acquired_count,
            "acquisition_rounds": acquisition_log
        }
