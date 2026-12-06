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



_VOCABULARY = {
    "backend_api": [
        ("HTTP", "The shared set of rules that lets a browser or app request something from a server.", "Hypertext Transfer Protocol is an application-layer request/response protocol.", "It defines how clients and servers exchange requests, responses, headers and status codes."),
        ("API", "A clearly defined way for one program to ask another program for data or an action.", "An Application Programming Interface is a contract exposing operations and data to a software client.", "It lets systems integrate without depending on each other's internal implementation."),
        ("Endpoint", "A particular API address and method that performs one operation.", "An endpoint is a routable API operation identified by a path and HTTP method.", "It is the boundary where request validation and authorization are enforced."),
        ("JSON", "A text format for representing structured data using objects, arrays and values.", "JavaScript Object Notation is a language-independent data interchange format.", "It is commonly used for API request and response bodies."),
        ("Authentication", "Checking who a user or system claims to be.", "Authentication verifies a subject's identity using one or more credentials or factors.", "It establishes identity before access decisions."),
        ("Authorization", "Checking what an identified user or system is allowed to do.", "Authorization evaluates permissions against a subject, resource and requested action.", "A signed-in user should not automatically gain access to every resource."),
        ("Idempotency", "Repeating the same request should not accidentally repeat the same real-world action.", "An operation is idempotent when repeated execution has the same intended effect as one execution.", "It protects payment, retry and automation workflows from duplicate effects."),
        ("Middleware", "A reusable layer that runs between the incoming request and the final handler.", "Middleware is a component in the request/response pipeline that can inspect or transform control and data.", "It is useful for authentication, logging, rate limits and request policies."),
    ],
    "algorithms": [
        ("Algorithm", "A finite, ordered method for solving a problem.", "An algorithm is a well-defined sequence of computational steps that maps inputs to outputs.", "It lets us reason about correctness and efficiency."),
        ("Data structure", "A way to organise information so operations can use it effectively.", "A data structure is a representation of data together with supported access and update operations.", "The structure chosen changes the cost of searching, inserting and deleting."),
        ("Invariant", "A fact that must stay true while an algorithm runs.", "An invariant is a property preserved across the relevant state transitions of an algorithm.", "It is a central tool for proving correctness."),
        ("Time complexity", "A description of how the work grows as the input becomes larger.", "Time complexity characterises an algorithm's asymptotic running-time growth as a function of input size.", "It helps compare approaches at scale."),
        ("Recursion", "A function solving a problem by calling itself on a smaller version.", "Recursion is a computational technique in which a procedure invokes itself on subproblems.", "The base case stops the chain; the recursive case makes progress."),
    ],
    "operating_systems": [
        ("Operating system", "The software layer that manages hardware and gives applications common services.", "An operating system manages resources and provides abstractions and interfaces for programs.", "It coordinates processes, memory, devices and permissions."),
        ("Kernel", "The privileged core of an operating system that manages critical resources.", "The kernel is the OS component executing with elevated privilege to manage CPU, memory and devices.", "It enforces isolation and mediates access to hardware."),
        ("Process", "A running program together with its execution state and resources.", "A process is an OS-managed execution environment with an address space and associated resources.", "It provides isolation between running programs."),
        ("Thread", "A path of execution inside a process; threads in one process share much of its memory.", "A thread is a schedulable execution unit with its own register and stack state.", "Threads allow concurrent work but introduce coordination problems."),
        ("System call", "A controlled request from an application to the operating system kernel.", "A system call is the defined interface by which user-space code requests privileged kernel services.", "It marks a security and privilege boundary."),
        ("Virtual memory", "An abstraction that gives each process its own address-space view.", "Virtual memory maps process virtual addresses to physical memory or backing storage.", "It supports isolation, controlled sharing and flexible memory management."),
    ],
    "databases": [
        ("Database", "An organised system for storing information so it can be queried and updated.", "A database is a structured collection of data managed by a database management system.", "Applications rely on it for durable, consistent state."),
        ("Query", "A request asking the database to find or change information.", "A database query is a declarative or procedural expression executed against stored data.", "Query shape affects correctness and performance."),
        ("Index", "An extra lookup structure that helps find selected rows without scanning everything.", "An index is an auxiliary data structure mapping key values to row locations or keys.", "It can speed reads but consumes storage and adds write cost."),
        ("Transaction", "A group of database changes treated as one logical unit.", "A transaction is a sequence of operations governed by atomicity, consistency, isolation and durability guarantees.", "It prevents partial updates from leaving inconsistent state."),
        ("Normalization", "A way to organise relational tables to reduce duplicated facts and update problems.", "Normalization decomposes relations according to functional dependencies and normal forms.", "It helps avoid insertion, update and deletion anomalies."),
    ],
    "security": [
        ("Threat model", "A written picture of what needs protection, who might attack it and what they can do.", "A threat model identifies assets, adversaries, capabilities, trust boundaries and attack paths.", "It helps choose controls that address realistic risks."),
        ("Trust boundary", "A point where data or control crosses from one level of trust to another.", "A trust boundary separates components with different security assumptions or authority.", "Validation and authorization must be enforced at these boundaries."),
        ("Authentication", "Checking who a user or system claims to be.", "Authentication verifies a subject's identity using one or more credentials or factors.", "It establishes identity before access decisions."),
        ("Authorization", "Checking what an identified user or system is allowed to do.", "Authorization evaluates permissions against a subject, resource and requested action.", "It limits damage when an account or component is misused."),
        ("Encryption", "Transforming readable information so only someone with the right key can recover it.", "Encryption is a cryptographic transformation of plaintext into ciphertext using a key.", "It protects confidentiality in storage or transit when implemented correctly."),
    ],
    "deep_learning": [
        ("Tensor", "A container for numbers arranged in one or more dimensions.", "A tensor is a multidimensional numerical array used as the basic data structure in many ML frameworks.", "Its shape determines how data flows through a neural network."),
        ("Forward propagation", "Passing input through the network to calculate its prediction.", "Forward propagation evaluates the ordered operations of a neural network for a given input and parameter set.", "It produces the output used to calculate the loss."),
        ("Loss function", "A number that measures how far a model's prediction is from the target.", "A loss function maps predictions and targets to a scalar objective used during training.", "Training tries to reduce this objective."),
        ("Gradient", "A set of directions showing how a small parameter change affects the loss.", "A gradient is the vector of partial derivatives of a scalar function with respect to its parameters.", "Optimizers use gradients to update model parameters."),
        ("Backpropagation", "A method for working backward through the network to calculate gradients.", "Backpropagation applies the chain rule to efficiently compute derivatives through a computational graph.", "It makes training deep networks computationally practical."),
    ],
    "reverse_engineering": [
        ("Binary", "A program stored in machine-readable form rather than human-friendly source code.", "A binary is an executable or object representation containing machine instructions and related data.", "Analysts inspect it to understand behaviour when source is unavailable."),
        ("Disassembly", "Turning machine instructions into a readable assembly listing.", "Disassembly maps encoded machine instructions to assembly-language representations.", "It exposes control flow and low-level operations."),
        ("Decompilation", "Trying to reconstruct higher-level code-like structure from compiled instructions.", "Decompilation translates binary code into an approximate higher-level representation.", "The output is inferred and may not match the original source."),
        ("Static analysis", "Inspecting a program without running it.", "Static analysis examines program artefacts or representations without executing the target.", "It can reveal structure and suspicious behaviour, but conclusions need evidence."),
    ],
    "automation": [
        ("Automation", "Using software to perform repeatable work with less manual effort.", "Automation is the execution of defined workflows by software under specified triggers and conditions.", "It improves repeatability but must handle failures and permissions."),
        ("CI/CD", "A workflow that checks code changes and safely delivers them.", "Continuous Integration and Continuous Delivery/Deployment automate build, test and release stages.", "It helps teams detect integration problems early and ship consistently."),
        ("Idempotency", "Repeating the same operation should not create duplicate effects.", "An operation is idempotent when repeated execution has the same intended effect as one execution.", "It makes retries safer."),
        ("Orchestration", "Coordinating several automated tasks and their dependencies.", "Orchestration manages the scheduling, sequencing and state of multiple processes or services.", "It makes complex workflows observable and recoverable."),
    ],
    "programming": [
        ("Variable", "A named place in a program's state that refers to a value.", "A variable is a symbolic binding to a value or storage location according to the language's semantics.", "Tracking variable changes helps understand execution."),
        ("Function", "A reusable block of code that performs a defined operation.", "A function is a callable program unit with parameters and a return or side-effect contract.", "Functions break large problems into testable pieces."),
        ("Control flow", "The order in which a program chooses and executes its instructions.", "Control flow is the execution path through branches, loops, calls and returns.", "It explains why some code runs and other code does not."),
    ],

    "system_design": [
        ("Latency", "How long one operation takes from start to finish.", "Latency is the time elapsed between an operation being initiated and its completion.", "It shapes user experience and tail-performance objectives."),
        ("Throughput", "How many operations a system completes in a given time.", "Throughput is the rate of completed work per unit time.", "It helps estimate capacity and identify saturation."),
        ("Bottleneck", "The part of a system that limits the speed of the whole system.", "A bottleneck is a constrained resource or stage that caps end-to-end throughput.", "Optimising a non-bottleneck often produces little system-level improvement."),
        ("Cache", "A faster place to keep copies of data that is expensive to fetch or compute.", "A cache stores reusable results to reduce access latency or backend work.", "It improves speed but introduces freshness and invalidation concerns."),
        ("SLO", "A measurable reliability target promised for a service.", "A Service Level Objective is a target value for a service-level indicator over a defined window.", "It makes reliability trade-offs measurable."),
    ],
    "ai_ml": [
        ("Dataset", "The collection of examples used to build or evaluate a model.", "A dataset is a structured set of observations and associated features or labels.", "Data quality and representativeness constrain model quality."),
        ("Feature", "A measurable input value the model uses to make a prediction.", "A feature is an input variable or representation supplied to a learning algorithm.", "Poor or leaking features can make evaluation misleading."),
        ("Training", "The process of adjusting model parameters using examples.", "Training optimises model parameters against an objective over a training dataset.", "It is different from using an already-trained model to make predictions."),
        ("Inference", "Using a trained model to produce an output for new input.", "Inference is the execution of a model forward computation outside parameter optimisation.", "Production inference has latency, cost and reliability constraints."),
        ("Overfitting", "When a model memorises training examples and struggles with new ones.", "Overfitting occurs when a model fits idiosyncrasies of training data and generalises poorly.", "It explains why held-out evaluation is essential."),
    ],
    "mathematics": [
        ("Variable", "A symbol that stands for a value that may change.", "A variable is a symbolic quantity in a mathematical expression or model.", "It lets us express relationships generally rather than for one number."),
        ("Derivative", "A measure of how quickly a quantity changes when its input changes.", "A derivative is the instantaneous rate of change of a function with respect to a variable.", "It is used in optimisation, motion and sensitivity analysis."),
        ("Matrix", "A rectangular arrangement of numbers that can represent a transformation or data table.", "A matrix is a two-dimensional array of scalars with defined algebraic operations.", "Matrices represent linear transformations and many ML computations."),
        ("Probability", "A number describing how likely an event is, from impossible to certain.", "Probability is a measure on events satisfying non-negativity, normalisation and additivity axioms.", "It helps reason about uncertainty and random outcomes."),
    ],
    "web": [
        ("DOM", "The browser's structured representation of a web page.", "The Document Object Model represents an HTML or XML document as a tree of nodes.", "JavaScript uses it to inspect and update page content."),
        ("Request", "A message a client sends to ask a server for data or an action.", "An HTTP request contains a method, target, headers and optional body.", "Understanding requests helps trace a user action across the stack."),
        ("Persistence", "Keeping data so it remains available after a process or page closes.", "Persistence is the durable storage of state beyond the lifetime of an execution context.", "It separates saved application state from temporary UI state."),
    ],
}


_TERM_PREREQUISITES = {
    "http": ["networking", "client", "server"],
    "api": ["programming", "function"],
    "endpoint": ["api", "http"],
    "authentication": ["identity", "credential"],
    "authorization": ["authentication", "permission"],
    "idempotency": ["operation", "state"],
    "middleware": ["request", "response"],
    "time complexity": ["algorithm", "input size"],
    "recursion": ["function", "base case"],
    "backpropagation": ["derivative", "chain rule", "gradient"],
    "gradient": ["derivative", "function"],
    "kernel": ["operating system", "process"],
    "system call": ["user space", "kernel"],
    "virtual memory": ["address", "process"],
    "index": ["database", "query"],
    "transaction": ["database", "consistency"],
    "disassembly": ["binary", "instruction"],
    "decompilation": ["binary", "disassembly"],
    "ci/cd": ["version control", "automated test"],
    "orchestration": ["automation", "workflow"],
    "threat model": ["asset", "attacker", "risk"],
    "encryption": ["plaintext", "ciphertext", "key"],
}


def vocabulary_cards(goal: str, title: str, limit: int = 8) -> list[dict[str, Any]]:
    """Return plain-language definitions plus the prerequisite words needed to understand each term."""
    domain = teaching_profile(goal, title)["domain"]
    bank = _VOCABULARY.get(domain) or _VOCABULARY.get("programming", [])
    text = (goal + " " + title).casefold()
    ranked = sorted(bank, key=lambda item: (0 if item[0].casefold() in text else 1, item[0]))
    chosen = ranked[:max(1, min(12, limit))]
    cards = []
    for term, plain, technical, why in chosen:
        prerequisites = _TERM_PREREQUISITES.get(term.casefold(), [])
        cards.append({"term": term, "plain_language": plain, "technical_definition": technical,
                      "why_it_matters": why, "prerequisite_terms": prerequisites,
                      "prerequisite_explanations": [
                          {"term": item, "plain_language": _PREREQUISITE_PLAIN.get(item, f"A foundational idea needed before {term}.")}
                          for item in prerequisites
                      ]})
    return cards


_PREREQUISITE_PLAIN = {
    "networking": "How computers exchange information over connections.",
    "client": "The app or computer asking another system to do something.",
    "server": "A program or computer that receives requests and provides a service.",
    "programming": "Writing instructions that a computer can execute.",
    "function": "A named, reusable operation in a program.",
    "identity": "The person, program or device an action is associated with.",
    "credential": "Evidence used to prove an identity, such as a password or key.",
    "permission": "A rule saying which actions an identity may perform.",
    "operation": "One action a program or system carries out.",
    "state": "The information describing what a system is like at a particular moment.",
    "request": "A message asking a system for information or an action.",
    "response": "The message returned after a request is processed.",
    "algorithm": "A finite set of steps for solving a problem.",
    "input size": "How much data an algorithm receives.",
    "base case": "The condition that stops a recursive function from calling itself.",
    "derivative": "A measure of how quickly a value changes when its input changes.",
    "chain rule": "A calculus rule for finding how a sequence of dependent functions changes.",
    "gradient": "A collection of derivatives showing how a value changes across parameters.",
    "process": "A running program and the resources assigned to it.",
    "operating system": "The software that manages hardware and provides services to applications.",
    "user space": "The restricted environment where ordinary applications run.",
    "kernel": "The privileged core that manages operating-system resources.",
    "address": "A location used to identify data in memory or storage.",
    "database": "An organised system for storing and retrieving information.",
    "query": "A request to read or change information in a database.",
    "consistency": "A guarantee that data follows the rules an application depends on.",
    "binary": "A program represented as machine-readable instructions and data.",
    "instruction": "A low-level operation a processor can execute.",
    "version control": "A system that records and manages changes to files over time.",
    "automated test": "A check run by software to see whether expected behaviour still holds.",
    "automation": "Using software to perform repeatable work.",
    "workflow": "A sequence of tasks and decisions that together complete a job.",
    "asset": "Something valuable that needs protection.",
    "attacker": "A person or system attempting an unauthorised action.",
    "risk": "The possibility and impact of something harmful happening.",
    "plaintext": "Information in its readable, original form.",
    "ciphertext": "Information transformed so it cannot be understood without the right key.",
    "key": "A value that controls a cryptographic operation.",
}


def audit_vocabulary_coverage(lesson: dict[str, Any]) -> dict[str, Any]:
    """Check curated jargon and acronyms; report actionable definitions to add."""
    import re
    fields = [lesson.get("title", ""), lesson.get("explanation", ""),
              lesson.get("precise_explanation", ""), lesson.get("mental_model", ""),
              lesson.get("tradeoffs", ""), lesson.get("transfer_example", "")]
    for key in ("step_by_step", "objectives", "examples", "practice_questions"):
        value = lesson.get(key, [])
        fields.extend(value if isinstance(value, list) else [])
    full_text = " ".join(str(item) for item in fields)
    text = full_text.casefold()
    defined = {str(item.get("term", "")).casefold() for item in lesson.get("vocabulary", []) if isinstance(item, dict)}
    profile = teaching_profile(lesson.get("teaching_domain", ""), lesson.get("title", ""))
    bank = _VOCABULARY.get(profile["domain"], _VOCABULARY.get("programming", []))
    missing = [term for term, _plain, _technical, _why in bank
               if term.casefold() in text and term.casefold() not in defined]
    acronym_matches = sorted(set(re.findall(r"\b[A-Z][A-Z0-9]{1,7}\b", full_text)))
    acronym_cards = []
    for acronym in acronym_matches:
        if acronym in {"I", "A", "OK"}:
            continue
        match = next((item for item in bank if item[0].casefold() == acronym.casefold()), None)
        if match:
            acronym_cards.append({"term": acronym, "plain_language": match[1], "technical_definition": match[2]})
    explained_acronyms = {item["term"] for item in acronym_cards}
    unresolved_acronyms = [item for item in acronym_matches if item not in explained_acronyms]
    return {"complete": not missing and not unresolved_acronyms, "missing_known_terms": missing,
            "unresolved_acronyms": unresolved_acronyms, "acronym_explanations": acronym_cards,
            "notice": "This audit covers known domain glossary terms and acronym patterns; human review is still required for unfamiliar jargon."}



def audit_vocabulary_coverage(lesson: dict[str, Any]) -> dict[str, Any]:
    """Check whether known domain glossary terms used in lesson text are defined."""
    import re
    fields = [lesson.get("title", ""), lesson.get("explanation", ""),
              lesson.get("precise_explanation", ""), lesson.get("mental_model", ""),
              lesson.get("tradeoffs", ""), lesson.get("transfer_example", "")]
    for key in ("step_by_step", "objectives", "examples", "practice_questions"):
        value = lesson.get(key, [])
        fields.extend(value if isinstance(value, list) else [])
    text = " ".join(str(item) for item in fields).casefold()
    defined = {str(item.get("term", "")).casefold() for item in lesson.get("vocabulary", []) if isinstance(item, dict)}
    profile = teaching_profile(lesson.get("teaching_domain", ""), lesson.get("title", ""))
    bank = _VOCABULARY.get(profile["domain"], _VOCABULARY.get("programming", []))
    missing = [term for term, _plain, _technical, _why in bank
               if term.casefold() in text and term.casefold() not in defined]
    acronyms = sorted(set(re.findall(r"\b[A-Z][A-Z0-9]{1,7}\b", " ".join(str(item) for item in fields))))
    return {"complete": not missing, "missing_known_terms": missing,
            "unresolved_acronyms": acronyms,
            "notice": "This audit checks the curated domain glossary only; it cannot prove that every unfamiliar phrase has been defined."}



def enrich_vocabulary_cards(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ensure authored glossary cards explain their own prerequisite terms."""
    enriched = []
    for card in cards:
        if not isinstance(card, dict):
            continue
        item = dict(card)
        prerequisites = item.get("prerequisite_terms", [])
        if not isinstance(prerequisites, list):
            prerequisites = []
        item["prerequisite_explanations"] = [
            {"term": str(term), "plain_language": _PREREQUISITE_PLAIN.get(
                str(term).casefold(), f"A foundational idea you should understand before {item.get('term', 'this term')}.")}
            for term in prerequisites[:8]
        ]
        enriched.append(item)
    return enriched
