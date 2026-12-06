"""Prerequisite graph validation for Academy curriculum sequencing.

Edges point from prerequisite concept to dependent concept. Kahn's algorithm is
O(V + E), deterministic, and rejects unknown nodes, self-edges and cycles.
"""
from __future__ import annotations
from collections import defaultdict, deque
from typing import Any


def validate_concept_graph(concepts: list[dict[str, Any]], dependencies: list[dict[str, str]]) -> dict[str, Any]:
    ids = {str(item.get("id", "")).strip() for item in concepts}
    ids.discard("")
    adjacency: dict[str, list[str]] = defaultdict(list)
    indegree = {item: 0 for item in ids}
    errors: list[str] = []
    seen: set[tuple[str, str]] = set()
    for edge in dependencies:
        source = str(edge.get("prerequisite", "")).strip()
        target = str(edge.get("dependent", "")).strip()
        if source not in ids or target not in ids:
            errors.append(f"Unknown prerequisite edge endpoint: {source!r} -> {target!r}")
            continue
        if source == target:
            errors.append(f"Concept cannot depend on itself: {source}")
            continue
        if (source, target) in seen:
            continue
        seen.add((source, target))
        adjacency[source].append(target)
        indegree[target] += 1
    queue = deque(sorted(key for key, degree in indegree.items() if degree == 0))
    order: list[str] = []
    while queue:
        current = queue.popleft()
        order.append(current)
        for dependent in sorted(adjacency[current]):
            indegree[dependent] -= 1
            if indegree[dependent] == 0:
                queue.append(dependent)
    cyclic = sorted(key for key, degree in indegree.items() if degree > 0)
    if cyclic:
        errors.append("Prerequisite cycle detected: " + ", ".join(cyclic))
    return {"valid": not errors, "topological_order": order if not errors else [],
            "errors": errors, "concept_count": len(ids), "dependency_count": len(seen)}


def prerequisite_status(concept_id: str, dependencies: list[dict[str, str]],
                        demonstrated_concepts: set[str]) -> dict[str, Any]:
    required = sorted({edge["prerequisite"] for edge in dependencies
                       if edge.get("dependent") == concept_id})
    missing = [item for item in required if item not in demonstrated_concepts]
    return {"concept_id": concept_id, "ready": not missing,
            "required": required, "missing": missing}
