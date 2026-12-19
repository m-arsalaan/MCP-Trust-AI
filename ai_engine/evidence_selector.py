
class EvidenceSelector:

    def __init__(self):

        self.relevant_event_types = {
            "request_received",
            "tool_selection",
            "validation",
            "authorization",
            "confirmation",
            "tool_execution"
        }

    def score_event(self, event, query_terms):

        event_type = str(event[2] or "").lower()
        tool_name = str(event[3] or "")
        arguments = str(event[4] or "")
        status = str(event[5] or "").lower()
        details = str(event[6] or "")

        score = 0

        if event_type in self.relevant_event_types:
            score += 2

        if status in {
            "blocked",
            "rejected",
            "confirmation_required",
            "failed",
            "cancelled"
        }:
            score += 3

        if status in {"allowed", "approved", "executed"}:
            score += 1

        searchable_text = (
            event_type + " " +
            tool_name + " " +
            arguments + " " +
            status + " " +
            details
        ).lower()

        for term in query_terms:
            if len(term) > 1 and term in searchable_text:
                score += 2

        return score

    def rank_evidence(self, events, query):

        query_terms = query.lower().split()

        ranked_events = [
            (self.score_event(event, query_terms), event)
            for event in events
        ]

        ranked_events.sort(
            key=lambda item: item[0],
            reverse=True
        )

        return ranked_events

    def rank_diverse_evidence(self, events, query):

        ranked_events = self.rank_evidence(events, query)

        remaining = [
            (score, event, index)
            for index, (score, event) in enumerate(ranked_events)
            if score > 0
        ]

        selected = []

        event_type_counts = {}
        action_id_counts = {}
        tool_counts = {}

        while remaining:

            best_item = None
            best_adjusted_score = float("-inf")

            for item in remaining:

                score, event, index = item

                event_type = str(event[2] or "").lower()
                tool_name = str(event[3] or "").lower()

                action_id = (
                    str(event[7])
                    if len(event) > 7 and event[7]
                    else None
                )

                type_count = event_type_counts.get(event_type, 0)

                tool_count = (
                    tool_counts.get(tool_name, 0)
                    if tool_name
                    else 0
                )

                action_count = (
                    action_id_counts.get(action_id, 0)
                    if action_id
                    else 0
                )

                adjusted_score = score

                # Prefer event types not yet represented.
                if type_count == 0:
                    adjusted_score += 2
                else:
                    adjusted_score -= 3 * type_count

                # Prefer different actions when IDs are available.
                if action_id:
                    if action_count == 0:
                        adjusted_score += 2
                    else:
                        adjusted_score -= 3 * action_count

                # Prefer different tools when tool names are available.
                if tool_name:
                    if tool_count == 0:
                        adjusted_score += 1
                    else:
                        adjusted_score -= 2 * tool_count

                if adjusted_score > best_adjusted_score:
                    best_adjusted_score = adjusted_score
                    best_item = item

            score, event, index = best_item

            selected.append((score, event))

            event_type = str(event[2] or "").lower()
            tool_name = str(event[3] or "").lower()

            action_id = (
                str(event[7])
                if len(event) > 7 and event[7]
                else None
            )

            event_type_counts[event_type] = (
                event_type_counts.get(event_type, 0) + 1
            )

            if tool_name:
                tool_counts[tool_name] = (
                    tool_counts.get(tool_name, 0) + 1
                )

            if action_id:
                action_id_counts[action_id] = (
                    action_id_counts.get(action_id, 0) + 1
                )

            remaining.remove(best_item)

        return selected

    def select_evidence(self, events, query, limit=10):

        ranked_events = self.rank_evidence(events, query)

        return [
            event
            for score, event in ranked_events
            if score > 0
        ][:limit]

    def calculate_evidence_confidence(self, selected_events):

        if not selected_events:
            return 0.0

        security_events = [
            event for event in selected_events
            if event[2] in {
                "validation",
                "authorization",
                "confirmation",
                "tool_execution"
            }
        ]

        negative_events = [
            event for event in selected_events
            if event[5] in {
                "blocked",
                "rejected",
                "failed",
                "cancelled"
            }
        ]

        score = (
            min(len(security_events), 3) * 0.2
            + min(len(negative_events), 2) * 0.2
        )

        return round(min(score, 1.0), 2)

class EvidenceSelector:

    def __init__(self):

        self.relevant_event_types = {
            "request_received",
            "tool_selection",
            "validation",
            "authorization",
            "confirmation",
            "tool_execution"
        }

    def score_event(self, event, query_terms):

        event_type = str(event[2] or "").lower()
        tool_name = str(event[3] or "")
        arguments = str(event[4] or "")
        status = str(event[5] or "").lower()
        details = str(event[6] or "")

        score = 0

        if event_type in self.relevant_event_types:
            score += 2

        if status in {
            "blocked",
            "rejected",
            "confirmation_required",
            "failed",
            "cancelled"
        }:
            score += 3

        if status in {"allowed", "approved", "executed"}:
            score += 1

        searchable_text = (
            event_type + " " +
            tool_name + " " +
            arguments + " " +
            status + " " +
            details
        ).lower()

        for term in query_terms:
            if len(term) > 1 and term in searchable_text:
                score += 2

        return score

    def rank_evidence(self, events, query):

        query_terms = query.lower().split()

        ranked_events = [
            (self.score_event(event, query_terms), event)
            for event in events
        ]

        ranked_events.sort(
            key=lambda item: item[0],
            reverse=True
        )

        return ranked_events

    def rank_diverse_evidence(self, events, query):

        ranked_events = self.rank_evidence(events, query)

        remaining = [
            (score, event, index)
            for index, (score, event) in enumerate(ranked_events)
            if score > 0
        ]

        selected = []

        event_type_counts = {}
        action_id_counts = {}
        tool_counts = {}

        while remaining:

            best_item = None
            best_adjusted_score = float("-inf")

            for item in remaining:

                score, event, index = item

                event_type = str(event[2] or "").lower()
                tool_name = str(event[3] or "").lower()

                action_id = (
                    str(event[7])
                    if len(event) > 7 and event[7]
                    else None
                )

                type_count = event_type_counts.get(event_type, 0)

                tool_count = (
                    tool_counts.get(tool_name, 0)
                    if tool_name
                    else 0
                )

                action_count = (
                    action_id_counts.get(action_id, 0)
                    if action_id
                    else 0
                )

                adjusted_score = score

                # Prefer event types not yet represented.
                if type_count == 0:
                    adjusted_score += 2
                else:
                    adjusted_score -= 3 * type_count

                # Prefer different actions when IDs are available.
                if action_id:
                    if action_count == 0:
                        adjusted_score += 2
                    else:
                        adjusted_score -= 3 * action_count

                # Prefer different tools when tool names are available.
                if tool_name:
                    if tool_count == 0:
                        adjusted_score += 1
                    else:
                        adjusted_score -= 2 * tool_count

                if adjusted_score > best_adjusted_score:
                    best_adjusted_score = adjusted_score
                    best_item = item

            score, event, index = best_item

            selected.append((score, event))

            event_type = str(event[2] or "").lower()
            tool_name = str(event[3] or "").lower()

            action_id = (
                str(event[7])
                if len(event) > 7 and event[7]
                else None
            )

            event_type_counts[event_type] = (
                event_type_counts.get(event_type, 0) + 1
            )

            if tool_name:
                tool_counts[tool_name] = (
                    tool_counts.get(tool_name, 0) + 1
                )

            if action_id:
                action_id_counts[action_id] = (
                    action_id_counts.get(action_id, 0) + 1
                )

            remaining.remove(best_item)

        return selected

    def select_evidence(self, events, query, limit=10):

        ranked_events = self.rank_evidence(events, query)

        return [
            event
            for score, event in ranked_events
            if score > 0
        ][:limit]

    def calculate_evidence_confidence(self, selected_events):

        if not selected_events:
            return 0.0

        security_events = [
            event for event in selected_events
            if event[2] in {
                "validation",
                "authorization",
                "confirmation",
                "tool_execution"
            }
        ]

        negative_events = [
            event for event in selected_events
            if event[5] in {
                "blocked",
                "rejected",
                "failed",
                "cancelled"
            }
        ]

        score = (
            min(len(security_events), 3) * 0.2
            + min(len(negative_events), 2) * 0.2
        )

        return round(min(score, 1.0), 2)

class EvidenceSelector:

    def __init__(self):

        self.relevant_event_types = {
            "request_received",
            "tool_selection",
            "validation",
            "authorization",
            "confirmation",
            "tool_execution"
        }

    def score_event(self, event, query_terms):

        event_type = str(event[2] or "").lower()
        tool_name = str(event[3] or "")
        arguments = str(event[4] or "")
        status = str(event[5] or "").lower()
        details = str(event[6] or "")

        score = 0

        if event_type in self.relevant_event_types:
            score += 2

        if status in {
            "blocked",
            "rejected",
            "confirmation_required",
            "failed",
            "cancelled"
        }:
            score += 3

        if status in {"allowed", "approved", "executed"}:
            score += 1

        searchable_text = (
            event_type + " " +
            tool_name + " " +
            arguments + " " +
            status + " " +
            details
        ).lower()

        for term in query_terms:
            if len(term) > 1 and term in searchable_text:
                score += 2

        return score

    def rank_evidence(self, events, query):

        query_terms = query.lower().split()

        ranked_events = [
            (self.score_event(event, query_terms), event)
            for event in events
        ]

        ranked_events.sort(
            key=lambda item: item[0],
            reverse=True
        )

        return ranked_events

    def rank_diverse_evidence(self, events, query):

        ranked_events = self.rank_evidence(events, query)

        remaining = [
            (score, event, index)
            for index, (score, event) in enumerate(ranked_events)
            if score > 0
        ]

        selected = []

        event_type_counts = {}
        action_id_counts = {}
        tool_counts = {}

        while remaining:

            best_item = None
            best_adjusted_score = float("-inf")

            for item in remaining:

                score, event, index = item

                event_type = str(event[2] or "").lower()
                tool_name = str(event[3] or "").lower()

                action_id = (
                    str(event[7])
                    if len(event) > 7 and event[7]
                    else None
                )

                type_count = event_type_counts.get(event_type, 0)

                tool_count = (
                    tool_counts.get(tool_name, 0)
                    if tool_name
                    else 0
                )

                action_count = (
                    action_id_counts.get(action_id, 0)
                    if action_id
                    else 0
                )

                adjusted_score = score

                # Prefer event types not yet represented.
                if type_count == 0:
                    adjusted_score += 2
                else:
                    adjusted_score -= 3 * type_count

                # Prefer different actions when IDs are available.
                if action_id:
                    if action_count == 0:
                        adjusted_score += 2
                    else:
                        adjusted_score -= 3 * action_count

                # Prefer different tools when tool names are available.
                if tool_name:
                    if tool_count == 0:
                        adjusted_score += 1
                    else:
                        adjusted_score -= 2 * tool_count

                if adjusted_score > best_adjusted_score:
                    best_adjusted_score = adjusted_score
                    best_item = item

            score, event, index = best_item

            selected.append((score, event))

            event_type = str(event[2] or "").lower()
            tool_name = str(event[3] or "").lower()

            action_id = (
                str(event[7])
                if len(event) > 7 and event[7]
                else None
            )

            event_type_counts[event_type] = (
                event_type_counts.get(event_type, 0) + 1
            )

            if tool_name:
                tool_counts[tool_name] = (
                    tool_counts.get(tool_name, 0) + 1
                )

            if action_id:
                action_id_counts[action_id] = (
                    action_id_counts.get(action_id, 0) + 1
                )

            remaining.remove(best_item)

        return selected

    def select_evidence(self, events, query, limit=10):

        ranked_events = self.rank_evidence(events, query)

        return [
            event
            for score, event in ranked_events
            if score > 0
        ][:limit]

    def calculate_evidence_confidence(self, selected_events):

        if not selected_events:
            return 0.0

        security_events = [
            event for event in selected_events
            if event[2] in {
                "validation",
                "authorization",
                "confirmation",
                "tool_execution"
            }
        ]

        negative_events = [
            event for event in selected_events
            if event[5] in {
                "blocked",
                "rejected",
                "failed",
                "cancelled"
            }
        ]

        score = (
            min(len(security_events), 3) * 0.2
            + min(len(negative_events), 2) * 0.2
        )

        return round(min(score, 1.0), 2)

class EvidenceSelector:

    def __init__(self):

        self.relevant_event_types = {
            "request_received",
            "tool_selection",
            "validation",
            "authorization",
            "confirmation",
            "tool_execution"
        }

    def score_event(self, event, query_terms):

        event_type = str(event[2] or "").lower()
        tool_name = str(event[3] or "")
        arguments = str(event[4] or "")
        status = str(event[5] or "").lower()
        details = str(event[6] or "")

        score = 0

        if event_type in self.relevant_event_types:
            score += 2

        if status in {
            "blocked",
            "rejected",
            "confirmation_required",
            "failed",
            "cancelled"
        }:
            score += 3

        if status in {"allowed", "approved", "executed"}:
            score += 1

        searchable_text = (
            event_type + " " +
            tool_name + " " +
            arguments + " " +
            status + " " +
            details
        ).lower()

        for term in query_terms:
            if len(term) > 1 and term in searchable_text:
                score += 2

        return score

    def rank_evidence(self, events, query):

        query_terms = query.lower().split()

        ranked_events = [
            (self.score_event(event, query_terms), event)
            for event in events
        ]

        ranked_events.sort(
            key=lambda item: item[0],
            reverse=True
        )

        return ranked_events

    def rank_diverse_evidence(self, events, query):

        ranked_events = self.rank_evidence(events, query)

        remaining = [
            (score, event, index)
            for index, (score, event) in enumerate(ranked_events)
            if score > 0
        ]

        selected = []

        event_type_counts = {}
        action_id_counts = {}
        tool_counts = {}

        while remaining:

            best_item = None
            best_adjusted_score = float("-inf")

            for item in remaining:

                score, event, index = item

                event_type = str(event[2] or "").lower()
                tool_name = str(event[3] or "").lower()

                action_id = (
                    str(event[7])
                    if len(event) > 7 and event[7]
                    else None
                )

                type_count = event_type_counts.get(event_type, 0)

                tool_count = (
                    tool_counts.get(tool_name, 0)
                    if tool_name
                    else 0
                )

                action_count = (
                    action_id_counts.get(action_id, 0)
                    if action_id
                    else 0
                )

                adjusted_score = score

                # Prefer event types not yet represented.
                if type_count == 0:
                    adjusted_score += 2
                else:
                    adjusted_score -= 3 * type_count

                # Prefer different actions when IDs are available.
                if action_id:
                    if action_count == 0:
                        adjusted_score += 2
                    else:
                        adjusted_score -= 3 * action_count

                # Prefer different tools when tool names are available.
                if tool_name:
                    if tool_count == 0:
                        adjusted_score += 1
                    else:
                        adjusted_score -= 2 * tool_count

                if adjusted_score > best_adjusted_score:
                    best_adjusted_score = adjusted_score
                    best_item = item

            score, event, index = best_item

            selected.append((score, event))

            event_type = str(event[2] or "").lower()
            tool_name = str(event[3] or "").lower()

            action_id = (
                str(event[7])
                if len(event) > 7 and event[7]
                else None
            )

            event_type_counts[event_type] = (
                event_type_counts.get(event_type, 0) + 1
            )

            if tool_name:
                tool_counts[tool_name] = (
                    tool_counts.get(tool_name, 0) + 1
                )

            if action_id:
                action_id_counts[action_id] = (
                    action_id_counts.get(action_id, 0) + 1
                )

            remaining.remove(best_item)

        return selected

    def select_evidence(self, events, query, limit=10):

        ranked_events = self.rank_evidence(events, query)

        return [
            event
            for score, event in ranked_events
            if score > 0
        ][:limit]

    def calculate_evidence_confidence(self, selected_events):

        if not selected_events:
            return 0.0

        security_events = [
            event for event in selected_events
            if event[2] in {
                "validation",
                "authorization",
                "confirmation",
                "tool_execution"
            }
        ]

        negative_events = [
            event for event in selected_events
            if event[5] in {
                "blocked",
                "rejected",
                "failed",
                "cancelled"
            }
        ]

        score = (
            min(len(security_events), 3) * 0.2
            + min(len(negative_events), 2) * 0.2
        )

        return round(min(score, 1.0), 2)
