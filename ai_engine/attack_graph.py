import networkx as nx


class AttackGraph:
    def __init__(self):
        self.graph = nx.MultiDiGraph()

    def add_event(self, event_id, event_type, details=None):
        self.graph.add_node(
            event_id,
            event_type=event_type,
            details=details or {}
        )

    def add_relationship(self, source, target, relationship):
        if source not in self.graph or target not in self.graph:
            raise ValueError("Both events must exist before linking")

        self.graph.add_edge(
            source,
            target,
            relationship=relationship
        )

    def build_from_evidence(self, events):
        self.graph.clear()
        action_events = {}

        ordered_events = sorted(events, key=lambda event: event[0])

        for event in ordered_events:
            event_id = event[0]
            timestamp = event[1] if len(event) > 1 else None
            event_type = event[2]
            tool_name = event[3]
            arguments = event[4]
            status = event[5]
            event_details = event[6]
            action_id = event[7] if len(event) > 7 and event[7] else None

            self.add_event(
                event_id,
                event_type,
                {
                    "timestamp": timestamp,
                    "tool_name": tool_name,
                    "arguments": arguments,
                    "status": status,
                    "details": event_details,
                    "action_id": action_id
                }
            )

            if action_id is not None:
                action_events.setdefault(action_id, []).append(event_id)

        terminal_states = {
            ("authorization", "blocked"),
            ("validation", "rejected"),
            ("confirmation", "cancelled"),
            ("tool_selection", "invalid"),
            ("tool_selection", "rejected"),
            ("tool_selection", "no_suitable_tool")
        }

        for action_id, event_ids in action_events.items():
            active_events = []
            authorization_allowed = False
            authorized_tool = None
            confirmation_required = False
            confirmation_approved = False
            lifecycle_ended = False

            for event_id in event_ids:
                if lifecycle_ended:
                    break

                node = self.graph.nodes[event_id]
                event_type = node["event_type"]
                details = node["details"]
                status = details["status"]
                current_tool = details["tool_name"]

                if event_type == "tool_execution":
                    valid_execution = (
                        status in ("executed", "failed")
                        and authorization_allowed
                        and current_tool == authorized_tool
                        and (
                            not confirmation_required
                            or confirmation_approved
                        )
                    )

                    if not valid_execution:
                        lifecycle_ended = True
                        continue

                if active_events:
                    previous_id = active_events[-1]
                    previous_node = self.graph.nodes[previous_id]
                    previous_details = previous_node["details"]

                    self.add_relationship(
                        previous_id,
                        event_id,
                        "followed_by"
                    )

                    previous_tool = previous_details["tool_name"]

                    if previous_tool and previous_tool == current_tool:
                        self.add_relationship(
                            previous_id,
                            event_id,
                            "same_tool_activity"
                        )

                active_events.append(event_id)

                if event_type == "authorization" and status == "allowed":
                    authorization_allowed = True
                    authorized_tool = current_tool

                if event_type == "confirmation":
                    if status == "confirmation_required":
                        confirmation_required = True
                    elif status == "approved" and confirmation_required:
                        confirmation_approved = True

                if event_type == "tool_execution":
                    lifecycle_ended = True

                if (event_type, status) in terminal_states:
                    break

            for index, source_id in enumerate(active_events):
                source_node = self.graph.nodes[source_id]
                source_type = source_node["event_type"]
                source_details = source_node["details"]
                source_tool = source_details["tool_name"]
                source_status = source_details["status"]

                for target_id in active_events[index + 1:]:
                    target_node = self.graph.nodes[target_id]
                    target_type = target_node["event_type"]
                    target_details = target_node["details"]
                    target_tool = target_details["tool_name"]
                    target_status = target_details["status"]

                    same_tool = (
                        source_tool is not None
                        and source_tool == target_tool
                    )

                    if source_type == "request_received" and target_type == "tool_selection":
                        self.add_relationship(
                            source_id,
                            target_id,
                            "provides_request_context"
                        )

                    if (
                        source_type == "tool_selection"
                        and target_type == "validation"
                        and same_tool
                    ):
                        self.add_relationship(
                            source_id,
                            target_id,
                            "validated_by"
                        )

                    if (
                        source_type == "tool_selection"
                        and target_type == "authorization"
                        and same_tool
                    ):
                        self.add_relationship(
                            source_id,
                            target_id,
                            "requires_authorization"
                        )

                    if (
                        source_type == "validation"
                        and source_status == "passed"
                        and target_type == "authorization"
                        and target_status == "allowed"
                        and same_tool
                    ):
                        self.add_relationship(
                            source_id,
                            target_id,
                            "validated_before_authorization"
                        )

                    if (
                        source_type == "authorization"
                        and source_status == "allowed"
                        and target_type == "tool_execution"
                        and target_status in ("executed", "failed")
                        and same_tool
                        and not any(
                            self.graph.nodes[middle_id]["event_type"] == "confirmation"
                            and self.graph.nodes[middle_id]["details"]["status"] == "confirmation_required"
                            for middle_id in active_events[
                                index + 1:active_events.index(target_id)
                            ]
                        )
                    ):
                        self.add_relationship(
                            source_id,
                            target_id,
                            "permits_execution"
                        )

                    if (
                        source_type == "confirmation"
                        and source_status == "approved"
                        and target_type == "tool_execution"
                        and target_status in ("executed", "failed")
                        and same_tool
                    ):
                        self.add_relationship(
                            source_id,
                            target_id,
                            "approved_for_execution"
                        )

        return self.get_graph_summary()

    def get_attack_paths(self, start_event, end_event):
        if start_event not in self.graph or end_event not in self.graph:
            return []

        simple_graph = nx.DiGraph(self.graph)

        return list(
            nx.all_simple_paths(
                simple_graph,
                start_event,
                end_event
            )
        )

    def get_related_events(self, event_id):
        if event_id not in self.graph:
            return []

        return list(self.graph.successors(event_id))

    def get_graph_summary(self):
        return {
            "nodes": self.graph.number_of_nodes(),
            "edges": self.graph.number_of_edges(),
            "events": list(self.graph.nodes(data=True)),
            "relationships": list(self.graph.edges(data=True))
        }
