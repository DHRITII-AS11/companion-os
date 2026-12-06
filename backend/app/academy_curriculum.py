"""Structured, capability-based curriculum blueprints for the curated Academy catalogue.

Blueprints are metadata and practical task specifications, not claims that every lab
has already been executed or independently assessed.
"""
from __future__ import annotations
import re
from app.academy_graph import validate_concept_graph

CURRICULUM_VERSION = "2026.12.1"

DOMAIN_RULES = (
    ("backend_api", ("backend", "api", "rest", "http", "webhook"), ["Programming fundamentals", "HTTP and networking basics", "Git and command-line basics"], "Design, implement, test and operate versioned APIs with safe data and identity boundaries."),
    ("system_design", ("system design", "architecture", "distributed", "cloud native", "platform"), ["Programming fundamentals", "Networking basics", "Database fundamentals"], "Translate requirements into a resilient architecture and defend its scaling and failure trade-offs."),
    ("automation", ("automation", "scripting", "ci/cd", "infrastructure as code"), ["One scripting language", "Shell and filesystem basics"], "Build repeatable, observable and safe automation with idempotency, permissions and recovery."),
    ("deep_learning", ("deep learning", "neural", "generative ai", "llm", "machine learning", "ai & machine"), ["Python", "Linear algebra", "Probability and statistics"], "Build, evaluate and explain data-driven models without confusing metrics with generalisation."),
    ("operating_systems", ("operating system", "linux", "windows", "macos", "bsd", "android"), ["C or systems programming basics", "Computer architecture", "Binary and process fundamentals"], "Explain operating-system abstractions and trace execution, memory, I/O and security boundaries."),
    ("reverse_engineering", ("reverse engineering", "program analysis"), ["C basics", "Computer architecture", "Assembly fundamentals"], "Analyse authorised binaries using reproducible static and dynamic evidence."),
    ("networking", ("network", "internet protocol"), ["Binary arithmetic", "Operating-system basics"], "Explain packet delivery and diagnose network behaviour across layers."),
    ("database", ("database", "storage", "data engineering", "analytics"), ["Programming basics", "Data modelling basics"], "Model, query and operate data systems with integrity, performance and recovery guarantees."),
    ("software_quality", ("testing", "quality engineering"), ["Programming fundamentals", "Git"], "Design layered tests that detect regressions and make release risk visible."),
    ("programming_runtime", ("programming language", "runtime", "embedded"), ["Computer fundamentals", "One programming language"], "Reason about language execution, memory, runtime behaviour and hardware interfaces."),
    ("security", ("cybersecurity", "security"), ["Networking", "Operating systems", "Programming fundamentals"], "Model threats, implement controls and verify security properties in authorised environments."),
    ("web", ("web", "frontend", "software engineering"), ["HTML and programming basics", "Git", "HTTP basics"], "Build accessible, reliable software across browser, API and persistence boundaries."),
    ("general_cs", ("computer & developer", "computer science", "data structures", "algorithms"), ["Basic mathematics", "Computer fundamentals"], "Apply computational models, data structures and algorithmic reasoning to unfamiliar problems."),
)

PROJECT_LADDERS = {
    "backend_api": ["Implement a validated CRUD API with automated contract tests", "Add identity, persistence, pagination and rate limits", "Operate a versioned API with logs, health checks and documented failure behaviour"],
    "system_design": ["Write requirements and capacity estimates for a small service", "Design a scalable service with database, cache and queue trade-offs", "Complete a failure-aware architecture review with SLOs and recovery plan"],
    "automation": ["Automate a repeatable local task with safe reruns", "Build an API/browser workflow with retries and audit logs", "Create a CI/CD or infrastructure workflow with rollback and secret handling"],
    "deep_learning": ["Train and evaluate a reproducible baseline model", "Compare features, models and metrics with error analysis", "Deliver a documented inference pipeline with monitoring and limitations"],
    "operating_systems": ["Trace a process, syscall and memory mapping", "Investigate scheduling, filesystem or IPC behaviour in a lab", "Compare two OS implementations and document a reproducible systems investigation"],
    "reverse_engineering": ["Inspect a harmless sample binary and document its format", "Trace a function with static and dynamic analysis", "Produce a reproducible authorised APK or binary analysis report"],
    "networking": ["Subnet and document a small network", "Capture and explain a DNS/TCP/TLS exchange", "Diagnose a multi-layer connectivity incident with evidence"],
    "database": ["Model a relational dataset with constraints", "Tune queries using indexes and query plans", "Build a recoverable data pipeline with quality checks and backup verification"],
    "software_quality": ["Write unit and integration tests for a small service", "Build contract and browser tests for a workflow", "Create a risk-based quality gate and release test strategy"],
    "programming_runtime": ["Implement a small program demonstrating memory/runtime behaviour", "Compare language runtime execution and profiling results", "Build a systems-oriented tool with tests and a technical design note"],
    "security": ["Threat-model a small application and map controls", "Fix and test a deliberately vulnerable local lab", "Produce a secure design review and remediation verification report"],
    "web": ["Build a semantic, responsive interactive interface", "Integrate a tested API and persistent state", "Deploy a full-stack application with accessibility, security and observability checks"],
    "general_cs": ["Implement and trace a core data structure or computational model", "Compare algorithms with complexity and edge-case evidence", "Build a capstone combining multiple CS concepts and defend design choices"],
}

def _domain(course_title: str) -> str:
    text = course_title.casefold()
    for key, needles, _prereqs, _outcome in DOMAIN_RULES:
        if any(needle in text for needle in needles):
            return key
    return "general_cs"

def _lab_for(domain: str, module: str, index: int) -> dict:
    topic = module.strip()
    recipes = {
        "backend_api": ("Request lifecycle lab", f"Trace a {topic} request from client input through validation, business logic and response.", ["valid request", "invalid boundary input", "failure/retry case"], "HTTP transcript, API contract and automated tests"),
        "system_design": ("Architecture decision lab", f"Model {topic} as components, data flows and failure boundaries.", ["normal load", "growth bottleneck", "dependency failure"], "Architecture diagram, capacity assumptions and decision record"),
        "automation": ("Safe automation lab", f"Automate {topic} with explicit inputs, permissions and repeatable outcomes.", ["first run", "duplicate rerun", "partial failure"], "Script or workflow, logs and recovery notes"),
        "deep_learning": ("Model reasoning lab", f"Experiment with {topic} and explain the data, tensor or evaluation behaviour.", ["baseline", "changed parameter", "held-out evaluation"], "Reproducible notebook or script, metrics and error analysis"),
        "operating_systems": ("Systems trace lab", f"Observe {topic} in an isolated local environment and trace state transitions.", ["normal execution", "resource pressure", "permission or failure case"], "Commands, trace output and annotated explanation"),
        "reverse_engineering": ("Authorised analysis lab", f"Analyse a provided harmless sample for {topic}; do not target third-party systems.", ["static hypothesis", "dynamic observation", "cross-check"], "Evidence log, tool/version details and reproducible report"),
        "networking": ("Packet investigation lab", f"Observe {topic} using a local lab or packet capture.", ["successful exchange", "latency or loss", "misconfiguration"], "Annotated packet trace and troubleshooting conclusion"),
        "database": ("Data integrity and query lab", f"Investigate {topic} using a small reproducible dataset.", ["normal query", "edge case", "performance or transaction case"], "Schema, SQL, query plan and measured observations"),
        "security": ("Threat and control lab", f"Evaluate {topic} against a stated threat model in an owned lab.", ["expected control", "negative test", "residual risk"], "Threat-to-control mapping and remediation test"),
        "software_quality": ("Test design lab", f"Create tests for {topic} and demonstrate which defect classes they detect.", ["happy path", "boundary case", "regression case"], "Test suite, coverage rationale and failure report"),
        "programming_runtime": ("Runtime investigation lab", f"Implement a small experiment for {topic} and inspect its runtime behaviour.", ["normal input", "boundary input", "resource behaviour"], "Source code, tests and runtime observations"),
        "web": ("Application build lab", f"Implement {topic} in a small browser-to-server workflow.", ["normal user journey", "invalid input", "accessibility or failure case"], "Working feature, tests and implementation notes"),
        "general_cs": ("Concept investigation lab", f"Work through {topic} using a small concrete example.", ["small input trace", "edge case", "changed assumption"], "Worked trace, implementation or derivation and reflection"),
    }
    name, task, cases, artifact = recipes[domain]
    return {"title": f"{name}: {topic}", "objective": task, "test_cases": cases, "deliverable": artifact, "order": index + 1, "assessment": ["correctness", "reasoning", "edge cases", "clear explanation"]}

def course_blueprint(course_title: str, modules: list[str]) -> dict:
    domain = _domain(course_title)
    rule = next((item for item in DOMAIN_RULES if item[0] == domain), DOMAIN_RULES[-1])
    prerequisites, outcome = rule[2], rule[3]
    projects = PROJECT_LADDERS.get(domain, PROJECT_LADDERS["general_cs"])
    chapter_names = ("Foundations", "Core Mechanisms", "Applied Engineering", "Advanced Practice", "Capstone & Production")
    chapters = []
    for start in range(0, len(modules), 2):
        chunk = modules[start:start + 2]
        chapter_order = start // 2
        chapters.append({"title": chapter_names[min(chapter_order, len(chapter_names)-1)], "order": chapter_order, "lesson_titles": chunk,
                         "outcomes": [f"Explain and apply {module}." for module in chunk]})
    concepts = [
        {"id": re.sub(r"[^a-z0-9]+", "-", module.casefold()).strip("-") or f"concept-{index+1}",
         "title": module, "order": index, "domain_id": domain}
        for index, module in enumerate(modules)
    ]
    # Until a domain expert supplies semantic prerequisite edges, the catalogue
    # sequence is an explicit provisional dependency, never a hidden assumption.
    dependencies = [
        {"prerequisite": concepts[index-1]["id"], "dependent": concepts[index]["id"],
         "source": "catalogue-sequence-default", "confidence": "provisional"}
        for index in range(1, len(concepts))
    ]
    graph_validation = validate_concept_graph(concepts, dependencies)
    return {
        "curriculum_version": CURRICULUM_VERSION,
        "curriculum_status": "structured-blueprint",
        "concept_graph": {"concepts": concepts, "dependencies": dependencies,
                          "validation": graph_validation,
                          "dependency_semantics": "Provisional sequence edges; replace with reviewed concept-level prerequisites before claiming semantic mastery."},
        "teaching_domain": domain,
        "target_outcome": outcome,
        "prerequisites": prerequisites,
        "entry_guidance": "Use the prerequisite diagnostic; allow free exploration, but show prerequisite gaps before advanced missions.",
        "progression_model": "dual-mode: structured prerequisite path plus free exploration",
        "chapters": chapters,
        "lab_count": len(modules),
        "labs": [_lab_for(domain, module, index) for index, module in enumerate(modules)],
        "project_ladder": [{"level": index + 1, "title": title, "evidence_required": ["implementation", "tests or reproducible experiment", "README explaining decisions and limitations"]} for index, title in enumerate(projects)],
        "completion_policy": "Course completion records activity only. Capability unlocks require reviewed assessment, independent transfer task or verified project evidence.",
        "quality_gates": ["concept explanation", "worked example", "independent practice", "edge-case reasoning", "practical artifact", "learner explanation"],
    }
