"""Prerequisite graph validation for Academy curriculum sequencing.

Edges point from prerequisite concept to dependent concept. Kahn's algorithm is
O(V + E), deterministic, and rejects unknown nodes, self-edges and cycles.
"""
from __future__ import annotations
from collections import defaultdict, deque
import re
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



# Curated prerequisite hints. These rules are intentionally labelled inferred:
# a curriculum author must review them before they become a mastery gate.
_PREREQUISITE_RULES = (
    ("binary search", ("sorted array", "sorting", "ordered data")),
    ("rest api", ("http", "networking")),
    ("authentication", ("http", "rest api", "api fundamentals")),
    ("authorization", ("authentication",)),
    ("database index", ("sql", "query fundamentals", "relational")),
    ("transaction", ("sql", "relational", "database fundamentals")),
    ("backpropagation", ("forward propagation", "gradient", "derivative")),
    ("transformer", ("neural network", "attention", "tensor")),
    ("binder", ("process", "ipc", "operating system")),
    ("decompilation", ("assembly", "disassembly")),
    ("ci/cd", ("scripting", "git", "version control")),
    ("distributed system", ("networking", "system design")),
    ("kernel internals", ("c programming", "computer architecture", "operating system")),
    ("oauth", ("authentication", "http")),
    ("encryption", ("modular arithmetic", "number theory", "cryptography basics")),
    ("dynamic programming", ("recursion", "algorithm analysis")),
)


def derive_concept_dependencies(modules: list[str]) -> list[dict[str, str]]:
    """Infer only explicitly curated prerequisite relations present in the course.

    Returns rule-derived edges when matching prerequisite concepts exist. If no
    curated relation can be resolved, retain an explicitly provisional sequence.
    """
    concepts = []
    used: dict[str, int] = {}
    for index, title in enumerate(modules):
        base = re.sub(r"[^a-z0-9]+", "-", title.casefold()).strip("-") or f"concept-{index+1}"
        used[base] = used.get(base, 0) + 1
        concept_id = base if used[base] == 1 else f"{base}-{used[base]}"
        concepts.append({"id": concept_id, "title": title})
    edges: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for dependent in concepts:
        title = dependent["title"].casefold()
        for trigger, prerequisites in _PREREQUISITE_RULES:
            if trigger not in title:
                continue
            for prerequisite in concepts:
                if prerequisite["id"] == dependent["id"]:
                    continue
                if any(term in prerequisite["title"].casefold() for term in prerequisites):
                    pair = (prerequisite["id"], dependent["id"])
                    if pair not in seen:
                        seen.add(pair)
                        edges.append({"prerequisite": pair[0], "dependent": pair[1],
                                      "source": "curated-domain-prerequisite-rule", "confidence": "inferred"})
    if edges:
        return edges
    return [{"prerequisite": concepts[index-1]["id"], "dependent": concepts[index]["id"],
             "source": "catalogue-sequence-default", "confidence": "provisional"}
            for index in range(1, len(concepts))]



def build_course_graph(modules: list[str], entry_prerequisites: list[str]) -> dict[str, Any]:
    """Build a stable course DAG including explicit external entry requirements."""
    used: dict[str, int] = {}
    concepts: list[dict[str, Any]] = []
    for index, title in enumerate(modules):
        base = re.sub(r"[^a-z0-9]+", "-", title.casefold()).strip("-") or f"concept-{index+1}"
        used[base] = used.get(base, 0) + 1
        concepts.append({"id": base if used[base] == 1 else f"{base}-{used[base]}",
                         "title": title, "kind": "course_concept", "order": index})
    entry_nodes = []
    for index, title in enumerate(entry_prerequisites):
        base = re.sub(r"[^a-z0-9]+", "-", title.casefold()).strip("-") or f"entry-{index+1}"
        node_id = f"entry-{base}"
        if node_id not in {item["id"] for item in concepts}:
            entry_nodes.append({"id": node_id, "title": title, "kind": "external_entry_requirement",
                                "order": -len(entry_prerequisites)+index})
    all_concepts = entry_nodes + concepts
    edges = derive_concept_dependencies(modules)
    if concepts:
        for entry in entry_nodes:
            edges.append({"prerequisite": entry["id"], "dependent": concepts[0]["id"],
                          "source": "domain-entry-requirement", "confidence": "curated-domain"})
    validation = validate_concept_graph(all_concepts, edges)
    return {"concepts": all_concepts, "dependencies": edges, "validation": validation,
            "entry_requirements": [item["id"] for item in entry_nodes],
            "topological_order": validation["topological_order"],
            "dependency_semantics": "Edges point prerequisite -> dependent. Domain entry requirements are explicit external nodes; inferred lesson relations are labelled inferred and sequence fallbacks provisional."}
