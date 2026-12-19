
class EvidenceGapAnalyzer:

    def identify_gaps(self, events, confirmation_policy=None):

        gaps = []
        action_groups = {}

        for event in events:

            event_type = str(event[2] or "").lower()
            status = str(event[5] or "").lower()
            tool_name = event[3]

            if event_type != "tool_execution" or status != "executed":
                continue

            action_id = event[7] if len(event) > 7 else None

            if not action_id:

                gaps.append({
                    "action_id": None,
                    "tool": tool_name,
                    "missing_evidence": "action_correlation",
                    "reason": (
                        "Execution has no action ID for "
                        "reliable evidence correlation."
                    )
                })

                continue

            key = (action_id, tool_name)

            action_groups.setdefault(key, []).append(event)

        for (action_id, tool_name), executions in action_groups.items():

            related_events = [
                event for event in events
                if (
                    len(event) > 7
                    and event[7] == action_id
                    and event[3] == tool_name
                )
            ]

            validations = [
                event for event in related_events
                if (
                    str(event[2] or "").lower() == "validation"
                    and str(event[5] or "").lower() == "passed"
                )
            ]

            authorizations = [
                event for event in related_events
                if (
                    str(event[2] or "").lower() == "authorization"
                    and str(event[5] or "").lower() == "allowed"
                )
            ]

            if not validations:

                gaps.append({
                    "action_id": action_id,
                    "tool": tool_name,
                    "missing_evidence": "validation",
                    "reason": (
                        "Execution exists without successful "
                        "validation evidence for the same action and tool."
                    )
                })

            if not authorizations:

                gaps.append({
                    "action_id": action_id,
                    "tool": tool_name,
                    "missing_evidence": "authorization",
                    "reason": (
                        "Execution exists without allowed authorization "
                        "evidence for the same action and tool."
                    )
                })

            requires_confirmation = (
                confirmation_policy(tool_name)
                if confirmation_policy and tool_name
                else False
            )

            if requires_confirmation:

                confirmations = [
                    event for event in related_events
                    if (
                        str(event[2] or "").lower() == "confirmation"
                        and str(event[5] or "").lower() == "approved"
                    )
                ]

                if not confirmations:

                    gaps.append({
                        "action_id": action_id,
                        "tool": tool_name,
                        "missing_evidence": "confirmation",
                        "reason": (
                            "Execution exists without approved "
                            "confirmation evidence for the same "
                            "action and tool."
                        )
                    })

        return gaps

    def identify_acquisition_candidates(self, events):
        action_groups = {}

        for event in events:
            action_id = event[7] if len(event) > 7 else None
            if not action_id:
                continue

            event_type = str(event[2] or "").lower()
            action_groups.setdefault(action_id, set()).add(event_type)

        required_stages = {
            "request_received",
            "tool_selection",
            "validation",
            "authorization"
        }

        return [
            action_id
            for action_id, event_types in action_groups.items()
            if not required_stages.issubset(event_types)
        ]
