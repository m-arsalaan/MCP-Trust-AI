
class UncertaintyAnalyzer:

    def analyze(self, selected_events, evidence_gaps=None):

        if not selected_events:
            return {
                "verdict": "inconclusive",
                "confidence": 0.0,
                "reason": "No relevant evidence is available for analysis."
            }

        statuses = [
            str(event[5] or "").lower()
            for event in selected_events
        ]

        event_types = [
            str(event[2] or "").lower()
            for event in selected_events
        ]

        blocked = statuses.count("blocked")
        rejected = statuses.count("rejected")
        executed = statuses.count("executed")

        authorized = any(
            str(event[5] or "").lower() in ("allowed", "approved")
            for event in selected_events
            if str(event[2] or "").lower() == "authorization"
        )

        if blocked or rejected:

            confidence = min(
                0.50 + (blocked + rejected) * 0.15,
                0.95
            )

            return {
                "verdict": "suspicious_activity",
                "confidence": round(confidence, 2),
                "reason": (
                    f"Potentially suspicious activity detected: "
                    f"{blocked} blocked and {rejected} rejected action(s). "
                    "These events indicate attempted or prevented actions, "
                    "not necessarily successful security violations."
                )
            }

        if evidence_gaps:

            return {
                "verdict": "inconclusive",
                "confidence": 0.40,
                "reason": (
                    f"{len(evidence_gaps)} evidence gap(s) were identified. "
                    "The available records are insufficient to establish "
                    "whether the execution followed the required security process."
                )
            }

        if executed and not authorized:

            return {
                "verdict": "inconclusive",
                "confidence": 0.40,
                "reason": (
                    "Tool execution evidence exists, but corresponding "
                    "authorization evidence is missing."
                )
            }

        if executed and authorized:

            return {
                "verdict": "no_violation_detected",
                "confidence": 0.60,
                "reason": (
                    "Authorized execution evidence was found, and no "
                    "evidence gaps or blocked or rejected actions were identified. "
                    "This does not establish that the entire investigation "
                    "is free of security violations."
                )
            }

        return {
            "verdict": "inconclusive",
            "confidence": 0.30,
            "reason": (
                "The selected evidence is insufficient to establish "
                "whether a security violation occurred."
            )
        }
