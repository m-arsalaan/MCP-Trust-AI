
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

        # Sort events by their database event ID.
        # Evidence ranking order is not necessarily chronological.
        ordered_events = sorted(
            events,
            key=lambda event: event[0]
        )

        for event in ordered_events:

            event_id = event[0]
            timestamp = event[1] if len(event) > 1 else None
            event_type = event[2]
            tool_name = event[3]
            arguments = event[4]
            status = event[5]
            event_details = event[6]

            action_id = (
                event[7]
                if len(event) > 7 and event[7]
                else None
            )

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

            # Events without action IDs cannot be reliably correlated.
            if action_id is None:
                continue

            if action_id not in action_events:
                action_events[action_id] = []

            action_events[action_id].append(event_id)

        # Build relationships only within the same action.
        for action_id, event_ids in action_events.items():

            for index in range(1, len(event_ids)):

                previous_id = event_ids[index - 1]
                current_id = event_ids[index]

                previous_node = self.graph.nodes[previous_id]
                current_node = self.graph.nodes[current_id]

                previous_type = previous_node["event_type"]
                current_type = current_node["event_type"]

                previous_tool = (
                    previous_node["details"]["tool_name"]
                )

                current_tool = (
                    current_node["details"]["tool_name"]
                )

                self.add_relationship(
                    previous_id,
                    current_id,
                    "followed_by"
                )

                # Same-tool association is now restricted
                # to events belonging to the same action.
                if previous_tool and previous_tool == current_tool:

                    self.add_relationship(
                        previous_id,
                        current_id,
                        "same_tool_activity"
                    )

                # Authorization relationship requires
                # the same action and the same tool.
                if (
                    previous_type == "tool_selection"
                    and current_type == "authorization"
                    and previous_tool
                    and previous_tool == current_tool
                ):

                    self.add_relationship(
                        previous_id,
                        current_id,
                        "requires_authorization"
                    )

        return self.get_graph_summary()


    def get_attack_paths(self, start_event, end_event):

        if start_event not in self.graph or end_event not in self.graph:
            return []

        # Convert to a simple directed graph for path discovery.
        # This removes duplicate paths caused by parallel relationships.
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
