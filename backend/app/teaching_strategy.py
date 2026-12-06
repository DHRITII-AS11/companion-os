"""Concept-sensitive teaching strategy for Companion Academy."""
from __future__ import annotations
from typing import Any

_PROFILES: list[tuple[str, tuple[str, ...], str, list[str], str, str]] = [
    ("backend_api", ("backend", "api", "rest", "graphql", "grpc", "http", "webhook", "authentication", "authorization", "middleware", "rate limit", "endpoint"),
     "Start from the client-server contract, trace a request through routing, validation, business logic, persistence and response, then test failure paths.",
     ["HTTP request/response transcript", "sequence diagram", "API contract and schema", "error and retry matrix"],
     "A route returning JSON is not a complete API: validation, authorization, idempotency, versioning and failure semantics matter.",
     "Trace a valid and invalid request end-to-end and state the contract at every layer."),
    ("system_design", ("system design", "architecture design", "scalability", "distributed system", "microservices", "event-driven", "high availability", "load balancing"),
     "Move from requirements and quality attributes to capacity, bottlenecks, component boundaries, data flow and failure behaviour; justify trade-offs.",
     ["requirements/quality-attribute table", "capacity estimate", "architecture diagram", "failure and scaling walkthrough"],
     "Students often jump to fashionable components before identifying workload, constraints, bottlenecks or consistency needs.",
     "Defend each major component against a stated requirement and explain the bottleneck it addresses."),
    ("automation", ("automation", "scripting", "workflow automation", "ci/cd", "infrastructure as code", "orchestration", "scheduled jobs", "browser automation"),
     "Model the trigger, inputs, actions, state, permissions, retries and observability; then make the workflow idempotent and safe to rerun.",
     ["workflow state diagram", "shell/Python script walkthrough", "retry/idempotency table", "failure-injection exercise"],
     "Automation is not just a script that works once; safe permissions, secrets, retries, duplicate events and recovery are core design concerns.",
     "Explain what happens if the workflow is run twice, interrupted midway or given malformed input."),
    ("operating_systems", ("linux kernel", "windows kernel", "windows internals", "macos", "darwin", "xnu", "bsd", "freebsd", "openbsd", "netbsd", "android os", "aosp", "kernel", "system call", "device driver"),
     "Teach the OS as layers and stateful subsystems: trace a process, memory operation, syscall or device event across user space, kernel and hardware boundaries.",
     ["layered architecture diagram", "process/thread state trace", "virtual-memory address walkthrough", "syscall or IPC sequence"],
     "Students often confuse an OS distribution, userland, kernel and hardware abstraction layer; make ownership and boundaries explicit.",
     "Trace one operation from application code through the relevant OS layers and back, naming each boundary."),
    ("mobile_android", ("android", "aosp", "apk", "art runtime", "binder", "android framework", "mobile platform", "ios"),
     "Teach the platform as layered components and lifecycle-driven processes; trace an app action through framework APIs, IPC, runtime, HAL and kernel where relevant.",
     ["Android layer map", "activity/service lifecycle trace", "Binder IPC sequence", "permission and sandbox boundary map"],
     "Students often treat Android as only an app framework and miss Linux kernel, ART, Binder, HAL, permissions and background execution limits.",
     "Trace one app operation across the Android layers and identify the responsible subsystem."),
    ("reverse_engineering", ("reverse engineering", "disassembly", "decompilation", "binary analysis", "apk analysis", "dex", "assembly", "program analysis"),
     "Use an authorized sample and move from file format and architecture to static hypotheses, dynamic observations and evidence-backed conclusions.",
     ["binary-format map", "assembly/control-flow walkthrough", "static-versus-dynamic evidence table", "debugger trace"],
     "A decompiler's output is an interpretation, not original source code; names and high-level structure may be inferred or missing.",
     "Separate what the binary proves from what the analyst infers; identify the evidence supporting each conclusion."),
    ("deep_learning", ("deep learning", "neural network", "cnn", "convolution", "rnn", "lstm", "transformer", "backpropagation", "gradient descent", "attention"),
     "Use small tensors and numeric examples to connect forward computation, loss, gradients, parameter updates and generalization; scale up only after the mechanics are clear.",
     ["tensor shape walkthrough", "forward-pass numerical example", "backpropagation gradient trace", "training-versus-validation curve"],
     "Students often memorize architecture names without understanding tensor shapes, loss gradients, optimization or generalization.",
     "State the tensor shapes, compute one forward step and explain how the loss changes parameters."),

    ("algorithms", ("algorithm", "data structure", "dsa", "sorting", "searching", "graph", "tree", "linked list", "stack", "queue", "dynamic programming", "complexity"),
     "Trace a concrete input through the algorithm or structure, show every state change, then generalize the invariant and complexity.",
     ["worked trace with a small input", "state/invariant table", "boundary-case comparison", "complexity derivation"],
     "Students often memorize steps without understanding why the invariant remains true. Ask what must be true before and after each operation.",
     "Predict the next state, identify the invariant, and explain why an alternative step would fail."),
    ("programming", ("programming", "python", "java", "javascript", "function", "recursion", "object-oriented", "oop", "compiler"),
     "Build an executable mental model: values, control flow, state and function calls. Move from a tiny trace to a reusable implementation.",
     ["predict-the-output trace", "annotated code walkthrough", "minimal implementation", "debugging a deliberate near-miss"],
     "Students often confuse syntax with execution semantics or skip tracing state changes. Make each variable and call visible.",
     "Predict output before running, then explain the first state transition that determines it."),
    ("mathematics", ("math", "mathematics", "algebra", "calculus", "probability", "statistics", "matrix", "linear algebra", "equation", "numerical"),
     "Start with the quantity and relationship being modelled, derive the rule step by step, interpret each symbol, then test simple and boundary cases.",
     ["intuitive quantity model", "stepwise derivation", "geometric or numeric interpretation", "worked calculation with conditions"],
     "Students often apply formulas without checking assumptions, signs, domains or what the result means.",
     "Explain what each term represents and check whether the result satisfies the original conditions."),
    ("systems", ("operating system", "operating systems", " os ", "computer architecture", "coa", "network", "networking", "distributed", "concurrency", "thread", "process", "memory", "cpu", "protocol"),
     "Teach the system as interacting components over time: establish architecture, trace one event, show state/resource changes, then analyse failures and trade-offs.",
     ["component/sequence diagram", "event or request trace", "resource/state table", "failure-mode comparison"],
     "Students often learn component names but not the causal flow between them. Require a trace across component boundaries.",
     "Trace one event end-to-end and identify which component owns each state transition."),
    ("databases", ("database", "sql", "relational", "index", "transaction", "query", "normalization", "schema"),
     "Start from the data requirement, model entities and constraints, trace a query or transaction, then compare access paths and consistency trade-offs.",
     ["small relational example", "table rows before/after", "query-plan reasoning", "constraint or transaction failure case"],
     "Students often memorize SQL syntax while overlooking cardinality, constraints, NULL behaviour, transaction boundaries or index selectivity.",
     "Predict the rows and state changes, then justify the chosen schema or access path."),
    ("ai_ml", ("machine learning", "deep learning", "neural", "transformer", "llm", "rag", "embedding", "tokenizer", "artificial intelligence", "classification", "regression"),
     "Connect the task to data, representation, model operation, objective and evaluation. Walk one small example through the pipeline before discussing scale and failure modes.",
     ["end-to-end pipeline map", "tiny numerical or token example", "training/inference contrast", "error analysis and ablation"],
     "Students often confuse model architecture, training objective and evaluation metric, or infer causation from a single score.",
     "Identify what enters each stage, what changes, what is optimized and what the metric does not tell you."),
    ("security", ("security", "cyber", "cryptography", "authentication", "authorization", "vulnerability", "threat", "injection", "encryption"),
     "Teach from an explicit asset, trust boundary and threat model. Trace attacker capability and defensive control, then test bypasses and residual risk.",
     ["trust-boundary diagram", "threat-to-control mapping", "safe attack/defence walkthrough", "negative test cases"],
     "Students often treat authentication and authorization as interchangeable or describe a control without its threat assumptions.",
     "State the asset, attacker capability, trust boundary and exact property the control enforces."),
    ("web", ("frontend", "backend", "full-stack", "web development", "rest api", "http", "react", "html", "css", "browser", "deployment", "devops"),
     "Trace a user action through browser, API, validation, persistence and response. Teach the contract first, then implementation, observability and failure recovery.",
     ["request/response lifecycle", "component or data-flow diagram", "minimal working slice", "network/error-state debugging"],
     "Students often focus on the happy path and miss loading, validation, authorization, network failure and persistence behaviour.",
     "Follow one user action end-to-end and name the contract and failure behaviour at each boundary."),
]

def teaching_profile(goal: str, title: str = "") -> dict[str, Any]:
    text = f" {goal} {title} ".casefold()
    # Android spans app framework, ART, Binder, HAL and Linux; classify it before generic API keywords.
    # Security is a cross-cutting domain: classify it before API keywords such as authentication.
    if any(term in text for term in ("security", "cyber", "cryptography", "authentication", "authorization", "vulnerability", "threat", "injection", "encryption")):
        profile = next(item for item in _PROFILES if item[0] == "security")
        return {"domain": profile[0], "method": profile[2], "example_styles": profile[3],
                "misconception_focus": profile[4], "concept_check_style": profile[5]}
    if any(term in text for term in ("android", "aosp", "binder ipc", "art runtime")):
        profile = next(item for item in _PROFILES if item[0] == "operating_systems")
        return {"domain": profile[0], "method": profile[2], "example_styles": profile[3],
                "misconception_focus": profile[4], "concept_check_style": profile[5]}
    for domain, keywords, method, example_styles, misconception, check in _PROFILES:
        if any(keyword in text for keyword in keywords):
            return {"domain": domain, "method": method, "example_styles": example_styles,
                    "misconception_focus": misconception, "concept_check_style": check}
    return {"domain": "general",
            "method": "Begin with a concrete problem and learner-friendly mental model, unpack the mechanism one step at a time, compare a near-miss, then transfer the idea.",
            "example_styles": ["concrete analogy with limits stated", "small worked example", "counterexample", "transfer task"],
            "misconception_focus": "Do not assume the learner's misconception. Surface likely confusions as questions and correct them with evidence.",
            "concept_check_style": "Ask the learner to explain the mechanism in their own words and apply it to a changed example."}

def teaching_contract_prompt(goal: str, level: str) -> str:
    profile = teaching_profile(goal)
    return (
        "\n\nPEDAGOGICAL CONTRACT — follow this for every lesson. "
        f"Concept family: {profile['domain']}. Preferred teaching method: {profile['method']} "
        f"Example forms: {', '.join(profile['example_styles'])}. "
        f"Misconception focus: {profile['misconception_focus']} Concept check: {profile['concept_check_style']} "
        f"Teach at {level} level without diluting technical accuracy. Do not repeat one generic explanation template. "
        "Explain why the concept exists; prerequisites and vocabulary; intuitive mental model; precise technical definition; "
        "step-by-step mechanism; fully worked example with intermediate states/calculations; plausible misconception or counterexample; "
        "when to use and when not to use; trade-offs; transfer example; retrieval check with answer rationale; concise recap. "
        "Adapt the method: trace algorithms, derive mathematics, sequence systems, model data, walk AI/ML pipelines, "
        "use trust boundaries for security, and trace browser-to-storage requests for web engineering. "
        "Keep source claims tied to supplied excerpts. Never fabricate citations, outputs, experiments or learner progress. "
        "Return fields: teaching_method, teaching_domain, mental_model, precise_explanation, step_by_step, worked_example, "
        "common_misconceptions, when_to_use, tradeoffs, transfer_example, concept_check and recap. "
        "A lesson is a teaching experience, not a certification exercise."
    )

def fallback_teaching_plan(goal: str, title: str, level: str) -> dict[str, Any]:
    profile = teaching_profile(goal, title)
    return {
        "teaching_method": profile["method"], "teaching_domain": profile["domain"],
        "mental_model": f"Start with a concrete situation in {goal}. Identify what is difficult without '{title}', then use that need to motivate the concept before introducing formal terminology.",
        "precise_explanation": f"This local scaffold identifies the teaching route for '{title}' within {goal}; it is not a substitute for a verified subject-specific explanation. Establish the exact definition from course material, name every assumption, and connect each part to the problem it solves.",
        "step_by_step": ["State the problem and expected outcome in plain language.", "List prerequisites, terms, assumptions and constraints.", "Explain the mechanism in small causal steps; do not skip intermediate states.", "Work through a small example and narrate why each step is valid.", "Change one condition and compare the result to expose the concept boundary.", "Apply the idea to a new situation and summarize the trade-off."],
        "worked_example": {"type": profile["domain"], "approach": profile["example_styles"], "instruction": "Use an example from the learner's actual topic or uploaded source. Show intermediate reasoning; do not invent a result."},
        "common_misconceptions": [profile["misconception_focus"]],
        "when_to_use": "Use the concept when its stated assumptions and problem conditions match; explicitly identify cases where they do not.",
        "tradeoffs": "Compare at least one realistic alternative on correctness, complexity, cost, reliability or maintainability, whichever is relevant.",
        "transfer_example": "Give a second example with changed inputs or constraints so the learner must transfer the idea rather than repeat a memorized trace.",
        "concept_check": profile["concept_check_style"],
        "recap": "Summarize the problem, core mechanism, key assumption and one limitation in four concise points.",
        "scaffold_notice": f"Structured {profile['domain']} teaching plan. Configure an AI provider or use curated source material for a fully authored explanation."
    }
