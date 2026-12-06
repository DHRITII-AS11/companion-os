"""Industry-oriented Engineering Arena: tracks, problems, isolated execution and evidence-backed progression."""
from __future__ import annotations
import json
import re
import hashlib
import random
from datetime import datetime, timezone, timedelta
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Resource
from app.sandbox import run_python, run_c, run_javascript, run_sql, SandboxUnavailable, SandboxInputError

TRACKS = [
 {"id":"dsa","title":"DSA & Algorithms","description":"Arrays, linked lists, stacks, queues, trees, graphs, patterns and complexity.","languages":["c","python"],"workspace":"code"},
 {"id":"frontend","title":"Frontend Engineering","description":"JavaScript logic, UI state, accessibility, performance and browser workflows.","languages":["javascript","python"],"workspace":"frontend"},
 {"id":"backend","title":"Backend Engineering","description":"Authentication, services, queues, caching, storage and production reliability.","languages":["python","javascript"],"workspace":"backend"},
 {"id":"database","title":"Database Engineering","description":"SQL, normalization, indexing, transactions, migrations and query optimization.","languages":["python"],"workspace":"database"},
 {"id":"api","title":"API Engineering","description":"REST contracts, pagination, rate limits, idempotency and versioning.","languages":["python","javascript"],"workspace":"api"},
 {"id":"ml","title":"AI & Machine Learning","description":"Data processing, classification, metrics, validation and model evaluation.","languages":["python"],"workspace":"notebook"},
 {"id":"llm","title":"LLM Engineering","description":"Tokenization, context windows, inference, structured output and evaluation.","languages":["python"],"workspace":"notebook"},
 {"id":"rag","title":"RAG & Knowledge Systems","description":"Chunking, retrieval, ranking, metadata filters and retrieval evaluation.","languages":["python"],"workspace":"notebook"},
 {"id":"agents","title":"AI Agent Engineering","description":"Tool permissions, planning, memory, retries, human approval and orchestration.","languages":["python"],"workspace":"agent-lab"},
 {"id":"system-design","title":"System Design & Infrastructure","description":"Architecture, data flows, scalability, resilience, Docker and CI/CD trade-offs.","languages":["python"],"workspace":"architecture"},
]


def _p(problem_id, track, title, difficulty, application, statement, prerequisites, patterns, starter, tests, examples=None, evaluation="tests", requirements=None, constraints=None, approach=""):
    return {"id":problem_id,"track_id":track,"title":title,"difficulty":difficulty,"application":application,"statement":statement,
            "prerequisites":prerequisites,"patterns":patterns,"starter_code":starter,"tests":tests,"examples":examples or [],
            "evaluation_mode":evaluation,"requirements":requirements or [],"constraints":constraints or [],"approach":approach}

PROBLEMS: dict[str, dict[str, Any]] = {
 "two-sum": _p("two-sum","dsa","Transaction Pair Finder","easy","Find two transactions whose amounts exactly match a reconciliation target.","Given n integers and a target, print the two distinct zero-based indices whose values sum to target. Exactly one answer exists. Input: n, array, target. Output: i j.", ["Array traversal","Hash maps"],["Hashing","Complement lookup"],
  {"python":"n = int(input())\nnums = list(map(int, input().split()))\ntarget = int(input())\n# Print the two indices.\n","c":"#include <stdio.h>\nint main(void) {\n    int n; scanf(\"%d\", &n);\n    int a[200000];\n    for (int i=0;i<n;i++) scanf(\"%d\", &a[i]);\n    int target; scanf(\"%d\", &target);\n    // Print the two zero-based indices.\n    return 0;\n}\n"},
  [{"label":"basic","stdin":"4\n2 7 11 15\n9\n","expected":"0 1\n","hidden":False},{"label":"negative values","stdin":"4\n-3 4 3 90\n0\n","expected":"0 2\n","hidden":True},{"label":"large gap","stdin":"5\n1 5 8 12 20\n32\n","expected":"3 4\n","hidden":True}], approach="Use a hash map of previously seen values; check target-current before inserting."),
 "max-subarray": _p("max-subarray","dsa","Transaction Profit Window","medium","Find the contiguous time window with the highest net profit/loss sum.","Given n daily profit/loss values, find the maximum sum over any non-empty contiguous subarray. Input: n then n integers. Output: maximum sum.",["Array traversal","Subarray","Negative numbers"],["Kadane's algorithm","Dynamic programming"],
  {"python":"n = int(input())\na = list(map(int, input().split()))\n# Print the maximum non-empty subarray sum.\n","c":"#include <stdio.h>\nint main(void) {\n    int n; scanf(\"%d\", &n);\n    long long a[200000];\n    for (int i=0;i<n;i++) scanf(\"%lld\", &a[i]);\n    // Print the maximum subarray sum.\n    return 0;\n}\n"},
  [{"label":"mixed values","stdin":"9\n-2 1 -3 4 -1 2 1 -5 4\n","expected":"6\n","hidden":False},{"label":"all negative","stdin":"4\n-8 -3 -6 -2\n","expected":"-2\n","hidden":True},{"label":"single value","stdin":"1\n7\n","expected":"7\n","hidden":True}], approach="Maintain the best sum ending at the current index and the global maximum."),
 "sliding-window-max": _p("sliding-window-max","dsa","Live Metrics Window","medium","Return the maximum CPU metric in each rolling monitoring window.","Given n integers and window size k, print the maximum of every contiguous window of size k. Input: n, array, k. Output: maxima separated by spaces.",["Arrays","Queues","Window invariants"],["Sliding window","Monotonic deque"],
  {"python":"from collections import deque\nn = int(input())\na = list(map(int, input().split()))\nk = int(input())\n# Print each window maximum.\n","c":"#include <stdio.h>\nint main(void) {\n    int n; scanf(\"%d\", &n); int a[200000];\n    for (int i=0;i<n;i++) scanf(\"%d\", &a[i]);\n    int k; scanf(\"%d\", &k);\n    // Print window maxima.\n    return 0;\n}\n"},
  [{"label":"standard","stdin":"8\n1 3 -1 -3 5 3 6 7\n3\n","expected":"3 3 5 5 6 7\n","hidden":False},{"label":"window one","stdin":"4\n4 2 12 3\n1\n","expected":"4 2 12 3\n","hidden":True}], approach="Use a deque of indices with values in decreasing order; evict indices outside the window."),
 "prefix-range-sum": _p("prefix-range-sum","dsa","Instant Range Sum","easy","Answer many range-total queries over daily sales without rescanning each range.","Read n, an integer array, q and q pairs l r (inclusive, zero-based). Print each range sum on its own line.",["Arrays","Indexing"],["Prefix sums","Precomputation"],
  {"python":"n = int(input())\na = list(map(int, input().split()))\nq = int(input())\n# Read q ranges and print each sum.\n","c":"#include <stdio.h>\nint main(void) {\n    int n; scanf(\"%d\", &n); long long a[200000];\n    for (int i=0;i<n;i++) scanf(\"%lld\", &a[i]);\n    int q; scanf(\"%d\", &q);\n    // Answer each inclusive range query.\n    return 0;\n}\n"},
  [{"label":"multiple ranges","stdin":"5\n2 4 6 8 10\n3\n0 2\n1 3\n2 4\n","expected":"12\n18\n24\n","hidden":False},{"label":"single index","stdin":"3\n-2 5 9\n1\n1 1\n","expected":"5\n","hidden":True}], approach="Build prefix[0]=0 and prefix[i+1]=prefix[i]+a[i]; answer l..r as prefix[r+1]-prefix[l]."),
 "lower-bound": _p("lower-bound","dsa","Product Price Lower Bound","easy","Find the first product price that is at least a customer's budget threshold.","Given n sorted integers and target x, print the first index i with a[i] >= x, or -1. Input: n, array, target.",["Sorted arrays","Binary search"],["Binary search","Lower bound"],
  {"python":"n = int(input())\na = list(map(int, input().split()))\nx = int(input())\n# Print lower-bound index or -1.\n","c":"#include <stdio.h>\nint main(void) {\n    int n; scanf(\"%d\", &n); int a[200000];\n    for (int i=0;i<n;i++) scanf(\"%d\", &a[i]);\n    int x; scanf(\"%d\", &x);\n    // Print lower-bound index or -1.\n    return 0;\n}\n"},
  [{"label":"exact","stdin":"5\n1 3 5 7 9\n5\n","expected":"2\n","hidden":False},{"label":"duplicates","stdin":"6\n1 2 2 2 4 8\n2\n","expected":"1\n","hidden":True},{"label":"above range","stdin":"3\n2 4 6\n8\n","expected":"-1\n","hidden":True}], approach="Binary search the first position where the predicate a[i] >= x becomes true."),
 "autocomplete": _p("autocomplete","frontend","Product Search Autocomplete","easy","Power a product search box with predictable matching and ranking.","Read JSON containing products (array of strings) and query. Print JSON array of case-insensitive prefix matches, sorted alphabetically. Implement the filter without mutating the source list.",["JavaScript arrays","String methods","JSON"],["Filtering","Pure functions"],
  {"javascript":"const fs = require('fs');\nconst { products, query } = JSON.parse(fs.readFileSync(0, 'utf8'));\n// Print JSON array of prefix matches.\n","python":"import json, sys\ndata = json.load(sys.stdin)\n# Print JSON array of prefix matches.\n"},
  [{"label":"prefix match","stdin":"{\"products\":[\"Phone\",\"Photo\",\"Laptop\",\"phone case\"],\"query\":\"pho\"}","expected":"[\"Phone\",\"Photo\",\"phone case\"]\n","hidden":False},{"label":"case insensitive","stdin":"{\"products\":[\"Apple\",\"Apricot\",\"Banana\"],\"query\":\"AP\"}","expected":"[\"Apple\",\"Apricot\"]\n","hidden":True}], approach="Normalize the query and candidates for prefix comparison, preserve original strings and sort the result."),
 "rate-limiter": _p("rate-limiter","api","API Sliding Window Rate Limiter","medium","Protect a public API from bursts while allowing a bounded number of requests per time window.","Read JSON with limit, window and timestamps (ascending). For each timestamp, print 1 if accepted and 0 if rejected. Rejected requests do not consume quota; timestamps are milliseconds.",["Queues","Time windows","API request lifecycle"],["Sliding window","Queue"],
  {"python":"import json, sys\ndata = json.load(sys.stdin)\n# Print a JSON array of 1/0 decisions.\n"},
  [{"label":"burst","stdin":"{\"limit\":2,\"window\":1000,\"timestamps\":[0,100,200,1100,1200]}","expected":"[1,1,0,1,1]\n","hidden":False},{"label":"boundary","stdin":"{\"limit\":1,\"window\":500,\"timestamps\":[0,499,500,501]}","expected":"[1,0,1,0]\n","hidden":True}], approach="Keep accepted timestamps in a queue; evict timestamps where now-oldest >= window, then admit if below limit."),
 "ml-f1": _p("ml-f1","ml","Fraud Model F1 Score","easy","Compare a fraud classifier using a metric that balances precision and recall.","Read JSON with true_positive, false_positive and false_negative. Print F1 score to four decimal places; return 0.0000 when denominator is zero.",["Python dictionaries","Precision","Recall"],["Metric computation","Classification evaluation"],
  {"python":"import json, sys\nd = json.load(sys.stdin)\n# Print F1 score with four decimals.\n"},
  [{"label":"balanced","stdin":"{\"true_positive\":8,\"false_positive\":2,\"false_negative\":2}","expected":"0.8000\n","hidden":False},{"label":"no positives","stdin":"{\"true_positive\":0,\"false_positive\":0,\"false_negative\":0}","expected":"0.0000\n","hidden":True}], approach="Compute precision=TP/(TP+FP), recall=TP/(TP+FN), then harmonic mean 2PR/(P+R)."),
 "rag-recall": _p("rag-recall","rag","RAG Retrieval Recall@K","medium","Measure whether a documentation retriever returns the passages needed to answer user questions.","Read JSON with relevant (array of document IDs) and retrieved (ranked array). Print recall@k as a four-decimal fraction: count of relevant IDs in retrieved divided by relevant count. Empty relevant set returns 0.",["Sets","Retrieval metrics","Ranking"],["Information retrieval","Recall@K"],
  {"python":"import json, sys\nd = json.load(sys.stdin)\n# Print recall@k to four decimal places.\n"},
  [{"label":"partial recall","stdin":"{\"relevant\":[\"a\",\"b\",\"c\"],\"retrieved\":[\"c\",\"x\",\"a\"]}","expected":"0.6667\n","hidden":False},{"label":"empty gold set","stdin":"{\"relevant\":[],\"retrieved\":[\"a\"]}","expected":"0.0000\n","hidden":True}], approach="Use set intersection to count relevant retrieved documents; divide by the total relevant set size."),
 "agent-permissions": _p("agent-permissions","agents","Permission-Aware Tool Router","medium","Prevent an AI research agent from invoking tools outside its granted capabilities.","Read JSON with allowed and requested arrays of tool names. Print JSON booleans for each request in original order, true only when the tool is allowed.",["Python sets","Agent tools","Least privilege"],["Allowlist authorization","Capability security"],
  {"python":"import json, sys\nd = json.load(sys.stdin)\n# Print a JSON array of permission decisions.\n"},
  [{"label":"mixed permissions","stdin":"{\"allowed\":[\"search\",\"read_file\"],\"requested\":[\"search\",\"shell\",\"read_file\"]}","expected":"[true,false,true]\n","hidden":False},{"label":"empty allowlist","stdin":"{\"allowed\":[],\"requested\":[\"search\"]}","expected":"[false]\n","hidden":True}], approach="Convert the granted capabilities to a set and check membership for each requested tool; default deny."),
 "llm-context-budget": _p("llm-context-budget","llm","LLM Context Budget Planner","medium","Fit retrieved passages and system instructions inside a model's context window.","Read JSON with context_limit, system_tokens, reserved_output and chunk_tokens. Print the maximum number of complete chunks that fit without exceeding the context limit.",["Integer arithmetic","LLM context windows"],["Budget allocation","Greedy packing"],
  {"python":"import json, sys\nd = json.load(sys.stdin)\n# Print the number of complete chunks that fit.\n"},
  [{"label":"basic budget","stdin":"{\"context_limit\":1000,\"system_tokens\":100,\"reserved_output\":200,\"chunk_tokens\":[300,250,200,100]}","expected":"2\n","hidden":False},{"label":"nothing fits","stdin":"{\"context_limit\":100,\"system_tokens\":80,\"reserved_output\":30,\"chunk_tokens\":[10]}","expected":"0\n","hidden":True}], approach="Subtract fixed system/output budget, then greedily admit chunks in the given relevance order until the next would exceed the budget."),
 "backend-idempotency": _p("backend-idempotency","backend","Idempotent Payment Request Guard","medium","Avoid duplicate payment processing when clients retry requests after network timeouts.","Read JSON with a list of idempotency keys. Print JSON booleans indicating whether each key is the first occurrence (true) or a duplicate (false). Keys are case-sensitive.",["Hash sets","HTTP retries","Payment state"],["Idempotency","Deduplication"],
  {"python":"import json, sys\nkeys = json.load(sys.stdin)\n# Print one boolean per key.\n"},
  [{"label":"retries","stdin":"[\"pay-1\",\"pay-2\",\"pay-1\",\"pay-3\",\"pay-2\"]","expected":"[true,true,false,true,false]\n","hidden":False},{"label":"case sensitive","stdin":"[\"A\",\"a\",\"A\"]","expected":"[true,true,false]\n","hidden":True}], approach="Maintain a set of previously seen keys; first insertion succeeds, repeats are rejected."),
 "database-active-orders": _p("database-active-orders","database","Customer Revenue Query","medium","Build a reliable reporting query that summarizes paid order value for active customers.","Use the in-memory customers(id,name,active) and orders(id,customer_id,amount,status) tables. Return one row per active customer with at least one paid order: id, name and total. Sort by customer id ascending. Submit a single SELECT query.",["SQL SELECT","JOIN","GROUP BY","Aggregate functions"],["Filtering","Aggregation","Relational joins"],
  {"sql":"SELECT c.id, c.name, SUM(o.amount) AS total\nFROM customers c\nJOIN orders o ON o.customer_id = c.id\nWHERE c.active = 1 AND o.status = 'paid'\nGROUP BY c.id, c.name\nORDER BY c.id;"},
  [{"label":"active customer totals","stdin":"{\"customers\":[[1,\"Asha\",1],[2,\"Dev\",1],[3,\"Mina\",0]],\"orders\":[[10,1,20,\"paid\"],[11,1,5,\"pending\"],[12,1,15,\"paid\"],[13,2,9,\"paid\"],[14,3,99,\"paid\"]]}","expected":"[{\"id\":1,\"name\":\"Asha\",\"total\":35.0},{\"id\":2,\"name\":\"Dev\",\"total\":9.0}]\n","hidden":False}], approach="Filter active customers and paid orders, join on customer_id, group by customer identity and sum amount."),
 "system-design-chat": _p("system-design-chat","system-design","Reliable Chat Service Architecture","advanced","Design a chat backend that supports real-time delivery, history, offline users and retries.","Submit an architecture JSON document with components, data_stores, delivery_flow, failure_modes, scaling_strategy and tradeoffs. This is an architecture review problem; it is not code-judged.",["HTTP and WebSockets","Databases","Queues","Caching"],["Event-driven architecture","Horizontal scaling","Idempotency"],
  {"python":"# Submit your architecture as JSON in the solution field.\n"}, [], evaluation="architecture", requirements=["WebSocket gateway","Durable message store","Delivery queue/outbox","Per-conversation ordering","Offline delivery and reconnect cursor","Idempotent message IDs","Observability and backpressure"], constraints=["Explain consistency vs availability trade-offs","Include failure recovery","Identify privacy and authorization boundaries"], approach="Separate connection management from durable message persistence and asynchronous delivery; define ordering, idempotency and replay semantics."),
}


EXPECTED_COMPLEXITY = {
 "two-sum":("O(n) average", "O(n)"), "max-subarray":("O(n)","O(1)"),
 "sliding-window-max":("O(n)","O(k)"), "prefix-range-sum":("O(n + q)","O(n)"),
 "lower-bound":("O(log n)","O(1)"), "reverse-linked-list":("O(n)","O(1)"),
 "valid-parentheses":("O(n)","O(n)"), "printer-queue":("O(n²) naive / O(n log n) optimized","O(n)"),
 "tree-level-order":("O(n)","O(n)"), "graph-bfs":("O(V + E)","O(V)"),
 "climbing-stairs":("O(n)","O(1)"), "next-greater":("O(n)","O(n)"),
 "two-pointer-pair":("O(n)","O(1)"), "debug-kadane":("O(n)","O(1)"),
 "graph-shortest-path":("O((V + E) log V)","O(V + E)"), "string-anagram":("O(n)","O(1) alphabet / O(k)"),
 "merge-sort":("O(n log n)","O(n)"), "recursion-grid-paths":("O(R*C) with memoization","O(R*C)"),
 "greedy-intervals":("O(n log n)","O(n)"), "linked-list-cycle":("O(n)","O(1)"),
 "bst-validation":("O(n)","O(h)"), "dsu-components":("O((V+E) α(V))","O(V)"),
 "bit-count":("O(number of set bits)","O(1)"), "lcs-length":("O(m*n)","O(min(m,n)) optimized"),
 "ship-capacity":("O(n log(sum(weights)))","O(1)"), "trie-prefix-count":("O(total characters)","O(total characters)"),
 "heap-priority":("O(n log n)","O(n)"), "graph-dfs":("O(V + E)","O(V)"),
 "kruskal-mst":("O(E log E)","O(V)"), "quick-sort":("O(n log n) average","O(log n) stack average"),
 "infix-postfix":("O(n)","O(n)"), "coin-change-min":("O(amount * n)","O(amount)"),
 "huffman-cost":("O(n log n)","O(n)"),
 "database-active-orders":("O(n log n) or index-assisted","O(n) result"),
}

def _static_review(problem_id: str, code: str, language: str, approach: str, explanation: str, cases: list[dict[str, Any]], pattern_verified: bool=False) -> dict[str, Any]:
    problem=PROBLEMS[problem_id]
    track_id=problem["track_id"]
    target_time,target_space=EXPECTED_COMPLEXITY.get(problem_id,("problem-dependent","problem-dependent"))
    source=code.lower(); lines=code.splitlines(); nonempty=[line for line in lines if line.strip()]
    nested=bool(re.search(r"for\s+[^\n]+:\s*\n\s{4,}for\s+",code)) or bool(re.search(r"for\s*\([^\n]+\)\s*\{[^}]{0,300}for\s*\(",code,re.S))
    hash_pattern=any(token in source for token in ("dict(","{}","unordered_map","hashmap","hash_map","set(","defaultdict"))
    deque_pattern=any(token in source for token in ("deque","priorityqueue","priority_queue"))
    binary_pattern=any(token in source for token in ("mid =","mid=","binary_search","lower_bound"))
    sort_pattern=any(token in source for token in ("sort(","sorted(","qsort("))
    if problem_id=="two-sum": time_score=14 if hash_pattern and not nested else 5 if nested else 10
    elif problem_id in {"lower-bound","graph-shortest-path","ship-capacity"}: time_score=14 if binary_pattern or deque_pattern or "heapq" in source or "priority_queue" in source else 8
    elif problem_id in {"sliding-window-max","next-greater","graph-bfs","graph-dfs","reverse-linked-list","max-subarray","debug-kadane","prefix-range-sum","climbing-stairs","linked-list-cycle","bit-count"}: time_score=14 if not nested or problem_id=="bit-count" and "&=" in source else 6
    elif problem_id in {"string-anagram","string-anagram"}: time_score=14 if hash_pattern or "counter(" in source or "freq[" in source else 8
    elif problem_id in {"merge-sort","quick-sort"}: time_score=14 if "sort" in source or "merge" in source or "partition" in source else 7
    elif problem_id in {"recursion-grid-paths","coin-change-min","lcs-length"}: time_score=14 if "memo" in source or "dp" in source else 6
    elif problem_id in {"greedy-intervals","kruskal-mst","huffman-cost"}: time_score=14 if sort_pattern or "heap" in source or "heapq" in source else 7
    elif problem_id in {"bst-validation"}: time_score=14 if "lower" in source and "upper" in source else 8
    elif problem_id in {"dsu-components"}: time_score=14 if "union" in source and "find" in source else 8
    elif problem_id in {"trie-prefix-count"}: time_score=14 if "trie" in source or "children" in source else 8
    elif problem_id in {"heap-priority"}: time_score=14 if "heap" in source or "sift" in source else 8
    elif problem_id=="database-active-orders": time_score=13 if "group by" in source and "join" in source else 8
    else: time_score=12 if not nested else 7
    if target_space in {"O(1)","O(1) extra"}:
        space_score=10 if not hash_pattern and not deque_pattern and "[200000]" not in source else 7
    elif target_space in {"O(n)","O(V)","O(V + E)","O(k)","O(R*C)"}:
        space_score=10 if hash_pattern or deque_pattern or "visited" in source or "queue" in source or "stack" in source or "memo" in source or "dp" in source else 7
    else: space_score=8
    quality=10
    long_lines=sum(1 for line in lines if len(line)>120)
    if long_lines: quality-=min(3,long_lines)
    if not any(token in source for token in ("#","//","/*")): quality-=1
    if language=="python" and not any(token in source for token in ("def ","class ")) and problem_id not in {"two-sum","lower-bound","prefix-range-sum"}: quality-=1
    if len(nonempty)<3: quality-=2
    if re.search(r"\b(pass|todo|implement here)\b",source): quality-=2
    quality=max(0,quality)
    pattern_text=" ".join(str(item).lower() for item in problem.get("patterns",[]))
    approach_text=approach.lower()
    signals=("hash","map","complement","frequency","two pointer","sliding window","prefix","monotonic","binary","dfs","bfs","heap","union","find","memo","dynamic programming"," dp","greedy","merge","quick sort","trie","stack","queue","dijkstra","huffman","partition","shunting-yard","token bucket","idempotency","cursor","normalization","transaction","recall","rerank","embedding","chunk","tool","permission","retry","backoff","architecture","trade-off","scaling","cache","index","precision","recall","f1","token budget","context window")
    pattern_matches=sum(1 for signal in signals if signal in approach_text)
    named_pattern=any(part.strip() and len(part.strip())>3 and part.strip() in approach_text for part in re.split(r"[,/;]",pattern_text))
    if track_id=="dsa":
        approach_score=10 if pattern_verified or (named_pattern and len(approach_text)>=12) or pattern_matches>=2 and len(approach_text)>=20 else 7 if pattern_matches>=1 and len(approach_text)>=8 else 3 if len(approach_text)>=35 else 0
    else:
        approach_score=15 if pattern_verified or (pattern_matches>=2 and len(approach_text)>=60) else 10 if (named_pattern or pattern_matches>=1) and len(approach_text)>=30 else 5 if len(approach_text)>=40 else 0
    architecture_signals=sum(1 for condition in (
        bool(re.search(r"\b(def |class |function |interface |type )",source)),
        bool(re.search(r"\b(try:|try\s*\{|except |catch\s*\()",source)),
        bool(re.search(r"\b(validate|validation|schema|constraint|guard|assert)\b",source)),
        bool(re.search(r"\b(module|service|repository|controller|router|handler)\b",source)),
        bool(re.search(r"\b(test|assert|pytest|unittest)\b",source)),
    ) if condition)
    architecture_score=min(15,architecture_signals*3)
    explanation_score=min(5,(2 if len(approach.strip())>=20 else 0)+(3 if len(explanation.strip())>=40 else 0))
    hidden=[case for case in cases if case.get("hidden")]
    hidden_pass=sum(1 for case in hidden if case.get("passed"))
    visible=[case for case in cases if not case.get("hidden")]
    visible_pass=sum(1 for case in visible if case.get("passed"))
    pass_ratio=sum(1 for case in cases if case.get("passed"))/max(1,len(cases))
    coverage_basis=hidden if hidden else visible
    coverage_pass=hidden_pass if hidden else visible_pass
    coverage_ratio=coverage_pass/max(1,len(coverage_basis))
    if track_id=="dsa":
        dimensions=[
          {"name":"Correctness","earned":round(35*pass_ratio),"max":35,"note":"Execution-derived visible and hidden correctness."},
          {"name":"Test coverage","earned":round(20*coverage_ratio),"max":20,"note":"Execution-derived hidden edge-case coverage."},
          {"name":"Time complexity","earned":time_score,"max":15,"note":f"Static heuristic; expected target {target_time}."},
          {"name":"Space complexity","earned":space_score,"max":10,"note":f"Static heuristic; expected target {target_space}."},
          {"name":"Approach selection","earned":approach_score,"max":10,"note":"Pattern and written-reasoning heuristic; a verified pattern discovery earns full credit."},
          {"name":"Code quality","earned":round(quality/2),"max":5,"note":"Static readability checks; not a full linter."},
          {"name":"Explanation","earned":explanation_score,"max":5,"note":"Based on the submitted approach and explanation."},
        ]
    else:
        dimensions=[
          {"name":"Functional correctness","earned":round(25*pass_ratio),"max":25,"note":"Execution-derived visible and hidden correctness."},
          {"name":"Problem-solving approach","earned":approach_score,"max":15,"note":"Pattern choice and engineering reasoning heuristic."},
          {"name":"Performance and optimization","earned":time_score,"max":15,"note":f"Static heuristic; expected target {target_time}."},
          {"name":"Architecture and design","earned":architecture_score,"max":15,"note":"Static structure, validation, separation and testing signals."},
          {"name":"Code quality","earned":quality,"max":10,"note":"Static readability checks; not a full linter."},
          {"name":"Testing and reliability","earned":round(10*coverage_ratio),"max":10,"note":"Execution-derived hidden edge-case coverage."},
          {"name":"Explanation and reasoning","earned":explanation_score*2,"max":10,"note":"Based on submitted reasoning and explanation."},
        ]
    return {"score":sum(item["earned"] for item in dimensions),"functional_score":round(100*pass_ratio),"dimensions":dimensions,"time_complexity":target_time,"space_complexity":target_space,"method":"static-heuristics","confidence":"low-to-medium","pattern_verified":pattern_verified}


def _evaluate_submission(problem_id: str, code: str, language: str, approach: str, explanation: str, cases: list[dict[str, Any]], pattern_verified: bool=False) -> dict[str, Any]:
    evaluation=_static_review(problem_id,code,language,approach,explanation,cases,pattern_verified)
    try:
        from app.llm import complete_json, model_is_configured
        if model_is_configured():
            problem=PROBLEMS[problem_id]
            dsa=problem["track_id"]=="dsa"
            prompt=("Review a DSA solution. Execution correctness and hidden test coverage are fixed; score only time_score 0-15, space_score 0-10, approach_score 0-10, code_quality_score 0-5 and explanation_score 0-5. Do not claim unperformed tests. Return JSON with those fields, time_complexity, space_complexity, strengths, improvements, recommended_approach and confidence.") if dsa else ("Review an engineering solution. Execution correctness and hidden test coverage are fixed; score only approach_score 0-15, performance_score 0-15, architecture_score 0-15, code_quality_score 0-10 and explanation_score 0-10. Do not claim unperformed tests. Return JSON with those fields, time_complexity, space_complexity, strengths, improvements, recommended_approach and confidence.")
            reviewed=complete_json(prompt,json.dumps({"track":problem["track_id"],"problem":problem["title"],"statement":problem["statement"],"expected_complexity":EXPECTED_COMPLEXITY.get(problem_id),"language":language,"code":code[:12000],"approach":approach[:3000],"explanation":explanation[:3000],"pattern_verified":pattern_verified,"test_results":[{"label":c.get("label"),"passed":c.get("passed"),"hidden":c.get("hidden")} for c in cases]},ensure_ascii=False),max_tokens=900)
            maxima={"time_score":15,"space_score":10,"approach_score":10 if dsa else 15,"performance_score":15,"architecture_score":15,"code_quality_score":5 if dsa else 10,"explanation_score":5 if dsa else 10}
            for key,maximum in maxima.items():
                value=reviewed.get(key)
                if isinstance(value,(int,float)): reviewed[key]=max(0,min(maximum,round(value)))
            replacements={"Time complexity":"time_score","Space complexity":"space_score","Approach selection":"approach_score","Problem-solving approach":"approach_score","Performance and optimization":"performance_score","Architecture and design":"architecture_score","Code quality":"code_quality_score","Explanation":"explanation_score","Explanation and reasoning":"explanation_score"}
            for dimension in evaluation["dimensions"]:
                key=replacements.get(dimension["name"])
                if key in reviewed:
                    earned=reviewed[key]
                    if dimension["name"] in {"Explanation","Explanation and reasoning"} and not dsa: earned=reviewed[key]
                    dimension["earned"]=earned
                    if dimension["name"] in {"Time complexity","Performance and optimization"}: dimension["note"]=str(reviewed.get("time_complexity",dimension["note"]))[:120]
                    elif dimension["name"]=="Space complexity": dimension["note"]=str(reviewed.get("space_complexity",dimension["note"]))[:120]
                    else: dimension["note"]="Configured model advisory; execution-derived correctness remains authoritative."
            evaluation["score"]=sum(item["earned"] for item in evaluation["dimensions"])
            evaluation["time_complexity"]=str(reviewed.get("time_complexity",evaluation["time_complexity"]))[:120]
            evaluation["space_complexity"]=str(reviewed.get("space_complexity",evaluation["space_complexity"]))[:120]
            evaluation["method"]="execution-tests-plus-configured-model-advisory"
            evaluation["ai_review"]={"strengths":reviewed.get("strengths",[])[:8],"improvements":reviewed.get("improvements",[])[:8],"recommended_approach":str(reviewed.get("recommended_approach",""))[:2000],"confidence":reviewed.get("confidence","medium") if reviewed.get("confidence") in {"low","medium","high"} else "medium"}
    except Exception:
        # Functional tests remain authoritative; optional model failure never blocks a valid submission.
        pass
    return evaluation


# Additional DSA foundations: linked lists, stacks, queues, trees, graphs and DP.
PROBLEMS.update({
 "reverse-linked-list": _p("reverse-linked-list","dsa","Browser History Reversal","easy","Reverse a singly linked history chain when a user navigates backward through a stored sequence.","Read n followed by n integer values representing linked-list node data. Reverse the singly linked list and print node values from the new head. Input/output use values so the judge can validate pointer order.",["Pointers/references","Singly linked lists","Iteration"],["Pointer reversal","Three-pointer technique"],
  {"python":"class Node:\n    def __init__(self, value, next_node=None):\n        self.value = value\n        self.next = next_node\n\nn = int(input())\nvalues = list(map(int, input().split()))\n# Build and reverse the linked list; print its values.\n","c":"#include <stdio.h>\n#include <stdlib.h>\ntypedef struct Node { int value; struct Node *next; } Node;\nint main(void) {\n    int n; scanf(\"%d\", &n); Node *head=NULL, *tail=NULL;\n    for(int i=0;i<n;i++){ int x; scanf(\"%d\", &x); Node *p=malloc(sizeof(Node)); p->value=x; p->next=NULL; if(tail) tail->next=p; else head=p; tail=p; }\n    // Reverse links and print the new list.\n    return 0;\n}\n"},
  [{"label":"multiple nodes","stdin":"5\n1 2 3 4 5\n","expected":"5 4 3 2 1\n","hidden":False},{"label":"single node","stdin":"1\n9\n","expected":"9\n","hidden":True},{"label":"empty list","stdin":"0\n\n","expected":"\n","hidden":True}], approach="Maintain previous, current and next pointers; redirect current.next to previous before advancing."),
 "valid-parentheses": _p("valid-parentheses","dsa","Expression Bracket Validator","easy","Validate nested expressions before a query or formula is passed to an interpreter.","Read one line containing only (), [] and {}. Print YES if every opening bracket is closed in the correct order; otherwise print NO.",["Strings","Stack operations"],["Stack","Matching pairs"],
  {"python":"s = input().strip()\n# Use a stack to validate bracket order.\n","c":"#include <stdio.h>\n#include <string.h>\nint main(void) { char s[200005]; if(!fgets(s,sizeof(s),stdin)) return 0; char st[200005]; int top=0;\n    // Validate matching brackets using a stack.\n    return 0; }\n"},
  [{"label":"nested","stdin":"{[()]}\n","expected":"YES\n","hidden":False},{"label":"wrong order","stdin":"([)]\n","expected":"NO\n","hidden":True},{"label":"unclosed","stdin":"((\n","expected":"NO\n","hidden":True}], approach="Push opening brackets; for each closer, require the matching opener at the top of the stack."),
 "printer-queue": _p("printer-queue","dsa","Printer Job Scheduler","medium","Simulate a printer that always processes the highest-priority waiting document first.","Read n, n priorities (0–9), and target index. The printer prints the highest priority job currently in the queue; equal priorities preserve FIFO. Print the one-based print order of the target job.",["Queue","Arrays","Simulation"],["Queue","Priority selection"],
  {"python":"from collections import deque\nn = int(input())\npriorities = list(map(int, input().split()))\ntarget = int(input())\n# Simulate the printer queue and print the target job's order.\n","c":"#include <stdio.h>\nint main(void){ int n; scanf(\"%d\",&n); int p[10000],q[10000],front=0,rear=0; for(int i=0;i<n;i++){scanf(\"%d\",&p[i]);q[rear++]=i;} int target; scanf(\"%d\",&target);\n    // Simulate FIFO queue with maximum-priority selection.\n    return 0; }\n"},
  [{"label":"mixed priority","stdin":"4\n2 1 3 2\n2\n","expected":"3\n","hidden":False},{"label":"first job waits","stdin":"5\n1 1 9 1 1\n0\n","expected":"5\n","hidden":True}], approach="Keep a FIFO queue of indices and a priority multiset; rotate when a higher priority remains, otherwise print."),
 "tree-level-order": _p("tree-level-order","dsa","File Explorer Hierarchy Traversal","medium","Traverse a hierarchical folder tree level by level to display a breadth-first outline.","Input n followed by n level-order node values; -1 represents a missing child. Print the non-null node values in level-order traversal separated by spaces.",["Binary trees","Queues","Tree representation"],["Breadth-first search","Queue"],
  {"python":"from collections import deque\nn = int(input())\nvalues = list(map(int, input().split()))\n# Build the binary tree and print level-order traversal.\n","c":"#include <stdio.h>\nint main(void){ int n; scanf(\"%d\",&n); int a[200000],q[200000]; for(int i=0;i<n;i++) scanf(\"%d\",&a[i]);\n    // Traverse the level-order array representation, skipping -1 nodes.\n    return 0; }\n"},
  [{"label":"complete tree","stdin":"7\n1 2 3 4 5 6 7\n","expected":"1 2 3 4 5 6 7\n","hidden":False},{"label":"missing children","stdin":"7\n1 2 3 -1 5 -1 7\n","expected":"1 2 3 5 7\n","hidden":True}], approach="Use a queue; dequeue a node, output it, and enqueue each existing child."),
 "graph-bfs": _p("graph-bfs","dsa","City Route Reachability","medium","Explore a road network from a starting city and list cities in breadth-first order.","Read n and m, then m undirected edges (u v), then a start vertex. Vertices are 0-indexed. Visit neighbors in ascending order and print BFS order. Only reachable vertices are printed.",["Graph representation","Queues","Visited set"],["BFS","Adjacency lists"],
  {"python":"from collections import deque\nn, m = map(int, input().split())\ngraph = [[] for _ in range(n)]\nfor _ in range(m):\n    u, v = map(int, input().split())\n    graph[u].append(v); graph[v].append(u)\nstart = int(input())\n# Run BFS with neighbors in ascending order.\n","c":"#include <stdio.h>\nint main(void){ int n,m; scanf(\"%d %d\",&n,&m); int g[1000][1000]={0};\n    for(int i=0;i<m;i++){int u,v;scanf(\"%d %d\",&u,&v);g[u][v]=g[v][u]=1;} int start;scanf(\"%d\",&start);\n    // Run BFS; visit neighbors in ascending order.\n    return 0; }\n"},
  [{"label":"connected graph","stdin":"5 5\n0 1\n0 2\n1 3\n2 4\n3 4\n0\n","expected":"0 1 2 3 4\n","hidden":False},{"label":"disconnected graph","stdin":"5 2\n0 1\n3 4\n3\n","expected":"3 4\n","hidden":True}], approach="Use a FIFO queue and mark vertices visited when enqueued to prevent duplicates."),
 "climbing-stairs": _p("climbing-stairs","dsa","Escalator Route Counter","easy","Count the number of ways a user can reach the top by taking one or two steps at a time.","Read n and print the number of distinct ways to reach step n when each move is 1 or 2 steps. n is between 0 and 90.",["Recursion","Arrays","Dynamic programming"],["DP","Fibonacci state transition"],
  {"python":"n = int(input())\n# Compute the number of distinct ways using O(1) extra space.\n","c":"#include <stdio.h>\nint main(void){ int n; scanf(\"%d\",&n);\n    // Use an iterative DP recurrence.\n    return 0; }\n"},
  [{"label":"five steps","stdin":"5\n","expected":"8\n","hidden":False},{"label":"zero steps","stdin":"0\n","expected":"1\n","hidden":True},{"label":"one step","stdin":"1\n","expected":"1\n","hidden":True}], approach="dp[n]=dp[n-1]+dp[n-2], with dp[0]=dp[1]=1; keep only the previous two states."),
 "next-greater": _p("next-greater","dsa","Next Greater Price Alert","medium","For each stock price, find the next later price that is higher.","Read n and n integers. For each position print the first strictly greater value to its right, or -1 if none exists.",["Arrays","Stacks","Monotonic structures"],["Monotonic stack","Next greater element"],
  {"python":"n = int(input())\na = list(map(int, input().split()))\n# Print the next greater element for each position.\n","c":"#include <stdio.h>\nint main(void){ int n; scanf(\"%d\",&n); int a[200000],st[200000],ans[200000]; for(int i=0;i<n;i++)scanf(\"%d\",&a[i]);\n    // Use a monotonic stack of indices.\n    return 0; }\n"},
  [{"label":"standard","stdin":"4\n4 5 2 25\n","expected":"5 25 25 -1\n","hidden":False},{"label":"descending","stdin":"4\n9 7 5 3\n","expected":"-1 -1 -1 -1\n","hidden":True}], approach="Scan from right to left; pop stack values <= current, then the top is the next greater candidate."),
 "two-pointer-pair": _p("two-pointer-pair","dsa","Sorted Inventory Pair","easy","Check whether two sorted inventory values meet an exact combined capacity.","Given n sorted integers and target, print YES if two distinct values sum to target; otherwise NO.",["Sorted arrays","Two pointers"],["Two pointers","Converging pointers"],
  {"python":"n = int(input())\na = list(map(int, input().split()))\ntarget = int(input())\n# Print YES or NO.\n","c":"#include <stdio.h>\nint main(void){ int n; scanf(\"%d\",&n); int a[200000]; for(int i=0;i<n;i++)scanf(\"%d\",&a[i]); int target; scanf(\"%d\",&target);\n    // Use left and right pointers.\n    return 0; }\n"},
  [{"label":"pair exists","stdin":"6\n1 2 4 6 8 9\n10\n","expected":"YES\n","hidden":False},{"label":"no pair","stdin":"4\n1 2 3 4\n20\n","expected":"NO\n","hidden":True}], approach="Start at both ends; move left when sum is too small and right when sum is too large."),
})


PROBLEMS.update({
 "debug-kadane": _p("debug-kadane","dsa","Debug the Profit Analyzer","medium","A trading analytics service under-reports the best contiguous profit window.","The starter implementation contains a logic defect. Find and fix it so the maximum non-empty contiguous subarray sum is printed for every valid input.",["Arrays","Subarrays","Kadane's algorithm"],["Debugging","Dynamic programming"],
  {"python":"n = int(input())\na = list(map(int, input().split()))\ncurrent = a[0]\nbest = a[0]\nfor x in a[1:]:\n    current = max(x, current)  # BUG: should consider extending the previous subarray\n    best = max(best, current)\nprint(best)\n","c":"#include <stdio.h>\nint main(void){int n;scanf(\"%d\",&n);long long x,current,best;scanf(\"%lld\",&current);best=current;for(int i=1;i<n;i++){scanf(\"%lld\",&x);current=(x>current?x:current); /* BUG: extension term missing */ if(current>best)best=current;}printf(\"%lld\\n\",best);return 0;}\n"},
  [{"label":"mixed sequence","stdin":"9\n-2 1 -3 4 -1 2 1 -5 4\n","expected":"6\n","hidden":False},{"label":"negative sequence","stdin":"4\n-8 -3 -6 -2\n","expected":"-2\n","hidden":True}], approach="The recurrence must compare starting fresh at x with extending the previous best-ending-here sum."),
 "graph-shortest-path": _p("graph-shortest-path","dsa","City Navigation Engine · Boss Challenge","advanced","Find the minimum travel cost between two locations in a weighted road network.","Given an undirected weighted graph with non-negative edge weights, find the shortest distance from source to target. Input: n m, then m edges u v w, then source target. Print -1 if unreachable.",["Graphs","Adjacency lists","Priority queues","Greedy algorithms"],["Dijkstra","Shortest path"],
  {"python":"import heapq\nn, m = map(int, input().split())\ng = [[] for _ in range(n)]\nfor _ in range(m):\n    u, v, w = map(int, input().split())\n    g[u].append((v,w)); g[v].append((u,w))\ns, t = map(int, input().split())\n# Implement Dijkstra and print shortest distance or -1.\n","c":"#include <stdio.h>\n#include <limits.h>\nint main(void){int n,m;scanf(\"%d %d\",&n,&m);int w[500][500];for(int i=0;i<n;i++)for(int j=0;j<n;j++)w[i][j]=(i==j?0:INT_MAX);for(int i=0;i<m;i++){int u,v,x;scanf(\"%d %d %d\",&u,&v,&x);w[u][v]=w[v][u]=x;}int s,t;scanf(\"%d %d\",&s,&t);\n    // Implement Dijkstra for non-negative weights.\n    return 0;}\n"},
  [{"label":"small road map","stdin":"5 6\n0 1 4\n0 2 1\n2 1 2\n1 3 1\n2 3 5\n3 4 3\n0 4\n","expected":"7\n","hidden":False},{"label":"unreachable","stdin":"4 2\n0 1 3\n2 3 2\n0 3\n","expected":"-1\n","hidden":True}], approach="Use a min-priority queue; relax edges when a shorter path is found. Ignore stale queue entries."),
})

TOPIC_HIERARCHY = [
 {"id":"arrays","title":"Arrays","concepts":["Traversal","Two Pointers","Sliding Window","Prefix Sum","Kadane's Algorithm","Binary Search","Hashing"],"problem_ids":["two-sum","max-subarray","sliding-window-max","prefix-range-sum","lower-bound","two-pointer-pair","next-greater","debug-kadane"]},
 {"id":"linked-lists","title":"Linked Lists","concepts":["Node structure","Traversal","Pointer reversal","Cycle detection"],"problem_ids":["reverse-linked-list","linked-list-cycle"]},
 {"id":"stacks","title":"Stacks","concepts":["LIFO","Bracket matching","Monotonic stack"],"problem_ids":["valid-parentheses","next-greater"]},
 {"id":"queues","title":"Queues","concepts":["FIFO","Circular queue","Priority scheduling"],"problem_ids":["printer-queue","sliding-window-max"]},
 {"id":"trees","title":"Trees","concepts":["Binary tree","Level-order traversal","BST invariants"],"problem_ids":["tree-level-order","bst-validation"]},
 {"id":"graphs","title":"Graphs","concepts":["Adjacency list","BFS","DFS","Shortest paths","Connectivity"],"problem_ids":["graph-bfs","graph-shortest-path","dsu-components"]},
 {"id":"dynamic-programming","title":"Dynamic Programming","concepts":["State definition","Transition","Memoization"],"problem_ids":["climbing-stairs","max-subarray"]},
 {"id":"patterns","title":"Problem-Solving Patterns","concepts":["Hashing","Two Pointers","Sliding Window","Prefix Sum","Monotonic Stack","Binary Search","Greedy","DP"],"problem_ids":["two-sum","two-pointer-pair","sliding-window-max","prefix-range-sum","next-greater","lower-bound","climbing-stairs"]},
]


APPROACH_COMPARISONS = {
 "two-sum":[{"name":"Brute force","time":"O(n²)","space":"O(1)","tradeoff":"Simple, but checks every pair."},{"name":"Hash map","time":"O(n) average","space":"O(n)","tradeoff":"Single pass with expected constant-time complement lookup."}],
 "max-subarray":[{"name":"Brute force","time":"O(n²) or O(n³)","space":"O(1)","tradeoff":"Enumerates ranges; useful as a small-input oracle."},{"name":"Kadane","time":"O(n)","space":"O(1)","tradeoff":"Maintains the best subarray ending at each position."}],
 "merge-sort":[{"name":"Insertion sort","time":"O(n²)","space":"O(1)","tradeoff":"Simple for tiny or nearly sorted arrays."},{"name":"Merge sort","time":"O(n log n)","space":"O(n)","tradeoff":"Predictable worst-case time and stable merging."}],
 "greedy-intervals":[{"name":"Brute-force subsets","time":"O(2^n)","space":"O(n)","tradeoff":"Explores every possible schedule."},{"name":"Earliest finish greedy","time":"O(n log n)","space":"O(n)","tradeoff":"Optimal for unweighted interval scheduling."}],
 "sliding-window-max":[{"name":"Repeated scan","time":"O(nk)","space":"O(1)","tradeoff":"Easy to reason about but slow for large windows."},{"name":"Monotonic deque","time":"O(n)","space":"O(k)","tradeoff":"Each index enters and leaves the deque at most once."}],
 "prefix-range-sum":[{"name":"Scan every range","time":"O(nq)","space":"O(1)","tradeoff":"No preprocessing, expensive repeated queries."},{"name":"Prefix sums","time":"O(n+q)","space":"O(n)","tradeoff":"One preprocessing pass and constant-time range answers."}],
 "graph-dfs":[{"name":"BFS","time":"O(V+E)","space":"O(V)","tradeoff":"Explores breadth-wise and finds shortest unweighted paths."},{"name":"DFS","time":"O(V+E)","space":"O(V)","tradeoff":"Explores one branch deeply before backtracking."}],
 "kruskal-mst":[{"name":"Prim","time":"O(E log V)","space":"O(V+E)","tradeoff":"Grows one connected tree using a priority queue."},{"name":"Kruskal","time":"O(E log E)","space":"O(V)","tradeoff":"Sorts all edges and uses DSU to avoid cycles."}],
 "quick-sort":[{"name":"Merge sort","time":"O(n log n)","space":"O(n)","tradeoff":"Stable and predictable, but needs auxiliary memory."},{"name":"Quick sort","time":"O(n log n) average","space":"O(log n) average","tradeoff":"In-place partitioning with a worst-case O(n²) risk."}],
 "infix-postfix":[{"name":"Repeated precedence scans","time":"O(n²)","space":"O(n)","tradeoff":"Simple but repeatedly searches operators."},{"name":"Shunting-yard stack","time":"O(n)","space":"O(n)","tradeoff":"Each token is pushed and popped at most once."}],
 "coin-change-min":[{"name":"Greedy largest coin","time":"O(n log n)","space":"O(1)","tradeoff":"Fast but not optimal for arbitrary denominations."},{"name":"Dynamic programming","time":"O(amount × n)","space":"O(amount)","tradeoff":"Finds the optimal minimum count for arbitrary denominations."}],
 "huffman-cost":[{"name":"Repeated sorting","time":"O(n² log n)","space":"O(n)","tradeoff":"Simple but repeatedly sorts the remaining weights."},{"name":"Min heap","time":"O(n log n)","space":"O(n)","tradeoff":"Efficiently retrieves and reinserts the two smallest weights."}],
}

def visualization_steps(problem_id: str) -> list[dict[str, Any]]:
    samples = {
      "two-sum":[{"step":1,"current":2,"complement":7,"seen":{},"result":"not found; store 2 → 0"},{"step":2,"current":7,"complement":2,"seen":{"2":0},"result":"found index 0; answer [0,1]"}],
      "max-subarray":[{"index":0,"value":-2,"current":-2,"best":-2},{"index":1,"value":1,"current":1,"best":1},{"index":3,"value":4,"current":4,"best":4},{"index":5,"value":2,"current":5,"best":5},{"index":6,"value":1,"current":6,"best":6}],
      "prefix-range-sum":[{"step":1,"action":"build prefix","prefix":[0,2,6,12,20,30]},{"step":2,"query":"[1,3]","calculation":"prefix[4] - prefix[1]","result":18}],
      "lower-bound":[{"lo":0,"hi":6,"mid":3,"value":2,"action":"move hi left"},{"lo":0,"hi":3,"mid":1,"value":2,"action":"move hi left"},{"lo":0,"hi":1,"mid":0,"value":1,"action":"move lo right"},{"lo":1,"hi":1,"result":1}],
      "reverse-linked-list":[{"step":1,"previous":None,"current":1,"next":2,"action":"1.next = null"},{"step":2,"previous":1,"current":2,"next":3,"action":"2.next = 1"},{"step":3,"previous":2,"current":3,"next":None,"action":"3.next = 2"}],
      "valid-parentheses":[{"input":"{","stack":["{"]},{"input":"[","stack":["{","["]},{"input":"]","stack":["{"]},{"input":"}","stack":[]}],
      "greedy-intervals":[{"step":1,"action":"Sort by finish time","order":[[1,3],[2,5],[4,7],[6,9],[8,10]]},{"step":2,"selected":[[1,3]],"action":"Choose earliest finish"},{"step":3,"selected":[[1,3],[4,7]],"action":"Skip overlaps; select next compatible"},{"step":4,"selected":[[1,3],[4,7],[8,10]],"result":3}],
      "graph-bfs":[{"queue":[0],"visited":[0],"output":[],"edges":[[0,1],[0,2],[1,3],[2,4],[3,4]]},{"queue":[1,2],"visited":[0,1,2],"output":[0],"edges":[[0,1],[0,2],[1,3],[2,4],[3,4]]},{"queue":[2,3],"visited":[0,1,2,3],"output":[0,1],"edges":[[0,1],[0,2],[1,3],[2,4],[3,4]]},{"queue":[3,4],"visited":[0,1,2,3,4],"output":[0,1,2],"edges":[[0,1],[0,2],[1,3],[2,4],[3,4]]}],
      "string-anagram":[{"step":1,"normalized_a":"dormitory","normalized_b":"dirtyroom"},{"step":2,"action":"count characters in first string","frequency":{"d":1,"o":2,"r":2,"m":1,"i":1,"t":1,"y":1}},{"step":3,"action":"subtract second string frequencies","result":"all counts are zero"}],
      "merge-sort":[{"range":[0,5],"action":"split"},{"range":[0,2],"action":"sort left half"},{"range":[3,5],"action":"sort right half"},{"action":"merge","result":[-2,1,3,3,5,8]}],
      "recursion-grid-paths":[{"cell":[0,0],"stack":["ways(0,0)"],"action":"branch down/right"},{"cell":[1,1],"stack":["ways(0,0)","ways(1,1)"],"action":"memoize two subpaths"},{"cell":[2,2],"stack":["ways(0,0)","ways(1,1)","ways(2,2)"],"paths":1,"action":"destination base case"},{"result":6,"stack":[],"action":"sum memoized paths"}],
      "linked-list-cycle":[{"slow":0,"fast":1,"action":"advance 1 and 2 links"},{"slow":1,"fast":3,"action":"advance 1 and 2 links"},{"slow":2,"fast":2,"action":"pointers meet; cycle detected"}],
      "bst-validation":[{"node":8,"bounds":[None,None],"action":"root valid"},{"node":3,"bounds":[None,8],"action":"left subtree bound"},{"node":10,"bounds":[8,None],"action":"right subtree bound"},{"node":5,"bounds":[3,6],"action":"check inherited bounds"}],
      "dsu-components":[{"parent":[0,1,2,3,4,5],"action":"initialize singleton sets"},{"edge":[0,1],"parent":[0,0,2,3,4,5]},{"edge":[1,2],"parent":[0,0,0,3,4,5]},{"components":3,"action":"count distinct roots"}],
      "bit-count":[{"value":13,"binary":"1101","count":0},{"value":12,"binary":"1100","count":1},{"value":8,"binary":"1000","count":2},{"value":0,"count":3}],
      "lcs-length":[{"i":1,"j":1,"match":"a","dp":1},{"i":2,"j":2,"match":"c","dp":2},{"i":3,"j":3,"match":"e","dp":3},{"result":3}],
      "ship-capacity":[{"lo":5,"hi":15,"mid":10,"days_needed":2,"action":"reduce upper bound"},{"lo":5,"hi":10,"mid":7,"days_needed":3,"action":"reduce upper bound"},{"lo":5,"hi":7,"mid":6,"days_needed":3,"action":"reduce upper bound"},{"result":6}],
      "trie-prefix-count":[{"prefix":"ca","action":"follow c then a"},{"node":"ca","pass_count":4,"action":"return pass-through count"}],
      "heap-priority":[{"heap":[5,3,0,1,2,5],"action":"max-heap root is 5"},{"output":[5],"action":"extract max"},{"output":[5,5,3,2,1,0],"action":"repeat extraction"}],
      "graph-dfs":[{"stack":[0],"visited":[0],"output":[0],"edges":[[0,1],[0,2],[1,3],[2,4]]},{"stack":[1],"visited":[0,1],"output":[0,1],"edges":[[0,1],[0,2],[1,3],[2,4]]},{"stack":[3],"visited":[0,1,3],"output":[0,1,3],"edges":[[0,1],[0,2],[1,3],[2,4]]},{"stack":[2],"visited":[0,1,2,3],"output":[0,1,3,2],"edges":[[0,1],[0,2],[1,3],[2,4]]}],
      "kruskal-mst":[{"edge":[0,1,1],"accepted":True,"cost":1},{"edge":[1,2,2],"accepted":True,"cost":3},{"edge":[2,3,3],"accepted":True,"cost":6},{"edge":[0,2,8],"accepted":False,"reason":"cycle"},{"total_cost":6}],
      "quick-sort":[{"pivot":4,"left":[2,1,2,-1],"right":[7,9]},{"action":"sort partitions recursively"},{"result":[-1,1,2,2,4,7,9]}],
      "infix-postfix":[{"token":"a","output":"a","stack":[]},{"token":"+","output":"a","stack":["+"]},{"token":"*","output":"a","stack":["+","*"]},{"token":"c","output":"abc","stack":["+","*"]},{"result":"abc*+"}],
      "coin-change-min":[{"amount":0,"dp":0},{"amount":5,"dp":1,"coin":5},{"amount":10,"dp":2,"coin":5},{"amount":11,"dp":3,"coin":1},{"result":3}],
      "huffman-cost":[{"heap":[5,9,12,13],"action":"extract 5 and 9; merge 14","cost":14},{"heap":[12,13,14],"action":"extract 12 and 13; merge 25","cost":39},{"heap":[14,25],"action":"extract 14 and 25; merge 39","cost":78},{"result":78,"action":"total merge cost"}],
      "tree-level-order":[{"queue":[1],"output":[],"edges":[[1,2],[1,3],[2,4],[2,5],[3,6],[3,7]]},{"queue":[2,3],"output":[1],"edges":[[1,2],[1,3],[2,4],[2,5],[3,6],[3,7]]},{"queue":[3,4,5],"output":[1,2],"edges":[[1,2],[1,3],[2,4],[2,5],[3,6],[3,7]]},{"queue":[4,5,6,7],"output":[1,2,3],"edges":[[1,2],[1,3],[2,4],[2,5],[3,6],[3,7]]}],
      "sliding-window-max":[{"array":[1,3,-1,-3,5,3,6,7],"left":0,"right":2,"queue":[1],"result":3},{"array":[1,3,-1,-3,5,3,6,7],"left":1,"right":3,"queue":[1,2],"result":3},{"array":[1,3,-1,-3,5,3,6,7],"left":2,"right":4,"queue":[4],"result":5},{"array":[1,3,-1,-3,5,3,6,7],"left":5,"right":7,"queue":[6,7],"result":7}],
      "two-pointer-pair":[{"array":[1,2,4,6,8,9],"left":0,"right":5,"action":"sum 10; move right left"},{"array":[1,2,4,6,8,9],"left":0,"right":4,"action":"sum 9; move left right"},{"array":[1,2,4,6,8,9],"left":1,"right":4,"action":"sum 10; pair found"}],
      "next-greater":[{"array":[4,5,2,25],"index":0,"stack":[0],"result":[-1,-1,-1,-1]},{"array":[4,5,2,25],"index":1,"stack":[1],"result":[5,-1,-1,-1]},{"array":[4,5,2,25],"index":3,"stack":[3],"result":[5,25,25,-1]}],
      "climbing-stairs":[{"dp":[1,1],"index":2,"action":"dp[2]=dp[1]+dp[0]"},{"dp":[1,1,2],"index":3,"action":"dp[3]=dp[2]+dp[1]"},{"dp":[1,1,2,3],"index":4,"action":"dp[4]=dp[3]+dp[2]"},{"dp":[1,1,2,3,5],"result":5}],
    }
    samples.update({
      "frontend-cart-state":[{"action":"Initialize product map","items":[]},{"action":"Add 2 units of p1","items":["p1 × 2"],"subtotal":20},{"action":"Merge one more p1","items":["p1 × 3"],"subtotal":30},{"action":"Derive final total","result":30}],
      "frontend-infinite-scroll":[{"action":"Request page 1","queue":[1],"loaded_pages":[1],"loaded_items":2},{"action":"Ignore duplicate page 1","queue":[1],"loaded_pages":[1],"loaded_items":2},{"action":"Load page 2","queue":[1,2],"loaded_pages":[1,2],"loaded_items":4},{"action":"Load final partial page","loaded_pages":[1,2,3],"loaded_items":5,"has_more":False}],
      "backend-url-shortener":[{"id":1,"code":"1","action":"Allocate unique ID"},{"id":2,"code":"2","action":"Encode ID in base62"},{"id":3,"code":"3","action":"Persist stable mapping"}],
      "backend-job-queue":[{"job":"email-1","attempt":1,"status":"retry"},{"job":"email-1","attempt":2,"status":"completed"},{"job":"report-3","attempt":3,"status":"dead-letter"}],
      "database-customer-ltv":[{"customer_id":1,"paid_order_amounts":[100,150],"lifetime_value":250},{"customer_id":2,"paid_order_amounts":[180],"lifetime_value":180},{"customer_id":3,"paid_order_amounts":[75],"lifetime_value":75,"action":"Sort by descending aggregate"}],
      "database-ledger-reconciliation":[{"balances":{"a":100,"b":50},"action":"Initial state"},{"transfer":"a → b · 20","balances":{"a":80,"b":70},"action":"Atomic debit and credit"},{"transfer":"b → missing account","rejected":True,"balances":{"a":80,"b":70}},{"transfer":"a → b · 200","rejected":True,"rejected_count":2}],
      "api-pagination":[{"cursor":0,"limit":2,"items":["a","b"],"next_cursor":2,"has_more":True},{"cursor":2,"limit":2,"items":["c","d"],"next_cursor":4,"has_more":True},{"cursor":4,"limit":2,"items":["e"],"next_cursor":None,"has_more":False}],
      "api-idempotency":[{"key":"k1","action":"first request","processed":1,"total":10},{"key":"k1","action":"duplicate replay; skip side effect","replays":1,"total":10},{"key":"k2","action":"new request","processed":2,"total":15}],
      "ml-classification-metrics":[{"actual":1,"predicted":1,"tp":1,"fp":0,"fn":0,"tn":0},{"actual":1,"predicted":0,"tp":1,"fp":0,"fn":1,"tn":0},{"actual":0,"predicted":1,"tp":1,"fp":1,"fn":1,"tn":0},{"tp":2,"fp":1,"fn":1,"tn":1,"precision":0.6667,"recall":0.6667,"f1":0.6667}],
      "ml-temporal-leakage":[{"feature":"age","created_at":80,"prediction_time":100,"leaked":False},{"feature":"payment_after_event","created_at":110,"prediction_time":100,"leaked":True},{"action":"Flag record","leaked_record_ids":["a"]}],
      "llm-token-budget":[{"action":"Reserve system and output","remaining":70},{"action":"Fit conversation history","history_tokens":35,"remaining":35},{"action":"Include highest-score chunk","chunk":"a","tokens":30,"remaining":5},{"action":"Skip chunks that exceed remaining budget","tokens_used":95}],
      "llm-structured-output":[{"action":"Parse candidate JSON","valid":True},{"required_keys":["name","age","email"],"actual_keys":["name","age","debug"],"missing":["email"],"unexpected":["debug"]},{"valid":False,"error":False}],
      "rag-chunking":[{"start":0,"end":4,"chunk":"abcd"},{"start":3,"end":7,"chunk":"defg"},{"start":6,"end":10,"chunk":"ghij"}],
      "rag-retrieval-eval":[{"rank":1,"id":"x","relevant":False},{"rank":2,"id":"c","relevant":True},{"rank":3,"id":"a","relevant":True},{"recall":0.6667,"precision":0.6667,"mrr":0.5}],
      "agent-planning":[{"indegree":{"build":1,"design":0,"test":1},"ready":["design"]},{"action":"Emit design; release build","order":["design"],"ready":["build"]},{"action":"Emit build; release test","order":["design","build"],"ready":["test"]},{"order":["design","build","test"],"valid":True}],
      "agent-tool-approval":[{"tool":"search","allowlisted":True,"approval_required":False,"allowed":True},{"tool":"shell","allowlisted":False,"allowed":False},{"tool":"send_email","allowlisted":True,"approval_required":True,"approved":False,"allowed":False}],
      "system-design-cache":[{"action":"Read cache","components":["API","Cache","Database"]},{"action":"Cache miss loads source of truth","data_stores":["Redis","PostgreSQL"]},{"action":"Protect hot keys and define invalidation","failure_modes":["Cache outage","Hot key"]}],
      "agent-memory":[{"action":"Deduplicate repeated key","keys":["goal","project","old"]},{"action":"Filter values matching Python","keys":["goal","old"]},{"action":"Rank importance then recency","ranked":["goal","old"]}],
      "agent-orchestration":[{"indegree":{"design":0,"docs":0,"build":1,"test":1},"queue":["design","docs"],"order":[]},{"action":"Run first bounded wave","queue":["build"],"order":["design","docs"]},{"action":"Run build","queue":["test"],"order":["design","docs","build"]},{"action":"Run test","order":["design","docs","build","test"]}],
      "bpe-tokenizer":[{"tokens":["l","o","w"," ","l","o","w","e","r"],"action":"Initial characters"},{"tokens":["lo","w"," ","lo","w","e","r"],"action":"Merge l + o"},{"tokens":["low"," ","low","e","r"],"action":"Merge lo + w"},{"tokens":["low"," ","lower"],"action":"Apply remaining ordered merges"}],
      "llm-evaluation":[{"required_terms":["retrieval","citations","grounding"],"candidate_terms":["retrieval","citations"],"coverage":0.6667},{"forbidden_hits":[],"exact_match":False,"action":"Return quality metrics"}],
      "system-design-notifications":[{"action":"Accept event with idempotency key","components":["API","Queue","Workers"]},{"action":"Check preferences and persist delivery intent","data_stores":["PostgreSQL","Redis"]},{"action":"Retry/fail over and record status","failure_modes":["Provider outage","Worker crash"]}],
    })
    return samples.get(problem_id,[{"step":1,"action":"Read the input and initialize the data structure."},{"step":2,"action":"Apply the selected pattern and update the state."},{"step":3,"action":"Check the invariant and produce the result."}])

PROBLEMS.update({
 "string-anagram": _p("string-anagram","dsa","Account Name Anagram Check","easy","Detect whether two normalized account labels contain the same characters before merging duplicate records.","Read two lines. Print YES when the strings contain exactly the same characters with the same frequencies; otherwise print NO. Input is case-insensitive and ignores spaces.",["Strings","Character frequency"],["Hashing","Frequency counting"],
  {"python":"a = input().lower().replace(' ', '')\nb = input().lower().replace(' ', '')\n# Compare character frequencies.\n","c":"#include <stdio.h>\n#include <ctype.h>\n#include <string.h>\nint main(void){char a[200005],b[200005];fgets(a,sizeof(a),stdin);fgets(b,sizeof(b),stdin);int freq[256]={0};\n    // Normalize case, ignore spaces and compare byte frequencies.\n    return 0;}\n"},
  [{"label":"anagram","stdin":"Dormitory\nDirty room\n","expected":"YES\n","hidden":False},{"label":"different frequency","stdin":"aab\nabb\n","expected":"NO\n","hidden":True}],approach="Normalize both strings and compare character-frequency maps or fixed-size counters."),
 "merge-sort": _p("merge-sort","dsa","Transaction History Sort","medium","Sort a large transaction batch by value before producing a stable reporting view.","Read n and n integers. Sort them in non-decreasing order using merge sort and print the values separated by spaces.",["Arrays","Recursion","Index ranges"],["Divide and conquer","Merge sort"],
  {"python":"n = int(input())\na = list(map(int, input().split()))\n# Implement merge sort and print the sorted values.\n","c":"#include <stdio.h>\nvoid merge_sort(long long a[], long long tmp[], int left, int right) {\n    // Divide, recursively sort and merge.\n}\nint main(void){int n;scanf(\"%d\",&n);long long a[200000],tmp[200000];for(int i=0;i<n;i++)scanf(\"%lld\",&a[i]);merge_sort(a,tmp,0,n);for(int i=0;i<n;i++)printf(\"%s%lld\",i?\" \":\"\",a[i]);puts(\"\");return 0;}\n"},
  [{"label":"duplicates","stdin":"6\n5 1 3 3 -2 8\n","expected":"-2 1 3 3 5 8\n","hidden":False},{"label":"already sorted","stdin":"4\n1 2 3 4\n","expected":"1 2 3 4\n","hidden":True}],approach="Split into halves, recursively sort both, then merge in linear time."),
 "recursion-grid-paths": _p("recursion-grid-paths","dsa","Warehouse Robot Path Counter","medium","Count safe routes for a warehouse robot that can only move right or down through open cells.","Read rows and columns followed by a grid of 1 (open) and 0 (blocked). Count paths from top-left to bottom-right moving only right or down. Print 0 if either endpoint is blocked.",["Recursion","2D arrays","Base cases"],["Backtracking","Recursion tree","Dynamic programming"],
  {"python":"r, c = map(int, input().split())\ngrid = [list(map(int, input().split())) for _ in range(r)]\n# Count paths using recursion with memoization.\n","c":"#include <stdio.h>\nlong long ways(int r,int c,int grid[25][25],long long memo[25][25]){\n    // Add bounds, blocked-cell and memoized recursive cases.\n    return 0;\n}\nint main(void){int r,c,g[25][25]={0};long long memo[25][25];scanf(\"%d %d\",&r,&c);for(int i=0;i<r;i++)for(int j=0;j<c;j++){scanf(\"%d\",&g[i][j]);memo[i][j]=-1;}printf(\"%lld\\n\",ways(r,c,g,memo));return 0;}\n"},
  [{"label":"open grid","stdin":"3 3\n1 1 1\n1 1 1\n1 1 1\n","expected":"6\n","hidden":False},{"label":"blocked route","stdin":"2 2\n1 0\n0 1\n","expected":"0\n","hidden":True}],approach="Use recursion with memoization: paths(r,c)=paths(r+1,c)+paths(r,c+1), stopping at bounds and blocked cells."),
 "greedy-intervals": _p("greedy-intervals","dsa","Meeting Room Scheduler","medium","Schedule the maximum number of non-overlapping customer meetings in one conference room.","Read n followed by n start/end pairs. Select the maximum number of non-overlapping half-open intervals. A meeting can start when its start is greater than or equal to the previous selected end. Print the maximum count.",["Arrays","Sorting","Intervals"],["Greedy","Activity selection"],
  {"python":"n = int(input())\nintervals = [tuple(map(int, input().split())) for _ in range(n)]\n# Sort by finish time and select compatible meetings.\n","c":"#include <stdio.h>\n#include <stdlib.h>\ntypedef struct{int s,e;} Interval;\nint cmp(const void*a,const void*b){const Interval*x=a,*y=b;return x->e-y->e;}\nint main(void){int n;scanf(\"%d\",&n);Interval a[200000];for(int i=0;i<n;i++)scanf(\"%d %d\",&a[i].s,&a[i].e);\n    // Sort by end time and greedily select.\n    return 0;}\n"},
  [{"label":"overlapping meetings","stdin":"5\n1 3\n2 5\n4 7\n6 9\n8 10\n","expected":"3\n","hidden":False},{"label":"touching intervals","stdin":"3\n0 2\n2 4\n4 6\n","expected":"3\n","hidden":True}],approach="Sort intervals by end time; always take the next interval whose start is at least the last selected end."),
 "linked-list-cycle": _p("linked-list-cycle","dsa","Detect Browser History Loop","medium","Detect corrupted browser history where a navigation pointer accidentally forms a cycle.","Read n and cycle_idx followed by n node values. cycle_idx is -1 for no cycle, otherwise the zero-based node index that the tail points to. Print YES if a cycle exists, else NO. Implement Floyd's tortoise-and-hare algorithm.",["Pointers","Singly linked lists"],["Fast and slow pointers","Cycle detection"],
  {"python":"class Node:\n    def __init__(self, value): self.value=value; self.next=None\nn, cycle_idx = map(int, input().split())\nvalues = list(map(int, input().split()))\n# Build the list and detect a cycle with slow/fast pointers.\n","c":"#include <stdio.h>\n#include <stdlib.h>\ntypedef struct Node{int v;struct Node*n;}Node;\nint main(void){int n,k;scanf(\"%d %d\",&n,&k);Node*head=NULL,*tail=NULL,*target=NULL;for(int i=0;i<n;i++){int x;scanf(\"%d\",&x);Node*p=malloc(sizeof(Node));p->v=x;p->n=NULL;if(!head)head=p;else tail->n=p;tail=p;if(i==k)target=p;}if(tail&&k>=0)tail->n=target;\n    // Detect a cycle using slow and fast pointers.\n    return 0;}\n"},
  [{"label":"cycle exists","stdin":"4 1\n10 20 30 40\n","expected":"YES\n","hidden":False},{"label":"no cycle","stdin":"3 -1\n1 2 3\n","expected":"NO\n","hidden":True}],approach="Advance slow by one link and fast by two; if they meet, a cycle exists."),
 "bst-validation": _p("bst-validation","dsa","Validate a File Index Tree","medium","Validate that a hierarchical index tree obeys binary-search ordering before accepting an import.","Read n followed by n level-order values for an array-based binary tree; -1 means missing node. Children of index i are 2i+1 and 2i+2. Print VALID only if every node respects strict BST lower/upper bounds and no child exists below a missing parent.",["Binary trees","Recursion","BST invariants"],["Tree traversal","Range validation"],
  {"python":"n = int(input())\na = list(map(int, input().split()))\n# Validate every node against inherited lower and upper bounds.\n","c":"#include <stdio.h>\n#include <limits.h>\nint valid(int a[],int n,int i,long long lo,long long hi){\n    // Check bounds and recursively validate children.\n    return 1;\n}\nint main(void){int n,a[2000];scanf(\"%d\",&n);for(int i=0;i<n;i++)scanf(\"%d\",&a[i]);printf(\"%s\\n\",valid(a,n,0,LLONG_MIN,LLONG_MAX)?\"VALID\":\"INVALID\");return 0;}\n"},
  [{"label":"valid BST","stdin":"7\n8 3 10 1 6 -1 14\n","expected":"VALID\n","hidden":False},{"label":"invalid right child","stdin":"3\n8 10 5\n","expected":"INVALID\n","hidden":True}],approach="Validate with inherited bounds: left subtree values must be below the node and right subtree values above it."),
 "dsu-components": _p("dsu-components","dsa","Network Cluster Counter","advanced","Count isolated network clusters after connecting servers through undirected links.","Read n and m followed by m undirected edges (u,v), vertices are 0-indexed. Print the number of connected components using Disjoint Set Union with path compression and union by size.",["Graphs","Arrays","Trees"],["Disjoint Set Union","Path compression","Union by size"],
  {"python":"n, m = map(int, input().split())\nparent = list(range(n))\nsize = [1] * n\n# Implement find with path compression and union by size.\n","c":"#include <stdio.h>\nint parent[200005],sz[200005];\nint find(int x){\n    // Path compression.\n    return x;\n}\nint main(void){int n,m;scanf(\"%d %d\",&n,&m);for(int i=0;i<n;i++){parent[i]=i;sz[i]=1;}\n    // Union each edge and count roots.\n    return 0;}\n"},
  [{"label":"three clusters","stdin":"6 3\n0 1\n1 2\n4 5\n","expected":"3\n","hidden":False},{"label":"all connected","stdin":"4 3\n0 1\n1 2\n2 3\n","expected":"1\n","hidden":True}],approach="Maintain disjoint sets; find roots with path compression and merge smaller trees into larger ones."),
 "bit-count": _p("bit-count","dsa","Feature Flag Bit Counter","easy","Count enabled feature flags in a compact integer bitmask.","Read an unsigned 64-bit integer and print the number of set bits (1s) in its binary representation.",["Binary numbers","Bitwise AND","Unsigned integers"],["Bit manipulation","Brian Kernighan's algorithm"],
  {"python":"x = int(input())\n# Count set bits efficiently.\n","c":"#include <stdio.h>\nint main(void){unsigned long long x;scanf(\"%llu\",&x);\n    // Count set bits using x &= x-1.\n    return 0;}\n"},
  [{"label":"mixed bits","stdin":"13\n","expected":"3\n","hidden":False},{"label":"zero","stdin":"0\n","expected":"0\n","hidden":True}],approach="Repeatedly clear the least significant set bit with x &= x-1 and count iterations."),
 "lcs-length": _p("lcs-length","dsa","Version Text Similarity","advanced","Compare two document versions by finding the longest common subsequence of characters.","Read two lines and print the length of their longest common subsequence. Strings contain lowercase English letters and have length at most 1000.",["Strings","2D arrays","Dynamic programming"],["DP","Longest common subsequence"],
  {"python":"a = input().strip()\nb = input().strip()\n# Compute LCS length with dynamic programming.\n","c":"#include <stdio.h>\n#include <string.h>\nint main(void){char a[1005],b[1005];fgets(a,sizeof(a),stdin);fgets(b,sizeof(b),stdin);a[strcspn(a,\"\\n\")]=0;b[strcspn(b,\"\\n\")]=0;int dp[1005][1005]={0};\n    // Fill the LCS dynamic programming table.\n    return 0;}\n"},
  [{"label":"classic","stdin":"abcde\nace\n","expected":"3\n","hidden":False},{"label":"no common letters","stdin":"abc\nxyz\n","expected":"0\n","hidden":True}],approach="If characters match, extend the diagonal state; otherwise take the maximum of skipping one character from either string."),
 "ship-capacity": _p("ship-capacity","dsa","Delivery Capacity Planner","advanced","Find the minimum daily truck capacity required to ship packages in order within a deadline.","Read n and days, followed by n positive package weights in order. Find the minimum capacity that ships all packages within at most days without reordering. Print the minimum capacity.",["Arrays","Greedy feasibility check","Binary search"],["Binary search on answer","Greedy"],
  {"python":"n, days = map(int, input().split())\nweights = list(map(int, input().split()))\n# Binary-search the minimum feasible capacity.\n","c":"#include <stdio.h>\nint main(void){int n,days;scanf(\"%d %d\",&n,&days);long long w[200000],lo=0,hi=0;for(int i=0;i<n;i++){scanf(\"%lld\",&w[i]);if(w[i]>lo)lo=w[i];hi+=w[i];}\n    // Binary-search the minimum capacity that meets the deadline.\n    return 0;}\n"},
  [{"label":"five packages","stdin":"5 3\n1 2 3 4 5\n","expected":"6\n","hidden":False},{"label":"single day","stdin":"3 1\n3 2 2\n","expected":"7\n","hidden":True}],approach="Binary-search capacity between max(weight) and sum(weights); greedily count days needed for each candidate."),
 "trie-prefix-count": _p("trie-prefix-count","dsa","Search Index Prefix Counter","advanced","Count how many indexed document titles begin with a given prefix using a trie.","Read n lowercase words followed by a lowercase prefix. Build a trie and print how many inserted words start with the prefix. Duplicate words count separately.",["Strings","Arrays","Tree nodes"],["Trie","Prefix search"],
  {"python":"n = int(input())\nwords = [input().strip() for _ in range(n)]\nprefix = input().strip()\n# Build a trie with prefix counters and print the count.\n","c":"#include <stdio.h>\n#include <string.h>\nint main(void){int n;scanf(\"%d\",&n);char words[10000][101],prefix[101];for(int i=0;i<n;i++)scanf(\"%100s\",words[i]);scanf(\"%100s\",prefix);\n    // Build a trie and count words passing through the prefix node.\n    return 0;}\n"},
  [{"label":"prefix match","stdin":"5\ncar\ncard\ncare\ndog\ncar\nca\n","expected":"4\n","hidden":False},{"label":"no match","stdin":"3\ncat\ndog\nbird\nz\n","expected":"0\n","hidden":True}],approach="Each trie node stores how many words pass through it; traverse the prefix and return that node's count."),
 "heap-priority": _p("heap-priority","dsa","Incident Priority Scheduler","medium","Process incident tickets from highest severity to lowest while maintaining a priority queue.","Read n followed by n integer priorities. Print priorities in descending order using a max heap or priority queue. Duplicate priorities must be preserved.",["Arrays","Complete binary trees"],["Heap","Priority queue"],
  {"python":"import heapq\nn = int(input())\na = list(map(int, input().split()))\n# Build a max-heap and print values in descending order.\n","c":"#include <stdio.h>\nvoid sift_down(int a[],int n,int i){\n    // Restore max-heap property.\n}\nint main(void){int n,a[200000];scanf(\"%d\",&n);for(int i=0;i<n;i++)scanf(\"%d\",&a[i]);\n    // Build a max heap and extract values.\n    return 0;}\n"},
  [{"label":"priority order","stdin":"6\n3 1 5 2 5 0\n","expected":"5 5 3 2 1 0\n","hidden":False},{"label":"negative priorities","stdin":"4\n-1 -5 -2 -3\n","expected":"-1 -2 -3 -5\n","hidden":True}],approach="Build a max heap in linear time, then repeatedly swap the root with the final element and sift down."),
})

PROBLEMS.update({
 "graph-dfs": _p("graph-dfs","dsa","Dependency Graph Depth-First Traversal","medium","Explore dependency chains deeply before returning to alternative branches.","Read n, m and a start vertex s, followed by m undirected edges. Perform recursive depth-first search. Visit neighbors in ascending order and print the traversal order separated by spaces.",["Graphs","Adjacency lists","Recursion"],["DFS","Visited set","Depth-first traversal"],
  {"python":"n, m, start = map(int, input().split())\ngraph = [[] for _ in range(n)]\nfor _ in range(m):\n    u, v = map(int, input().split())\n    graph[u].append(v); graph[v].append(u)\n# Sort neighbors and implement recursive DFS.\n","c":"#include <stdio.h>\n#include <stdlib.h>\nint graph[1005][1005],deg[1005],seen[1005],order[1005],count=0;\nvoid dfs(int u){\n    // Visit u, then each unseen neighbor in ascending order.\n}\nint main(void){int n,m,s;scanf(\"%d %d %d\",&n,&m,&s);for(int i=0;i<m;i++){int u,v;scanf(\"%d %d\",&u,&v);graph[u][deg[u]++]=v;graph[v][deg[v]++]=u;}\n    // Sort adjacency and run DFS.\n    return 0;}\n"},
  [{"label":"branching graph","stdin":"5 4 0\n0 1\n0 2\n1 3\n2 4\n","expected":"0 1 3 2 4\n","hidden":False},{"label":"disconnected graph","stdin":"4 1 2\n0 1\n","expected":"2\n","hidden":True}],approach="Mark each vertex when first visited, recursively explore sorted neighbors, and never revisit a marked vertex."),
 "kruskal-mst": _p("kruskal-mst","dsa","Network Cable Cost Optimizer","advanced","Connect every server with minimum total cable cost while avoiding redundant cycles.","Read n and m followed by m undirected weighted edges u v w. Find the minimum spanning tree total weight using Kruskal's algorithm. Print -1 if the graph is disconnected.",["Graphs","Sorting","Disjoint sets"],["Minimum spanning tree","Kruskal","Union-Find"],
  {"python":"n, m = map(int, input().split())\nedges = [tuple(map(int, input().split())) for _ in range(m)]\n# Sort edges by weight and use DSU to build the MST.\n","c":"#include <stdio.h>\n#include <stdlib.h>\ntypedef struct{int u,v,w;}Edge;int parent[2005],sz[2005];\nint find(int x){return parent[x]==x?x:(parent[x]=find(parent[x]));}\nint cmp(const void*a,const void*b){return ((Edge*)a)->w-((Edge*)b)->w;}\nint main(void){int n,m;scanf(\"%d %d\",&n,&m);Edge e[100005];for(int i=0;i<m;i++)scanf(\"%d %d %d\",&e[i].u,&e[i].v,&e[i].w);\n    // Sort and select edges that connect distinct components.\n    return 0;}\n"},
  [{"label":"simple MST","stdin":"4 5\n0 1 1\n1 2 2\n2 3 3\n0 3 10\n0 2 8\n","expected":"6\n","hidden":False},{"label":"disconnected","stdin":"3 1\n0 1 5\n","expected":"-1\n","hidden":True}],approach="Sort edges by weight and accept an edge only when its endpoints belong to different DSU components."),
 "quick-sort": _p("quick-sort","dsa","Large Batch Quick Sort","medium","Sort a large telemetry batch using in-place partitioning.","Read n and n integers. Sort them in ascending order using quick sort and print the values separated by spaces. Average time should be O(n log n).",["Arrays","Recursion","Partitioning"],["Quick sort","Divide and conquer"],
  {"python":"n = int(input())\na = list(map(int, input().split()))\n# Implement in-place quick sort.\n","c":"#include <stdio.h>\nvoid quick_sort(int a[],int lo,int hi){\n    // Partition around a pivot, then recurse on smaller ranges.\n}\nint main(void){int n,a[200000];scanf(\"%d\",&n);for(int i=0;i<n;i++)scanf(\"%d\",&a[i]);quick_sort(a,0,n-1);for(int i=0;i<n;i++)printf(\"%s%d\",i?\" \":\"\",a[i]);puts(\"\");return 0;}\n"},
  [{"label":"mixed values","stdin":"7\n4 2 7 1 2 -1 9\n","expected":"-1 1 2 2 4 7 9\n","hidden":False},{"label":"all equal","stdin":"5\n3 3 3 3 3\n","expected":"3 3 3 3 3\n","hidden":True}],approach="Partition around a pivot so smaller values precede it and larger values follow; recursively sort the two partitions."),
 "infix-postfix": _p("infix-postfix","dsa","Expression Compiler Front-End","medium","Convert a user-entered infix expression into postfix notation for a stack-based evaluator.","Read one infix expression containing single-letter/digit operands, parentheses and operators + - * / ^. Print the equivalent postfix expression. ^ has highest precedence and is right-associative.",["Stacks","Strings","Operator precedence"],["Shunting-yard algorithm","Stack"],
  {"python":"expression = input().strip()\n# Use an operator stack and output buffer.\n","c":"#include <stdio.h>\n#include <ctype.h>\n#include <string.h>\nint main(void){char s[10005],stack[10005],out[10005];fgets(s,sizeof(s),stdin);\n    // Convert infix to postfix with precedence and associativity.\n    return 0;}\n"},
  [{"label":"precedence","stdin":"a+b*c\n","expected":"abc*+\n","hidden":False},{"label":"parentheses","stdin":"(a+b)*c\n","expected":"ab+c*\n","hidden":True},{"label":"right associative","stdin":"a^b^c\n","expected":"abc^^\n","hidden":True}],approach="Append operands immediately; push operators while respecting precedence, associativity and parentheses; pop the remaining operators at the end."),
 "coin-change-min": _p("coin-change-min","dsa","Payment Coin Minimizer","advanced","Find the minimum number of unlimited coin denominations needed to make an exact payment.","Read n and amount, followed by n positive coin denominations. Each denomination can be used unlimited times. Print the minimum coin count, or -1 if the amount cannot be formed.",["Arrays","Dynamic programming"],["Unbounded knapsack","Coin change DP"],
  {"python":"n, amount = map(int, input().split())\ncoins = list(map(int, input().split()))\n# Build a minimum-coin DP table.\n","c":"#include <stdio.h>\n#include <limits.h>\nint main(void){int n,amount,coins[1000];scanf(\"%d %d\",&n,&amount);for(int i=0;i<n;i++)scanf(\"%d\",&coins[i]);int dp[100005];\n    // Initialize unreachable states and relax every coin.\n    return 0;}\n"},
  [{"label":"minimum coins","stdin":"3 11\n1 2 5\n","expected":"3\n","hidden":False},{"label":"impossible","stdin":"2 7\n2 4\n","expected":"-1\n","hidden":True}],approach="Let dp[x] be the minimum coins needed for amount x; transition from dp[x-coin]+1 for each usable coin."),
 "huffman-cost": _p("huffman-cost","dsa","Compression Merge Cost","advanced","Calculate the minimum total cost to combine symbol frequencies into a Huffman coding tree.","Read n positive symbol frequencies. Repeatedly combine the two smallest weights, add their sum to the total cost and insert the combined weight again. Print the minimum total cost.",["Heaps","Greedy","Trees"],["Huffman coding","Min heap"],
  {"python":"import heapq\nn = int(input())\nweights = list(map(int, input().split()))\n# Repeatedly merge the two smallest weights.\n","c":"#include <stdio.h>\nvoid push(long long heap[],int *n,long long x){\n    // Insert into a min heap.\n}\nlong long pop(long long heap[],int *n){\n    // Remove and return the minimum.\n    return 0;\n}\nint main(void){int n;long long h[200005],total=0;scanf(\"%d\",&n);for(int i=0;i<n;i++){scanf(\"%lld\",&h[i]);}\n    // Heapify and merge until one weight remains.\n    return 0;}\n"},
  [{"label":"four symbols","stdin":"4\n5 9 12 13\n","expected":"78\n","hidden":False},{"label":"single symbol","stdin":"1\n42\n","expected":"0\n","hidden":True}],approach="A min heap always exposes the two smallest remaining frequencies; merging them greedily yields the optimal Huffman cost."),
})

TOPIC_HIERARCHY.extend([
 {"id":"graph-algorithms","title":"Graph Algorithms","concepts":["DFS","BFS","Shortest paths","Minimum spanning trees"],"problem_ids":["graph-dfs","graph-bfs","graph-shortest-path","kruskal-mst"]},
 {"id":"expression-processing","title":"Expression Processing","concepts":["Infix notation","Operator precedence","Associativity","Postfix evaluation"],"problem_ids":["infix-postfix","valid-parentheses"]},
 {"id":"advanced-dp","title":"Advanced Dynamic Programming","concepts":["Unbounded knapsack","Coin change","State transitions"],"problem_ids":["coin-change-min","lcs-length","climbing-stairs"]},
 {"id":"compression","title":"Greedy Compression","concepts":["Frequency tables","Min heap","Huffman tree"],"problem_ids":["huffman-cost","heap-priority"]},
])
for _topic in TOPIC_HIERARCHY:
    _topic["progression"] = {"foundation":_topic["problem_ids"][:1],"intermediate":_topic["problem_ids"][1:3],"advanced":_topic["problem_ids"][3:-1],"boss":_topic["problem_ids"][-1:] if len(_topic["problem_ids"])>2 else []}


PROBLEMS.update({
 "frontend-cart-state": _p("frontend-cart-state","frontend","Shopping Cart State Engine","medium","Build a deterministic cart reducer that handles duplicate additions, removals and quantity updates without mutating prior state.","Read one JSON object with items and actions. Each item has id, price and qty. Apply add, remove and set_quantity actions by product ID. Ignore unknown product IDs and non-positive quantities. Print JSON with sorted items, subtotal and distinct item count.",["Frontend state","Immutable updates","Reducer pattern"],["State reducer","Map","Derived totals"],
  {"javascript":"const input = JSON.parse(require('fs').readFileSync(0,'utf8'));\n// Apply actions without mutating the original state.\n","python":"import json, sys\ndata=json.load(sys.stdin)\n# Apply cart actions and derive the total.\n"},
  [{"label":"add and remove","stdin":"{\"items\":[{\"id\":\"p1\",\"price\":10,\"qty\":2}],\"actions\":[{\"type\":\"add\",\"id\":\"p1\",\"qty\":1},{\"type\":\"add\",\"id\":\"p2\",\"price\":5,\"qty\":2}]}","expected":"{\"items\":[{\"id\":\"p1\",\"price\":10,\"qty\":3},{\"id\":\"p2\",\"price\":5,\"qty\":2}],\"subtotal\":40,\"distinct_items\":2}\n","hidden":False},{"label":"remove quantity","stdin":"{\"items\":[{\"id\":\"x\",\"price\":7,\"qty\":2}],\"actions\":[{\"type\":\"remove\",\"id\":\"x\",\"qty\":2}]}","expected":"{\"items\":[],\"subtotal\":0,\"distinct_items\":0}\n","hidden":True}],approach="Use a Map keyed by product ID, apply validated actions, then derive subtotal from the final normalized state."),
 "frontend-infinite-scroll": _p("frontend-infinite-scroll","frontend","Infinite Scroll Request Coordinator","medium","Prevent duplicate page requests and stop pagination when the final page has been loaded.","Read JSON containing page_size, total_items and a list of requested page numbers. Simulate a client that loads each valid page at most once, clamps the last page to the available item count, and ignores invalid or duplicate requests. Print JSON with loaded_pages, loaded_items and has_more.",["Frontend state","Pagination","Race conditions"],["Request deduplication","Page cursor","State machine"],
  {"javascript":"const input = JSON.parse(require('fs').readFileSync(0,'utf8'));\n// Track requested pages and avoid duplicates.\n","python":"import json,sys\ndata=json.load(sys.stdin)\n# Deduplicate page requests and calculate loaded item count.\n"},
  [{"label":"duplicate requests","stdin":"{\"page_size\":2,\"total_items\":5,\"requests\":[1,1,2,3,4]}","expected":"{\"loaded_pages\":[1,2,3],\"loaded_items\":5,\"has_more\":false}\n","hidden":False},{"label":"invalid pages","stdin":"{\"page_size\":3,\"total_items\":7,\"requests\":[0,2,2,-1]}","expected":"{\"loaded_pages\":[2],\"loaded_items\":3,\"has_more\":true}\n","hidden":True}],approach="Model pagination as a finite state machine: validate page bounds, deduplicate in-flight/completed requests, and derive hasMore from loaded item count."),
 "backend-url-shortener": _p("backend-url-shortener","backend","URL Shortener Identifier Service","medium","Design deterministic short-code generation with collision-free identifiers and stable decoding.","Read n followed by n URLs. Assign each URL a unique short code by encoding its 1-based insertion ID in base62 using alphabet 0-9A-Za-z. Print one line per URL as code, a space, then the original URL.",["Backend services","Encoding","Idempotency"],["Base62","Stable identifiers","Collision avoidance"],
  {"python":"import sys\nALPHABET='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'\nn=int(sys.stdin.readline())\n# Encode each 1-based ID in base62.\n","javascript":"const fs=require('fs');const lines=fs.readFileSync(0,'utf8').trim().split(/\\r?\\n/);\nconst alphabet='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz';\n// Encode each insertion ID in base62.\n"},
  [{"label":"three URLs","stdin":"3\nhttps://example.com/a\nhttps://example.com/b\nhttps://example.com/c\n","expected":"1 https://example.com/a\n2 https://example.com/b\n3 https://example.com/c\n","hidden":False},{"label":"base62 rollover","stdin":"3\nhttps://x/1\nhttps://x/2\nhttps://x/3\n","expected":"1 https://x/1\n2 https://x/2\n3 https://x/3\n","hidden":True}],approach="Assign a monotonically increasing unique ID and encode it in base62; persist the mapping separately so redirects remain stable."),
 "backend-job-queue": _p("backend-job-queue","backend","Retryable Background Job Queue","advanced","Simulate bounded retries and terminal failure without losing job ordering.","Read n and max_attempts, then n pairs job_id success_after. A value of -1 means the job never succeeds. Process jobs in input order; each job is retried until success_after or max_attempts. Print job_id, attempts_used and COMPLETED or DEAD_LETTER.",["Backend services","Queues","Reliability"],["Retry policy","Dead-letter queue","Bounded attempts"],
  {"python":"n,max_attempts=map(int,input().split())\n# Simulate bounded retries in FIFO order.\n","javascript":"const fs=require('fs');const [header,...rows]=fs.readFileSync(0,'utf8').trim().split(/\\r?\\n/);const [n,maxAttempts]=header.split(' ').map(Number);\n// Process jobs in FIFO order with bounded retries.\n"},
  [{"label":"mixed outcomes","stdin":"3 3\nemail-1 2\nimage-2 1\nreport-3 -1\n","expected":"email-1 2 COMPLETED\nimage-2 1 COMPLETED\nreport-3 3 DEAD_LETTER\n","hidden":False},{"label":"one retry allowed","stdin":"2 1\na 2\nb 1\n","expected":"a 1 DEAD_LETTER\nb 1 COMPLETED\n","hidden":True}],approach="Keep FIFO job order, track attempts independently per job, and move exhausted jobs to a dead-letter state."),
 "database-customer-ltv": _p("database-customer-ltv","database","Customer Lifetime Value Query","medium","Aggregate paid order value per customer and return a deterministic ranking.","Write one read-only SQL query that returns customer_id and lifetime_value from paid orders only, sorted by lifetime_value descending and customer_id ascending. Use the existing customers and orders tables.",["SQL","Aggregation","Indexes"],["GROUP BY","SUM","Deterministic ordering"],
  {"sql":"SELECT customer_id, SUM(amount) AS lifetime_value\nFROM orders\nWHERE status = 'paid'\nGROUP BY customer_id\nORDER BY lifetime_value DESC, customer_id ASC;"},
  [{"label":"paid orders only","stdin":"{\"customers\":[[1,\"Ada\",1],[2,\"Lin\",1],[3,\"Grace\",1]],\"orders\":[[1,1,100,\"paid\"],[2,1,150,\"paid\"],[3,2,180,\"paid\"],[4,3,75,\"paid\"],[5,2,20,\"pending\"]]}","expected":"[{\"customer_id\":1,\"lifetime_value\":250.0},{\"customer_id\":2,\"lifetime_value\":180.0},{\"customer_id\":3,\"lifetime_value\":75.0}]\n","hidden":False},{"label":"stable ties","stdin":"{\"customers\":[[1,\"Ada\",1],[2,\"Lin\",1]],\"orders\":[[1,1,50,\"paid\"],[2,2,50,\"paid\"],[3,1,10,\"pending\"]]}","expected":"[{\"customer_id\":1,\"lifetime_value\":50.0},{\"customer_id\":2,\"lifetime_value\":50.0}]\n","hidden":True}],approach="Filter to paid orders before aggregation, group by customer, sum amount and add a stable tie-breaker to the ordering."),
 "database-ledger-reconciliation": _p("database-ledger-reconciliation","database","Transactional Ledger Reconciliation","advanced","Apply account transfers atomically and reject transfers that would create negative balances.","Read JSON with balances and transfers. Apply each transfer only if the sender has sufficient funds and both accounts exist. A transfer must debit and credit the same amount atomically. Print sorted balances and rejected_count as JSON.",["Database transactions","Consistency","Ledger design"],["Atomic transfer","Invariant validation","Idempotent processing"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Apply each transfer atomically while preserving balances.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Validate and apply each transfer atomically.\n"},
  [{"label":"atomic transfers","stdin":"{\"balances\":{\"a\":100,\"b\":50},\"transfers\":[{\"from\":\"a\",\"to\":\"b\",\"amount\":20},{\"from\":\"b\",\"to\":\"c\",\"amount\":10},{\"from\":\"a\",\"to\":\"b\",\"amount\":200}]}","expected":"{\"balances\":{\"a\":80,\"b\":70},\"rejected_count\":2}\n","hidden":False},{"label":"invalid account","stdin":"{\"balances\":{\"a\":10},\"transfers\":[{\"from\":\"a\",\"to\":\"x\",\"amount\":5}]}","expected":"{\"balances\":{\"a\":10},\"rejected_count\":1}\n","hidden":True}],approach="Validate all transfer invariants before changing either account; apply debit and credit as one atomic state transition."),
 "api-pagination": _p("api-pagination","api","Cursor-Based API Pagination","medium","Implement stable cursor pagination that returns a bounded page and a continuation cursor.","Read JSON with items, cursor and limit. Cursor is a zero-based offset; invalid or negative cursors become zero. Return JSON with page items, next_cursor (or null when complete) and has_more.",["REST APIs","Pagination","Contracts"],["Cursor pagination","Stable ordering","Continuation token"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Return one bounded page and its next cursor.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Slice a stable page and compute the continuation cursor.\n"},
  [{"label":"middle page","stdin":"{\"items\":[\"a\",\"b\",\"c\",\"d\",\"e\"],\"cursor\":2,\"limit\":2}","expected":"{\"items\":[\"c\",\"d\"],\"next_cursor\":4,\"has_more\":true}\n","hidden":False},{"label":"final page","stdin":"{\"items\":[1,2,3],\"cursor\":2,\"limit\":2}","expected":"{\"items\":[3],\"next_cursor\":null,\"has_more\":false}\n","hidden":True}],approach="Use a stable ordering and opaque continuation position; return null cursor when no additional items remain."),
 "api-idempotency": _p("api-idempotency","api","Idempotent Payment Request Handler","advanced","Prevent duplicate side effects when clients retry requests with the same idempotency key.","Read JSON containing requests with key and amount. Process only the first occurrence of each non-empty key. Repeated keys are replays and must not change the total. Print JSON with processed_count, replay_count and total_amount.",["API reliability","Idempotency","Retries"],["Idempotency key","Deduplication store","At-most-once side effect"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Deduplicate request keys before applying side effects.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Deduplicate idempotency keys before updating the total.\n"},
  [{"label":"replayed request","stdin":"{\"requests\":[{\"key\":\"k1\",\"amount\":10},{\"key\":\"k1\",\"amount\":10},{\"key\":\"k2\",\"amount\":5}]}","expected":"{\"processed_count\":2,\"replay_count\":1,\"total_amount\":15}\n","hidden":False},{"label":"empty key rejected","stdin":"{\"requests\":[{\"key\":\"\",\"amount\":5},{\"key\":\"x\",\"amount\":2}]}","expected":"{\"processed_count\":1,\"replay_count\":0,\"total_amount\":2}\n","hidden":True}],approach="Persist idempotency keys with the side effect result; duplicate requests return the original result and never reapply the mutation."),
 "ml-classification-metrics": _p("ml-classification-metrics","ml","Classification Metrics Evaluator","medium","Compute precision, recall and F1 from binary labels while handling zero denominators safely.","Read JSON with actual and predicted arrays containing 0 or 1. Compute TP, FP, FN, TN, precision, recall and F1. Use 0 for a metric whose denominator is zero. Print JSON with all metrics rounded to four decimal places.",["Machine learning","Classification","Evaluation"],["Confusion matrix","Precision","Recall","F1"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Build confusion counts and calculate precision, recall and F1.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Compute confusion matrix and classification metrics.\n"},
  [{"label":"balanced example","stdin":"{\"actual\":[1,1,0,0,1],\"predicted\":[1,0,0,1,1]}","expected":"{\"tp\":2,\"fp\":1,\"fn\":1,\"tn\":1,\"precision\":0.6667,\"recall\":0.6667,\"f1\":0.6667}\n","hidden":False},{"label":"zero positives","stdin":"{\"actual\":[0,0],\"predicted\":[0,0]}","expected":"{\"tp\":0,\"fp\":0,\"fn\":0,\"tn\":2,\"precision\":0,\"recall\":0,\"f1\":0}\n","hidden":True}],approach="Construct the confusion matrix in one pass, then compute precision, recall and harmonic-mean F1 with explicit zero-denominator guards."),
 "ml-temporal-leakage": _p("ml-temporal-leakage","ml","Temporal Feature Leakage Detector","advanced","Detect features that were created after the prediction timestamp or directly expose the target.","Read JSON with prediction_time and records. Each record contains id, target and features object. Flag a record if any feature key is target, label, outcome or *_after_event, or if a feature timestamp value is later than prediction_time. Print sorted leaked_record_ids.",["Machine learning","Data leakage","Temporal validation"],["Leakage detection","Temporal split","Feature provenance"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Flag target-derived and post-prediction features.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Detect target leakage and post-prediction feature timestamps.\n"},
  [{"label":"future feature","stdin":"{\"prediction_time\":100,\"records\":[{\"id\":\"a\",\"target\":1,\"features\":{\"age\":20,\"payment_after_event\":1}},{\"id\":\"b\",\"target\":0,\"features\":{\"age\":30,\"created_at\":90}}]}","expected":"{\"leaked_record_ids\":[\"a\"]}\n","hidden":False},{"label":"target alias","stdin":"{\"prediction_time\":50,\"records\":[{\"id\":\"x\",\"target\":1,\"features\":{\"label\":1}},{\"id\":\"y\",\"target\":0,\"features\":{\"age\":30,\"created_at\":49}}]}","expected":"{\"leaked_record_ids\":[\"x\"]}\n","hidden":True}],approach="Check feature provenance against prediction time and reject direct target aliases or post-outcome features before training."),
 "llm-token-budget": _p("llm-token-budget","llm","LLM Context Budget Allocator","medium","Allocate a fixed model context window to system instructions, output reserve, conversation history and retrieved chunks.","Read JSON with limit, system_tokens, output_tokens, history token counts and retrieved chunks containing id, tokens and score. Reserve system and output tokens first. Keep history in order while it fits, then include retrieved chunks in descending score order while they fit. Print selected_history_count, selected_chunk_ids and tokens_used.",["LLM engineering","Context windows","Token budgeting"],["Context packing","Priority ordering","Budget constraints"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Pack history and retrieved chunks into the remaining token budget.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Reserve system/output tokens, then pack history and ranked chunks.\n"},
  [{"label":"history and retrieval","stdin":"{\"limit\":100,\"system_tokens\":10,\"output_tokens\":20,\"history\":[{\"tokens\":15},{\"tokens\":20}],\"retrieved\":[{\"id\":\"a\",\"tokens\":30,\"score\":0.9},{\"id\":\"b\",\"tokens\":25,\"score\":0.8},{\"id\":\"c\",\"tokens\":20,\"score\":0.7}]}","expected":"{\"selected_history_count\":2,\"selected_chunk_ids\":[\"a\"],\"tokens_used\":95}\n","hidden":False},{"label":"budget too small","stdin":"{\"limit\":30,\"system_tokens\":20,\"output_tokens\":20,\"history\":[{\"tokens\":5}],\"retrieved\":[]}","expected":"{\"selected_history_count\":0,\"selected_chunk_ids\":[],\"tokens_used\":40}\n","hidden":True}],approach="Reserve system and output budgets first, then preserve conversation order and rank retrieved chunks by score before fitting them into remaining capacity."),
 "llm-structured-output": _p("llm-structured-output","llm","Structured Output Validator","medium","Validate model-generated JSON against a required key set and report missing or unexpected fields deterministically.","Read JSON with candidate (a JSON string) and required_keys. Parse candidate; if invalid, print {valid:false,missing_keys:[],unexpected_keys:[],error:true}. Otherwise compare top-level keys and print valid, sorted missing_keys, sorted unexpected_keys and error:false.",["LLM engineering","Structured outputs","Validation"],["Schema validation","Guardrails","Deterministic parsing"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Parse candidate JSON and compare top-level keys.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Parse and validate the candidate object's key set.\n"},
  [{"label":"missing and extra","stdin":"{\"candidate\":\"{\\\"name\\\":\\\"Ada\\\",\\\"age\\\":20,\\\"debug\\\":true}\",\"required_keys\":[\"name\",\"age\",\"email\"]}","expected":"{\"valid\":false,\"missing_keys\":[\"email\"],\"unexpected_keys\":[\"debug\"],\"error\":false}\n","hidden":False},{"label":"invalid JSON","stdin":"{\"candidate\":\"{bad\",\"required_keys\":[\"name\"]}","expected":"{\"valid\":false,\"missing_keys\":[],\"unexpected_keys\":[],\"error\":true}\n","hidden":True}],approach="Parse untrusted model output as data, compare the exact required key set, and never execute or trust malformed content."),
 "rag-chunking": _p("rag-chunking","rag","Overlap-Aware Document Chunker","medium","Split a document into deterministic overlapping chunks while preserving source order and coverage.","Read JSON with text, chunk_size and overlap. Split text into chunks of at most chunk_size characters; the next chunk starts at previous_end-overlap. Clamp overlap to [0, chunk_size-1]. Print JSON with chunks and count.",["RAG","Ingestion","Chunking"],["Sliding window","Overlap","Source preservation"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Split text into bounded overlapping chunks.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Create deterministic overlapping document chunks.\n"},
  [{"label":"overlap chunks","stdin":"{\"text\":\"abcdefghij\",\"chunk_size\":4,\"overlap\":1}","expected":"{\"chunks\":[\"abcd\",\"defg\",\"ghij\"],\"count\":3}\n","hidden":False},{"label":"overlap clamped","stdin":"{\"text\":\"abcdef\",\"chunk_size\":3,\"overlap\":9}","expected":"{\"chunks\":[\"abc\",\"cde\",\"ef\"],\"count\":3}\n","hidden":True}],approach="Use a sliding window with a bounded overlap and a strictly increasing start index to guarantee progress and preserve source order."),
 "rag-retrieval-eval": _p("rag-retrieval-eval","rag","RAG Retrieval Quality Evaluator","medium","Measure Recall@K, Precision@K and reciprocal rank for a retrieval result list.","Read JSON with relevant_ids and ranked_ids. Treat IDs as unique sets for precision/recall; use the first relevant ranked position for reciprocal rank. K is the length of ranked_ids. Print metrics rounded to four decimal places.",["RAG","Evaluation","Ranking"],["Recall@K","Precision@K","MRR"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Calculate recall, precision and reciprocal rank.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Calculate retrieval ranking metrics.\n"},
  [{"label":"ranked retrieval","stdin":"{\"relevant_ids\":[\"a\",\"b\",\"c\"],\"ranked_ids\":[\"x\",\"c\",\"a\"]}","expected":"{\"recall\":0.6667,\"precision\":0.6667,\"mrr\":0.5}\n","hidden":False},{"label":"no relevant results","stdin":"{\"relevant_ids\":[\"a\"],\"ranked_ids\":[\"x\",\"y\"]}","expected":"{\"recall\":0,\"precision\":0,\"mrr\":0}\n","hidden":True}],approach="Deduplicate result IDs for set-based recall and precision; compute reciprocal rank from the first relevant item in the ordered result list."),
 "agent-planning": _p("agent-planning","agents","Dependency-Aware Agent Planner","advanced","Generate a deterministic execution order for a task graph and detect dependency cycles.","Read JSON with tasks containing id and depends_on arrays. Return a topological order using lexicographically smallest available task IDs. If dependencies reference unknown tasks or a cycle exists, print {valid:false,order:[]}.",["Agent systems","Planning","DAG scheduling"],["Topological sort","Dependency graph","Cycle detection"],
  {"python":"import json,sys,heapq\ndata=json.load(sys.stdin)\n# Validate dependencies and run deterministic Kahn topological sort.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Validate dependencies and perform deterministic topological sorting.\n"},
  [{"label":"valid plan","stdin":"{\"tasks\":[{\"id\":\"build\",\"depends_on\":[\"design\"]},{\"id\":\"design\",\"depends_on\":[]},{\"id\":\"test\",\"depends_on\":[\"build\"]}]}","expected":"{\"valid\":true,\"order\":[\"design\",\"build\",\"test\"]}\n","hidden":False},{"label":"cycle","stdin":"{\"tasks\":[{\"id\":\"a\",\"depends_on\":[\"b\"]},{\"id\":\"b\",\"depends_on\":[\"a\"]}]}","expected":"{\"valid\":false,\"order\":[]}\n","hidden":True}],approach="Validate task identifiers and dependency references, then use Kahn's algorithm with a min-heap to produce a deterministic topological order."),
 "agent-tool-approval": _p("agent-tool-approval","agents","Least-Privilege Tool Approval Gate","medium","Enforce default-deny tool permissions and explicit human approval for sensitive capabilities.","Read JSON with allowed, requested, requires_approval and approved arrays. A requested tool is allowed only if it is in allowed and, when it requires approval, also appears in approved. Print decisions in request order and allowed_count.",["Agent security","Permissions","Human approval"],["Default deny","Capability allowlist","Approval gate"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Enforce allowlist and explicit approval for sensitive tools.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Apply default-deny capability and approval checks.\n"},
  [{"label":"mixed permissions","stdin":"{\"allowed\":[\"search\",\"read_file\",\"send_email\"],\"requested\":[\"search\",\"shell\",\"send_email\"],\"requires_approval\":[\"send_email\"],\"approved\":[]}","expected":"{\"decisions\":[{\"tool\":\"search\",\"allowed\":true},{\"tool\":\"shell\",\"allowed\":false},{\"tool\":\"send_email\",\"allowed\":false}],\"allowed_count\":1}\n","hidden":False},{"label":"approved sensitive action","stdin":"{\"allowed\":[\"send_email\"],\"requested\":[\"send_email\"],\"requires_approval\":[\"send_email\"],\"approved\":[\"send_email\"]}","expected":"{\"decisions\":[{\"tool\":\"send_email\",\"allowed\":true}],\"allowed_count\":1}\n","hidden":True}],approach="Apply default deny first, then require both capability permission and explicit approval for sensitive tools."),
 "system-design-cache": _p("system-design-cache","system-design","Design a Resilient Multi-Tier Cache","advanced","Design a cache architecture that controls staleness, hot keys, invalidation and backend failure.","Submit a JSON design with components, data_stores, delivery_flow, failure_modes, scaling_strategy and tradeoffs. Include cache key strategy, TTL/invalidation, stampede protection, stale-read policy and backend fallback.",["System design","Caching","Reliability"],["Cache-aside","TTL","Invalidation","Stampede protection"],
  {"python":"{\n  \"components\": [\"API Gateway\", \"Cache Service\", \"Database\"],\n  \"data_stores\": [\"Redis\", \"PostgreSQL\"],\n  \"delivery_flow\": [\"Read cache\", \"Load database on miss\", \"Populate cache\"],\n  \"failure_modes\": [\"Cache outage\", \"Hot key\", \"Stale entry\"],\n  \"scaling_strategy\": \"Partition keys and protect hot keys.\",\n  \"tradeoffs\": \"Short TTL improves freshness but increases database load.\"\n}"},
  [{"label":"design structure","stdin":"","expected":"review_required","hidden":False}],approach="Define cache ownership, consistency guarantees, invalidation, stampede control, hot-key mitigation and a graceful database fallback."),
 "system-design-notifications": _p("system-design-notifications","system-design","Design a Multi-Channel Notification Platform","advanced","Design a reliable notification service with preferences, retries, provider failover and delivery observability.","Submit a JSON design with components, data_stores, delivery_flow, failure_modes, scaling_strategy and tradeoffs. Address idempotency, user preferences, rate limits, provider failover, retry backoff and delivery status.",["System design","Messaging","Distributed systems"],["Event-driven architecture","Outbox","Retry queue","Provider failover"],
  {"python":"{\n  \"components\": [\"API\", \"Preference Service\", \"Queue\", \"Delivery Workers\", \"Provider Adapter\"],\n  \"data_stores\": [\"PostgreSQL\", \"Redis\"],\n  \"delivery_flow\": [\"Accept event\", \"Check preferences\", \"Queue notification\", \"Deliver and record status\"],\n  \"failure_modes\": [\"Provider outage\", \"Duplicate event\", \"Worker crash\"],\n  \"scaling_strategy\": \"Partition by tenant and channel; autoscale workers.\",\n  \"tradeoffs\": \"At-least-once delivery needs idempotent consumers.\"\n}"},
  [{"label":"design structure","stdin":"","expected":"review_required","hidden":False}],approach="Use durable event intake, user preference checks, idempotent delivery workers, bounded retries, dead-letter handling and provider failover."),
})
for _architecture_problem in ("system-design-cache","system-design-notifications"):
    PROBLEMS[_architecture_problem]["evaluation_mode"]="architecture"


PROBLEMS.update({
 "agent-memory": _p("agent-memory","agents","Persistent Agent Memory Retrieval","advanced","Select the most useful memories while deduplicating keys and preferring high-importance recent facts.","Read JSON with memory records containing key, value, importance and created (integer timestamp), plus query_terms. Deduplicate by key, keeping the record with highest importance then newest timestamp. Rank by importance descending, recency descending, then key ascending. Return at most three records whose value contains any query term, with keys only.",["Agent systems","Memory retrieval","Ranking"],["Importance weighting","Recency","Deduplication"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Deduplicate memory keys and rank relevant records.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Deduplicate and rank memory records by importance and recency.\n"},
  [{"label":"rank and deduplicate","stdin":"{\"memory\":[{\"key\":\"goal\",\"value\":\"learn Python\",\"importance\":3,\"created\":10},{\"key\":\"goal\",\"value\":\"learn Python daily\",\"importance\":4,\"created\":8},{\"key\":\"project\",\"value\":\"build agent\",\"importance\":5,\"created\":5},{\"key\":\"old\",\"value\":\"learn Python basics\",\"importance\":2,\"created\":1}],\"query_terms\":[\"Python\"]}","expected":"{\"keys\":[\"goal\",\"old\"]}\n","hidden":False},{"label":"top three","stdin":"{\"memory\":[{\"key\":\"a\",\"value\":\"agent memory\",\"importance\":5,\"created\":1},{\"key\":\"b\",\"value\":\"agent tools\",\"importance\":4,\"created\":2},{\"key\":\"c\",\"value\":\"agent planning\",\"importance\":3,\"created\":3},{\"key\":\"d\",\"value\":\"agent safety\",\"importance\":2,\"created\":4}],\"query_terms\":[\"agent\"]}","expected":"{\"keys\":[\"a\",\"b\",\"c\"]}\n","hidden":True}],approach="Deduplicate by key using the strongest record, filter by query terms, then rank importance first and recency second."),
 "agent-orchestration": _p("agent-orchestration","agents","Parallel Agent Workflow Scheduler","advanced","Schedule independent specialist tasks into execution waves while respecting dependencies and a parallelism limit.","Read JSON with tasks containing id and depends_on, plus max_parallel. In each wave, select up to max_parallel lexicographically smallest tasks whose dependencies are already completed. If no task is ready while unfinished tasks remain, return {valid:false,waves:[]}. Otherwise return valid true and waves as arrays of task IDs.",["Agent systems","Orchestration","Scheduling"],["DAG waves","Dependency resolution","Parallelism limit"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Build dependency-aware parallel execution waves.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Schedule ready tasks into bounded parallel waves.\n"},
  [{"label":"two waves","stdin":"{\"max_parallel\":2,\"tasks\":[{\"id\":\"build\",\"depends_on\":[\"design\"]},{\"id\":\"design\",\"depends_on\":[]},{\"id\":\"docs\",\"depends_on\":[]},{\"id\":\"test\",\"depends_on\":[\"build\"]}]}","expected":"{\"valid\":true,\"waves\":[[\"design\",\"docs\"],[\"build\"],[\"test\"]]}\n","hidden":False},{"label":"dependency cycle","stdin":"{\"max_parallel\":2,\"tasks\":[{\"id\":\"a\",\"depends_on\":[\"b\"]},{\"id\":\"b\",\"depends_on\":[\"a\"]}]}","expected":"{\"valid\":false,\"waves\":[]}\n","hidden":True}],approach="Compute the ready set from completed dependencies, schedule a deterministic bounded batch, and repeat until all tasks finish or a cycle blocks progress."),
 "bpe-tokenizer": _p("bpe-tokenizer","llm","Byte Pair Encoding Merge Simulator","advanced","Apply ordered BPE merge rules to an initial character sequence and return the final subword tokens.","Read JSON with text and merges, where each merge is a two-element pair. Initialize tokens as individual characters, including spaces. For each merge pair in order, replace every left-to-right non-overlapping adjacent occurrence with the concatenated token. Print JSON with tokens and token_count.",["LLM engineering","Tokenization","Subword vocabulary"],["Byte Pair Encoding","Greedy ordered merges","Vocabulary construction"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Apply ordered adjacent-pair merges to the token sequence.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Apply ordered BPE merge rules left-to-right.\n"},
  [{"label":"ordered merges","stdin":"{\"text\":\"low lower\",\"merges\":[[\"l\",\"o\"],[\"lo\",\"w\"],[\"low\",\"e\"],[\"lowe\",\"r\"]]}","expected":"{\"tokens\":[\"low\",\" \",\"lower\"],\"token_count\":3}\n","hidden":False},{"label":"non-overlapping merge","stdin":"{\"text\":\"aaaa\",\"merges\":[[\"a\",\"a\"]]}","expected":"{\"tokens\":[\"aa\",\"aa\"],\"token_count\":2}\n","hidden":True}],approach="Start from character tokens and apply each learned merge in rank order, replacing adjacent matches left-to-right without overlapping."),
 "llm-evaluation": _p("llm-evaluation","llm","LLM Response Quality Evaluator","medium","Evaluate a generated response against required concepts and forbidden claims using a deterministic rubric.","Read JSON with reference, candidate, required_terms and forbidden_terms. Compare case-insensitively. required_coverage is the fraction of required terms present in candidate (0 when none). forbidden_hits are sorted forbidden terms present. exact_match is true when normalized candidate equals normalized reference. Print JSON with exact_match, required_coverage rounded to four decimals and forbidden_hits.",["LLM engineering","Evaluation","Safety"],["Reference comparison","Coverage metrics","Forbidden-content checks"],
  {"python":"import json,sys\ndata=json.load(sys.stdin)\n# Score exact match, required-term coverage and forbidden terms.\n","javascript":"const fs=require('fs');const data=JSON.parse(fs.readFileSync(0,'utf8'));\n// Evaluate reference match, required coverage and forbidden terms.\n"},
  [{"label":"partial coverage","stdin":"{\"reference\":\"The model uses retrieval and citations.\",\"candidate\":\"The system uses retrieval with source citations.\",\"required_terms\":[\"retrieval\",\"citations\",\"grounding\"],\"forbidden_terms\":[\"guaranteed\"]}","expected":"{\"exact_match\":false,\"required_coverage\":0.6667,\"forbidden_hits\":[]}\n","hidden":False},{"label":"forbidden claim","stdin":"{\"reference\":\"Safe output\",\"candidate\":\"This is guaranteed and safe\",\"required_terms\":[\"safe\"],\"forbidden_terms\":[\"guaranteed\"]}","expected":"{\"exact_match\":false,\"required_coverage\":1,\"forbidden_hits\":[\"guaranteed\"]}\n","hidden":True}],approach="Normalize text once, compute exact match, count required terms present and return forbidden terms as a sorted set."),
})

EXPECTED_COMPLEXITY.update({
 "frontend-cart-state":("O(items + actions)","O(items)"),"frontend-infinite-scroll":("O(requests)","O(pages)"),
 "backend-url-shortener":("O(n log_62 n)","O(1) extra"),"backend-job-queue":("O(n * retries)","O(n)"),
 "database-customer-ltv":("O(n log n)","O(customers)"),"database-ledger-reconciliation":("O(transfers)","O(accounts)"),
 "api-pagination":("O(limit)","O(limit)"),"api-idempotency":("O(n)","O(unique keys)"),
 "ml-classification-metrics":("O(n)","O(1)"),"ml-temporal-leakage":("O(records * features)","O(leaked records)"),
 "llm-token-budget":("O(chunks log chunks)","O(chunks)"),"llm-structured-output":("O(keys)","O(keys)"),
 "rag-chunking":("O(text length)","O(text length)"),"rag-retrieval-eval":("O(relevant + ranked)","O(unique IDs)"),
 "agent-planning":("O((V+E) log V)","O(V+E)"),"agent-tool-approval":("O(requested tools)","O(allowed tools)"),
 "agent-memory":("O(n log n)","O(unique keys)"),"agent-orchestration":("O(V^2)","O(V+E)"),"bpe-tokenizer":("O(text × merges)","O(tokens)"),"llm-evaluation":("O(text length)","O(terms)"),
})

APPROACH_COMPARISONS.update({
 "backend-job-queue":[{"name":"Immediate retry loop","time":"O(nr)","space":"O(n)","tradeoff":"Simple but can monopolize workers."},{"name":"Durable delayed queue","time":"O(n log n)","space":"O(n)","tradeoff":"Supports backoff, persistence and dead-letter processing."}],
 "api-pagination":[{"name":"Offset pagination","time":"O(offset+limit)","space":"O(limit)","tradeoff":"Easy to implement but deep pages become expensive and concurrent writes can shift results."},{"name":"Cursor pagination","time":"O(limit)","space":"O(limit)","tradeoff":"Stable continuation with an indexed cursor, but requires deterministic ordering."}],
 "rag-chunking":[{"name":"Fixed non-overlapping chunks","time":"O(n)","space":"O(n)","tradeoff":"Simple but can split concepts across boundaries."},{"name":"Overlapping chunks","time":"O(n)","space":"O(n)","tradeoff":"Preserves boundary context at the cost of duplicated tokens."}],
 "agent-planning":[{"name":"Sequential plan","time":"O(n)","space":"O(n)","tradeoff":"Simple but ignores independent parallel tasks."},{"name":"Dependency DAG","time":"O((V+E) log V)","space":"O(V+E)","tradeoff":"Respects prerequisites and exposes parallelizable work."}],
 "frontend-cart-state":[{"name":"Array scan per action","time":"O(actions × items)","space":"O(items)","tradeoff":"Simple but repeated lookups become expensive."},{"name":"Map-backed reducer","time":"O(items + actions)","space":"O(items)","tradeoff":"Stable keyed updates and predictable state transitions."}],
 "frontend-infinite-scroll":[{"name":"Blind page requests","time":"O(requests)","space":"O(requests)","tradeoff":"Duplicate in-flight requests can append duplicate records."},{"name":"Deduplicated page state","time":"O(requests)","space":"O(pages)","tradeoff":"Prevents duplicate work and makes hasMore deterministic."}],
 "backend-url-shortener":[{"name":"Random short code","time":"O(1) average","space":"O(n)","tradeoff":"Requires collision checks and retries."},{"name":"Monotonic ID plus base62","time":"O(log n) per ID","space":"O(n)","tradeoff":"Collision-free within one ID namespace; exposes approximate creation order."}],
 "database-ledger-reconciliation":[{"name":"Mutate then validate","time":"O(transfers)","space":"O(accounts)","tradeoff":"Can leave partial updates when a later validation fails."},{"name":"Validate then atomically commit","time":"O(transfers)","space":"O(accounts)","tradeoff":"Preserves balanced-ledger invariants and all-or-nothing updates."}],
 "api-idempotency":[{"name":"Client-only retry suppression","time":"O(1)","space":"O(1)","tradeoff":"Cannot protect server side effects across clients or process restarts."},{"name":"Server-side idempotency store","time":"O(1) average","space":"O(unique keys)","tradeoff":"Durable deduplication requires expiry and result retention policy."}],
 "ml-classification-metrics":[{"name":"Accuracy only","time":"O(n)","space":"O(1)","tradeoff":"Can hide poor minority-class performance."},{"name":"Confusion matrix metrics","time":"O(n)","space":"O(1)","tradeoff":"Exposes precision/recall trade-offs and class-specific errors."}],
 "ml-temporal-leakage":[{"name":"Random split","time":"O(n)","space":"O(n)","tradeoff":"May mix future information into training and inflate metrics."},{"name":"Time-aware validation","time":"O(n log n)","space":"O(n)","tradeoff":"Preserves prediction chronology and better reflects deployment."}],
 "llm-token-budget":[{"name":"Truncate oldest history","time":"O(n)","space":"O(1)","tradeoff":"May remove important instructions or evidence."},{"name":"Priority-aware context packing","time":"O(n log n)","space":"O(n)","tradeoff":"Preserves system/output budgets and ranks evidence by value."}],
 "llm-structured-output":[{"name":"Parse-only validation","time":"O(n)","space":"O(n)","tradeoff":"Valid JSON may still violate the expected contract."},{"name":"Schema/contract validation","time":"O(n)","space":"O(n)","tradeoff":"Catches missing and unexpected fields before downstream use."}],
 "rag-retrieval-eval":[{"name":"Qualitative spot checks","time":"O(qk)","space":"O(1)","tradeoff":"Fast but not reproducible or comparable across versions."},{"name":"Recall/precision/MRR","time":"O(qk)","space":"O(k)","tradeoff":"Provides measurable retrieval regression signals."}],
 "agent-tool-approval":[{"name":"Allow by default","time":"O(1)","space":"O(1)","tradeoff":"A new tool can become callable without an explicit security review."},{"name":"Default-deny capability gate","time":"O(1) average","space":"O(allowed tools)","tradeoff":"Requires explicit allowlist and approval but reduces unintended authority."}],
 "system-design-cache":[{"name":"Cache-aside","time":"O(1) cache hit","space":"O(cache size)","tradeoff":"Simple control of TTL/invalidation; application handles misses."},{"name":"Write-through","time":"O(1) cache plus store write","space":"O(cache size)","tradeoff":"Keeps cache warm but increases write latency and coupling."}],
 "agent-memory":[{"name":"Append-only memory log","time":"O(n)","space":"O(n)","tradeoff":"Preserves history but retrieval can surface duplicates and stale facts."},{"name":"Deduplicated ranked memory","time":"O(n log n)","space":"O(unique keys)","tradeoff":"Improves relevance but requires a merge and retention policy."}],
 "agent-orchestration":[{"name":"Sequential execution","time":"O(V+E)","space":"O(V)","tradeoff":"Easy to reason about but wastes parallel capacity."},{"name":"Dependency-aware waves","time":"O(V²) simple scheduler","space":"O(V+E)","tradeoff":"Runs independent tasks together while respecting dependencies."}],
 "bpe-tokenizer":[{"name":"Character tokenizer","time":"O(text length)","space":"O(text length)","tradeoff":"Simple but produces long sequences and no learned subword units."},{"name":"Ordered BPE merges","time":"O(text × merges) naive","space":"O(tokens)","tradeoff":"Learns reusable subwords and reduces sequence length."}],
 "llm-evaluation":[{"name":"Exact string match","time":"O(text length)","space":"O(1) extra","tradeoff":"Reproducible but brittle to harmless paraphrases."},{"name":"Term and policy rubric","time":"O(text + terms)","space":"O(terms)","tradeoff":"Measures required coverage and forbidden claims but not semantic truth."}],
 "system-design-notifications":[{"name":"Synchronous provider call","time":"O(provider latency)","space":"O(1)","tradeoff":"Simple but user requests inherit provider latency and outage risk."},{"name":"Durable asynchronous delivery","time":"O(1) acceptance","space":"O(pending events)","tradeoff":"Needs queues, retries and idempotent workers but isolates provider failures."}],
})


# Add the extended categories to the progression tree.
TOPIC_HIERARCHY.extend([
 {"id":"strings","title":"Strings","concepts":["Normalization","Frequency counting","Anagrams","Subsequence DP"],"problem_ids":["string-anagram","lcs-length"]},
 {"id":"searching","title":"Searching","concepts":["Linear search","Binary search","Lower bound","Binary search on answer"],"problem_ids":["lower-bound","ship-capacity"]},
 {"id":"sorting","title":"Sorting","concepts":["Insertion and selection","Merge sort","Quick sort","Heap sort"],"problem_ids":["merge-sort","heap-priority"]},
 {"id":"recursion","title":"Recursion & Backtracking","concepts":["Base cases","Recursion tree","Memoization","Backtracking"],"problem_ids":["recursion-grid-paths","climbing-stairs","lcs-length"]},
 {"id":"hashing","title":"Hashing","concepts":["Hash maps","Sets","Frequency maps","Collision handling"],"problem_ids":["two-sum","string-anagram"]},
 {"id":"greedy","title":"Greedy Algorithms","concepts":["Activity selection","Feasibility checks","Shortest path greedy"],"problem_ids":["greedy-intervals","graph-shortest-path","ship-capacity"]},
 {"id":"advanced-patterns","title":"Advanced Patterns","concepts":["Disjoint Set Union","Trie","Bit manipulation"],"problem_ids":["dsu-components","trie-prefix-count","bit-count"]},
 {"id":"heaps","title":"Heaps & Priority Queues","concepts":["Heap property","Heapify","Priority scheduling"],"problem_ids":["heap-priority","printer-queue"]},
])
for _topic in TOPIC_HIERARCHY:
    _topic["progression"] = {"foundation":_topic["problem_ids"][:1],"intermediate":_topic["problem_ids"][1:3],"advanced":_topic["problem_ids"][3:-1],"boss":_topic["problem_ids"][-1:] if len(_topic["problem_ids"])>2 else []}


HINTS = {
 "two-sum":["For each value, what other value would complete the target?","Could a hash map remember previously visited values and their indices?","Check the complement before storing the current value to avoid reusing the same element.","Pseudocode: seen = {}; for i,x in enumerate(nums): c=target-x; if c in seen return seen[c],i; seen[x]=i."],
 "max-subarray":["The best subarray ending here either extends the previous one or starts fresh.","Track a running best-ending-here value and a global maximum.","At each x: current=max(x,current+x); answer=max(answer,current)."],
 "sliding-window-max":["A window maximum is the largest candidate that has not expired.","A decreasing deque removes smaller values from its back.","Store indices, evict out-of-window indices from the front, then read the front as the maximum."],
 "prefix-range-sum":["Repeated range scans are wasteful when many queries arrive.","Precompute cumulative totals once.","Use prefix[r+1]-prefix[l] for each inclusive query."],
 "lower-bound":["The answer is the first index where a monotonic predicate becomes true.","Maintain a half-open search interval [lo, hi).","If a[mid] >= target, move hi=mid; otherwise move lo=mid+1."],
 "reverse-linked-list":["Keep track of the node before the current node.","Save current.next before changing the link.","Use previous, current and next pointers; advance only after reversing the current link."],
 "valid-parentheses":["The most recently opened bracket must be the first one closed.","That last-in-first-out rule suggests a stack.","Push openers; on a closer, pop and compare the matching type."],
 "printer-queue":["The job order is FIFO, but priority can cause a job to rotate to the back.","Track the maximum priority still waiting.","Rotate when a higher priority exists; otherwise print the front job."],
 "tree-level-order":["Level-order means process all nodes at one depth before the next.","A FIFO queue naturally preserves this order.","Enqueue non-null children after processing each node."],
 "graph-bfs":["The requested traversal explores neighbors by increasing distance in edges.","Use a queue and a visited set.","Sort adjacency lists and mark a node visited when enqueued."],
 "climbing-stairs":["The final move comes from either one step below or two steps below.","This creates a recurrence using two previous states.","Initialize dp[0]=1 and dp[1]=1, then iterate upward."],
 "next-greater":["A brute-force scan to the right for every item is quadratic.","Keep unresolved indices in a monotonic stack.","When current value is larger, it resolves the next-greater answer for popped indices."],
 "two-pointer-pair":["Because the array is sorted, the smallest and largest values give directional information.","Start at both ends and compare their sum with target.","Move the left pointer up for a small sum and right pointer down for a large sum."],
 "debug-kadane":["Test a sequence where the best subarray contains more than one element.","Compare the current value alone with current plus the previous best-ending-here sum.","The extension term is missing: current=max(x,current+x)."],
 "graph-shortest-path":["The graph has non-negative edge weights, so a greedy shortest-path algorithm applies.","Use a min-priority queue to select the unprocessed vertex with smallest tentative distance.","Relax each edge; skip stale queue entries and return the target distance or -1."],
 "string-anagram":["Compare character frequencies, not just sorted text length.","Normalize case and ignore spaces before counting.","Increment counts from the first string and decrement for the second; all counts must return to zero."],
 "merge-sort":["Split the input into smaller ranges until each range has one element.","Sort both halves recursively.","Merge the two sorted halves using temporary storage; every element is copied once per level."],
 "recursion-grid-paths":["Define the state by the current row and column.","A blocked cell or out-of-bounds coordinate contributes zero; the destination contributes one.","Memoize paths(r,c)=paths(r+1,c)+paths(r,c+1) to avoid repeated subproblems."],
 "greedy-intervals":["The objective is to fit as many meetings as possible.","Choose the meeting that finishes earliest; it leaves the most room for later meetings.","Sort by end time, then accept an interval only when its start is at least the previous end."],
 "linked-list-cycle":["A cycle means the fast pointer may eventually catch the slow pointer.","Move slow one link and fast two links per iteration.","If they meet, report a cycle; if fast reaches null, there is no cycle."],
 "bst-validation":["Checking only parent-child pairs is insufficient; a node must respect every ancestor bound.","Carry a strict lower and upper bound down the recursion.","Left children inherit the upper bound; right children inherit the lower bound."],
 "dsu-components":["Each node initially belongs to its own component.","Find returns a representative root; union connects two different roots.","Use path compression and union by size, then count distinct roots."],
 "bit-count":["A bitwise operation can remove one set bit at a time.","Compare x with x-1 in binary.","The operation x &= x-1 clears the least significant set bit."],
 "lcs-length":["Define dp[i][j] as the LCS length of the first i and j characters.","If characters match, use the diagonal state plus one.","Otherwise take the maximum of skipping one character from either string."],
 "ship-capacity":["The minimum capacity cannot be smaller than the heaviest package; the maximum is the sum of all weights.","For a candidate capacity, greedily count how many days are needed.","Feasibility is monotonic, so binary-search the smallest capacity that fits the deadline."],
 "trie-prefix-count":["A trie shares common prefixes between words.","Store a pass-through counter on every node as words are inserted.","Follow the query prefix and return that node's counter."],
 "heap-priority":["A max heap keeps the largest priority at the root.","Build the heap bottom-up starting from the last internal node.","Swap the root with the final item, shrink the heap and sift down."],
 "graph-dfs":["Depth-first traversal explores one branch before backtracking.","Use a visited set to prevent cycles and repeated visits.","Sort neighbors before recursion to make the traversal deterministic."],
 "kruskal-mst":["A minimum spanning tree connects all vertices without cycles.","Sort edges by weight from smallest to largest.","Use DSU to accept only edges that connect different components."],
 "quick-sort":["Choose a pivot and partition values around it.","Recurse only on the ranges on either side of the pivot.","Handle duplicates carefully to avoid pathological recursion on equal values."],
 "infix-postfix":["Operands can be emitted immediately; operators must wait for precedence checks.","Use a stack to hold pending operators and parentheses.","Exponentiation is right-associative, so equal-precedence ^ operators are not popped immediately."],
 "coin-change-min":["The same denomination may be used more than once.","Initialize dp[0]=0 and all other amounts as unreachable.","For every amount, relax dp[x] from dp[x-coin]+1 for each denomination."],
 "huffman-cost":["The two smallest frequencies should be merged first.","A min heap efficiently exposes the next two weights.","Add every merged weight to the total cost and push it back until one node remains."],
}

HINTS.update({
 "frontend-cart-state":["Represent each product by a stable ID so duplicate actions update the same entry.","Validate quantities before changing state; remove entries when quantity reaches zero.","Compute subtotal from the final state instead of incrementally mutating a cached total."],
 "frontend-infinite-scroll":["Track pages that are already loaded or in flight.","Ignore page numbers outside the available range.","has_more depends on loaded item count, not merely the last requested page."],
 "backend-url-shortener":["Use a monotonically increasing unique identifier.","Base62 encoding maps an integer into a compact URL-safe alphabet.","The mapping must be persisted so the code remains stable across restarts."],
 "backend-job-queue":["Keep jobs in FIFO order and track attempts per job.","A job succeeds when success_after is within the retry budget.","Exhausted jobs move to a dead-letter state."],
 "database-customer-ltv":["Filter to paid orders before aggregation.","Group by customer_id and sum amount.","Add a deterministic secondary sort for equal lifetime values."],
 "database-ledger-reconciliation":["Validate sender, receiver and balance before applying a transfer.","Debit and credit must be one atomic state transition.","Never mutate either account for a rejected transfer."],
 "api-pagination":["Normalize negative or invalid cursors to zero.","Return at most limit items.","Return a null next cursor when the page reaches the end."],
 "api-idempotency":["Store the first result for each non-empty key.","A repeated key is a replay, not a new side effect.","Count replays separately from successful processing."],
 "ml-classification-metrics":["Count TP, FP, FN and TN in one pass.","Precision uses TP/(TP+FP); recall uses TP/(TP+FN).","Guard zero denominators before calculating F1."],
 "ml-temporal-leakage":["Compare every feature timestamp with the prediction timestamp.","Target aliases and post-event fields are direct leakage signals.","Return each affected record ID once in sorted order."],
 "llm-token-budget":["Reserve system and output tokens before allocating context.","Preserve conversation history order.","Sort retrieved chunks by score and add only those that fit."],
 "llm-structured-output":["Parse the candidate as untrusted JSON data.","Compare top-level keys with the exact required key set.","Malformed JSON should return an error state without throwing."],
 "rag-chunking":["Clamp overlap below chunk_size to guarantee forward progress.","The next chunk begins at end minus overlap.","Preserve exact source characters and order."],
 "rag-retrieval-eval":["Use unique IDs for set-based precision and recall.","K is the ranked list length.","MRR uses the rank of the first relevant result."],
 "agent-planning":["Validate every task ID and dependency reference first.","Use indegrees and a priority queue for deterministic topological order.","If fewer than all tasks are emitted, a cycle exists."],
 "agent-tool-approval":["Default deny every tool not in the allowlist.","Sensitive tools require an additional explicit approval.","A tool is allowed only when both checks pass."],
 "agent-memory":["Deduplicate records before ranking them.","Keep the strongest record for each key by importance then timestamp.","Filter by query terms and use deterministic tie-breaking."],
 "agent-orchestration":["A task is ready only when all dependencies are completed.","Choose lexicographically smallest ready tasks up to the parallelism limit.","If unfinished tasks remain and no task is ready, a cycle or invalid dependency exists."],
 "bpe-tokenizer":["Start with one token per character, preserving whitespace.","Apply merge rules in their given order.","When replacing a pair, advance by two tokens to prevent overlapping merges."],
 "llm-evaluation":["Normalize candidate and reference consistently before exact comparison.","Coverage is required terms found divided by required term count.","Return forbidden hits sorted and unique."],
 "system-design-cache":["Define freshness and consistency before selecting a cache pattern.","Specify invalidation, hot-key protection and stampede prevention.","Describe stale-read behaviour and the database fallback during cache failure."],
 "system-design-notifications":["Separate event acceptance from provider delivery using a durable queue.","Use an idempotency key and user preference check before enqueueing.","Define bounded retries, provider failover, dead-letter handling and delivery status."],
})


def _now(): return datetime.now(timezone.utc).isoformat()

def tracks() -> list[dict]: return TRACKS

def public_problem(problem: dict, detail: bool = False) -> dict:
    result = {k:v for k,v in problem.items() if k not in {"tests","approach"}}
    result["test_count"] = len(problem.get("tests", []))
    result["approach_comparison"] = APPROACH_COMPARISONS.get(problem.get("id"), [])
    result["visible_tests"] = [{"label":t["label"],"stdin":t["stdin"],"expected":t["expected"]} for t in problem.get("tests",[]) if not t.get("hidden")] if detail else []
    return result

def list_problems(track_id: str | None = None, query: str = "") -> list[dict]:
    rows = []
    for problem in PROBLEMS.values():
        if track_id and problem["track_id"] != track_id: continue
        if query and query.lower() not in (problem["title"] + " " + problem["statement"] + " " + " ".join(problem["patterns"])).lower(): continue
        rows.append(public_problem(problem))
    return rows

def get_problem(problem_id: str) -> dict:
    if problem_id not in PROBLEMS: raise ValueError("Engineering problem not found")
    return public_problem(PROBLEMS[problem_id], True)


def editorial(db: Session, problem_id: str) -> dict[str, Any]:
    problem=PROBLEMS.get(problem_id)
    if not problem: raise ValueError("Engineering problem not found")
    # A meaningful pattern-discovery attempt is also valid learning evidence.
    # Keep the editorial gated: weak/incorrect pattern guesses must not unlock it.
    attempts = db.scalars(
        select(Resource)
        .where(
            Resource.resource_type.in_(["engineering_attempt", "pattern_attempt"]),
            Resource.payload["problem_id"].as_string() == problem_id,
        )
        .order_by(Resource.created_at.desc())
    ).all()
    attempt = next(
        (
            row for row in attempts
            if row.resource_type == "engineering_attempt"
            or row.payload.get("reasoning_accepted") is True
            or row.payload.get("correct") is True
        ),
        None,
    )
    if not attempt:
        raise PermissionError("Make at least one accepted submission or demonstrate valid pattern reasoning before revealing the editorial")
    return {"problem_id":problem_id,"title":problem["title"],"approach":problem.get("approach",""),"pseudocode":_pseudo(problem_id),"flowchart":_flowchart(problem_id),"complexity":{"time":EXPECTED_COMPLEXITY.get(problem_id,("problem-dependent","problem-dependent"))[0],"space":EXPECTED_COMPLEXITY.get(problem_id,("problem-dependent","problem-dependent"))[1]},"approach_comparison":APPROACH_COMPARISONS.get(problem_id,[]),"visualization_steps":visualization_steps(problem_id),"progressive_hints":HINTS.get(problem_id,[])[:3],"pitfalls":["Validate empty, singleton and boundary inputs where constraints permit.","State the invariant maintained by the chosen data structure or algorithm.","Compare your implementation's measured behaviour with its expected asymptotic complexity."],"last_attempt_status":attempt.status,"source":"curated-editorial-no-solution-code"}


def _execute(language: str, code: str, stdin: str, timeout: int = 5) -> dict:
    if language == "sql": return run_sql(code, stdin)
    files = [{"name": {"python":"main.py","c":"main.c","javascript":"main.js"}[language], "content": code}]
    return {"python":run_python,"c":run_c,"javascript":run_javascript}[language](files, files[0]["name"], stdin, timeout)

def run_submission(problem_id: str, language: str, code: str, stdin: str, timeout: int = 5) -> dict:
    problem = PROBLEMS.get(problem_id)
    if not problem: raise ValueError("Engineering problem not found")
    if language not in problem["starter_code"]: raise ValueError("Language is not enabled for this problem")
    if len(code.encode("utf-8")) > 64_000: raise ValueError("Code exceeds 64 KB")
    return _execute(language, code, stdin, timeout)

def _normalized(text: str) -> str: return " ".join(text.strip().split())

def submit_solution(db: Session, problem_id: str, language: str, code: str, explanation: str, approach: str) -> dict:
    problem = PROBLEMS.get(problem_id)
    if not problem: raise ValueError("Engineering problem not found")
    if language not in problem["starter_code"]: raise ValueError("Language is not enabled for this problem")
    if len(code.encode("utf-8")) > 64_000: raise ValueError("Code exceeds 64 KB")
    if problem["evaluation_mode"] == "rubric":
        result = {"status":"review_required","score":None,"passed":0,"total":0,"cases":[],"review_note":"This submission requires a human rubric review; code execution is not a valid proxy for design quality."}
    elif problem["evaluation_mode"] == "architecture":
        try: design=json.loads(code)
        except json.JSONDecodeError: design={}
        checks={
          "components":isinstance(design.get("components"),list) and len(design.get("components",[]))>=3,
          "data_stores":isinstance(design.get("data_stores"),list) and len(design.get("data_stores",[]))>=1,
          "delivery_flow":isinstance(design.get("delivery_flow"),list) and len(design.get("delivery_flow",[]))>=3,
          "failure_modes":isinstance(design.get("failure_modes"),list) and len(design.get("failure_modes",[]))>=2,
          "scaling_strategy":isinstance(design.get("scaling_strategy"),str) and len(design.get("scaling_strategy",""))>=30,
          "tradeoffs":isinstance(design.get("tradeoffs"),str) and len(design.get("tradeoffs",""))>=30,
        }
        weights={"components":20,"data_stores":15,"delivery_flow":15,"failure_modes":20,"scaling_strategy":15,"tradeoffs":15}
        labels={"components":"Architecture components and boundaries","data_stores":"Data model and persistence","delivery_flow":"API and data flow","failure_modes":"Reliability and failure handling","scaling_strategy":"Scalability and performance strategy","tradeoffs":"Trade-offs and engineering rationale"}
        dimensions=[{"name":labels[name],"earned":weights[name] if ok else 0,"max":weights[name],"note":"Structural completeness check; not a proof of design quality."} for name,ok in checks.items()]
        score=sum(item["earned"] for item in dimensions);passed=sum(1 for ok in checks.values() if ok)
        evaluation={"score":score,"functional_score":round(passed/len(checks)*100),"dimensions":dimensions,"method":"architecture-structure-checks","confidence":"low","time_complexity":"Not applicable","space_complexity":"Not applicable"}
        try:
            from app.llm import complete_json, model_is_configured
            if model_is_configured():
                review=complete_json("Review this system design. Score components_score 0-20, data_score 0-15, flow_score 0-15, reliability_score 0-20, scalability_score 0-15, tradeoffs_score 0-15. Return strengths, weaknesses, improvements, recommended_approach, confidence. Structural presence is not proof of correctness; identify missing failure cases and security risks.",json.dumps({"problem":problem["title"],"requirements":problem.get("requirements",[]),"constraints":problem.get("constraints",[]),"design":design},ensure_ascii=False),max_tokens=1000)
                keys=[("components","components_score"),("data_stores","data_score"),("delivery_flow","flow_score"),("failure_modes","reliability_score"),("scaling_strategy","scalability_score"),("tradeoffs","tradeoffs_score")]
                for name,key in keys:
                    value=review.get(key)
                    if isinstance(value,(int,float)):
                        maximum=weights[name];earned=max(0,min(maximum,round(value)))
                        next(item for item in dimensions if item["name"]==labels[name])["earned"]=earned
                evaluation["score"]=sum(item["earned"] for item in dimensions);evaluation["method"]="structure-checks-plus-configured-model-advisory"
                evaluation["ai_review"]={"strengths":review.get("strengths",[])[:8],"weaknesses":review.get("weaknesses",[])[:8],"improvements":review.get("improvements",[])[:8],"recommended_approach":str(review.get("recommended_approach",""))[:2000],"confidence":review.get("confidence","medium") if review.get("confidence") in {"low","medium","high"} else "medium"}
        except Exception: pass
        result={"status":"review_required" if passed==len(checks) else "incomplete_design","score":evaluation["score"],"functional_score":evaluation["functional_score"],"passed":passed,"total":len(checks),"cases":[{"label":name,"passed":ok,"status":"passed" if ok else "missing"} for name,ok in checks.items()],"evaluation":evaluation,"evaluation_type":"architecture_structure","review_note":"Structural completeness and optional model advisory only. Consistency, security, load estimates and failure recovery still require an expert review."}
    else:
        cases = []
        for test in problem["tests"]:
            execution = _execute(language, code, test["stdin"], 5)
            passed = execution["status"] == "passed" and _normalized(execution["stdout"]) == _normalized(test["expected"])
            cases.append({"label":test["label"],"hidden":bool(test.get("hidden")),"passed":passed,"status":execution["status"],"stdout":execution["stdout"][:3000],"stderr":execution["stderr"][:3000],"execution_ms":execution.get("execution_ms")})
            if execution["status"] == "runner_error": raise SandboxUnavailable("The isolated execution worker could not start. Check the configured Docker image/runtime.")
        passed_count = sum(1 for case in cases if case["passed"])
        score = round(passed_count / max(1, len(cases)) * 100)
        pattern_verified=db.scalar(select(Resource).where(Resource.resource_type=="pattern_reward",Resource.title==problem_id)) is not None
        evaluation = _evaluate_submission(problem_id, code, language, approach, explanation, cases, pattern_verified)
        result = {"status":"accepted" if passed_count == len(cases) else "wrong_answer" if all(c["status"] in {"passed","failed"} for c in cases) else "runtime_or_compile_error",
                  "score":evaluation["score"],"functional_score":evaluation["functional_score"],"passed":passed_count,"total":len(cases),"cases":cases,
                  "evaluation":evaluation,"complexity_review":evaluation["time_complexity"],"space_complexity_review":evaluation["space_complexity"],"code_quality_review":evaluation["method"]}
    row_payload = {"problem_id":problem_id,"track_id":problem["track_id"],"language":language,"code":code,"explanation":explanation[:8000],"approach":approach[:4000],"result":result,"created_at":_now()}
    row = Resource(resource_type="engineering_attempt",title=f"{problem['title']} · {language}",status=result["status"],payload=row_payload)
    db.add(row); db.flush()
    awarded_xp = 0; achievements = []
    if result["status"] == "accepted":
        existing_reward = db.scalar(select(Resource).where(Resource.resource_type=="engineering_reward", Resource.title==problem_id))
        if not existing_reward:
            xp = {"easy":50,"medium":100,"hard":150,"advanced":200}.get(problem["difficulty"],50)
            db.add(Resource(resource_type="engineering_reward",title=problem_id,status="earned",payload={"problem_id":problem_id,"track_id":problem["track_id"],"xp":xp,"awarded_at":_now()}))
            awarded_xp = xp
        db.flush()
        all_rewards = db.scalars(select(Resource).where(Resource.resource_type=="engineering_reward")).all()
        solved_count = len(all_rewards)
        solved_ids = {r.payload.get("problem_id") for r in all_rewards}
        achievement_specs = [("first-blood","First Blood",solved_count>=1),("five-solves","Consistent Solver",solved_count>=5),("ten-solves","Algorithm Engineer",solved_count>=10)]
        if problem["track_id"]=="dsa":
            dsa_solved_ids={r.payload.get("problem_id") for r in all_rewards if r.payload.get("track_id")=="dsa"}
            topic_counts={topic["id"]:len(dsa_solved_ids.intersection(topic["problem_ids"])) for topic in TOPIC_HIERARCHY}
            category_achievements=[
              ("array-initiate","Array Initiate",topic_counts.get("arrays",0)>=3),
              ("pointer-master","Pointer Master",topic_counts.get("linked-lists",0)>=2),
              ("stack-architect","Stack Architect",topic_counts.get("stacks",0)>=2),
              ("tree-explorer","Tree Explorer",topic_counts.get("trees",0)>=2),
              ("graph-navigator","Graph Navigator",topic_counts.get("graphs",0)>=2),
              ("debugging-specialist","Debugging Specialist","debug-kadane" in solved_ids),
              ("string-analyst","String Analyst",topic_counts.get("strings",0)>=2),
              ("recursion-explorer","Recursion Explorer",topic_counts.get("recursion",0)>=2),
              ("greedy-operator","Greedy Operator",topic_counts.get("greedy",0)>=2),
              ("dsa-grandmaster","DSA Grandmaster",sum(1 for value in topic_counts.values() if value>0)>=12 and len(dsa_solved_ids)>=30),
            ]
            achievement_specs.extend(category_achievements)
            if problem["track_id"]=="dsa" and result.get("evaluation",{}).get("method")=="execution-tests-plus-configured-model-advisory" and result.get("evaluation",{}).get("ai_review",{}).get("confidence")=="high" and all(d.get("earned")==d.get("max") for d in result.get("evaluation",{}).get("dimensions",[])[2:4]):
                achievement_specs.append(("complexity-master","Complexity Master",True))
        for aid, title, condition in achievement_specs:
            if condition and not db.scalar(select(Resource).where(Resource.resource_type=="engineering_achievement",Resource.title==aid)):
                db.add(Resource(resource_type="engineering_achievement",title=aid,status="earned",payload={"name":title,"unlocked_at":_now(),"trigger":"accepted challenge progression"})); achievements.append(title)
        track_rewards = db.scalars(select(Resource).where(Resource.resource_type=="engineering_reward",Resource.payload["track_id"].as_string()==problem["track_id"])).all()
        if len(track_rewards) >= 3:
            aid = f"track-{problem['track_id']}"
            if not db.scalar(select(Resource).where(Resource.resource_type=="engineering_achievement",Resource.title==aid)):
                db.add(Resource(resource_type="engineering_achievement",title=aid,status="earned",payload={"name":f"{problem['track_id']} Specialist","unlocked_at":_now()})); achievements.append(f"{problem['track_id']} Specialist")
    db.commit(); db.refresh(row)
    return {"attempt_id":row.id,"problem_id":problem_id,**result,"xp_awarded":awarded_xp,"achievements_unlocked":achievements}

def attempt_history(db: Session, problem_id: str | None = None, limit: int = 50) -> list[dict]:
    stmt = select(Resource).where(Resource.resource_type=="engineering_attempt").order_by(Resource.created_at.desc()).limit(min(100,max(1,limit)))
    rows = db.scalars(stmt).all()
    return [{"id":r.id,"title":r.title,"status":r.status,"created_at":r.created_at.isoformat() if r.created_at else None,**{k:v for k,v in r.payload.items() if k!="code"}} for r in rows if not problem_id or r.payload.get("problem_id")==problem_id]

def profile(db: Session) -> dict:
    attempts = db.scalars(select(Resource).where(Resource.resource_type=="engineering_attempt")).all()
    rewards = db.scalars(select(Resource).where(Resource.resource_type=="engineering_reward")).all()
    achievements = db.scalars(select(Resource).where(Resource.resource_type=="engineering_achievement")).all()
    pattern_rewards = db.scalars(select(Resource).where(Resource.resource_type=="pattern_reward")).all()
    pattern_attempts = db.scalars(select(Resource).where(Resource.resource_type=="pattern_attempt")).all()
    xp = sum(int(r.payload.get("xp",0)) for r in rewards) + sum(int(r.payload.get("xp",0)) for r in pattern_rewards)
    by_track = {}
    for reward in rewards: by_track[reward.payload.get("track_id","unknown")] = by_track.get(reward.payload.get("track_id","unknown"),0)+1
    by_language = {}
    for attempt in attempts:
        if attempt.status=="accepted": by_language[attempt.payload.get("language","unknown")] = by_language.get(attempt.payload.get("language","unknown"),0)+1
    solved_ids={r.payload.get("problem_id") for r in rewards}
    topic_mastery={topic["id"]:{"solved":len(solved_ids.intersection(topic["problem_ids"])),"available":len(topic["problem_ids"]),"mastery_percent":round(len(solved_ids.intersection(topic["problem_ids"]))/max(1,len(topic["problem_ids"]))*100)} for topic in TOPIC_HIERARCHY}
    ranked_topics=sorted(topic_mastery.items(),key=lambda item:item[1]["mastery_percent"],reverse=True)
    return {"problems_solved":len(rewards),"attempts":len(attempts),"accepted_attempts":sum(1 for a in attempts if a.status=="accepted"),"xp":xp,"level":1+xp//250,"rank":"Algorithm Engineer" if xp>=500 else "Junior Engineer" if xp>=150 else "Novice Engineer","track_mastery":by_track,"topic_mastery":topic_mastery,"strongest_topics":[{"topic":key,**value} for key,value in ranked_topics[:3] if value["solved"]],"needs_improvement":[{"topic":key,**value} for key,value in ranked_topics[-3:] if value["solved"]<value["available"]],"recommended_topics":[topic["id"] for topic in TOPIC_HIERARCHY if topic_mastery[topic["id"]]["solved"]==0][:5],"language_distribution":by_language,"pattern_attempts":len(pattern_attempts),"patterns_recognized":len(pattern_rewards),"achievements":[{"id":a.title,**a.payload} for a in achievements]}


def _daily_streak(db: Session) -> int:
    rows=db.scalars(select(Resource).where(Resource.resource_type=="daily_challenge",Resource.status=="completed")).all()
    completed={str(row.payload.get("date")) for row in rows}
    cursor=datetime.now(timezone.utc).date()
    if cursor.isoformat() not in completed: cursor-=timedelta(days=1)
    streak=0
    while cursor.isoformat() in completed:
        streak+=1;cursor-=timedelta(days=1)
    return streak


def daily_challenge(db: Session) -> dict[str, Any]:
    today=datetime.now(timezone.utc).date().isoformat()
    row=db.scalar(select(Resource).where(Resource.resource_type=="daily_challenge",Resource.title==today))
    if not row:
        pool=sorted(problem_id for problem_id,problem in PROBLEMS.items() if problem["track_id"]=="dsa" and problem["difficulty"] in {"easy","medium"})
        digest=hashlib.sha256(today.encode()).hexdigest()
        problem_id=pool[int(digest[:12],16)%len(pool)]
        row=Resource(resource_type="daily_challenge",title=today,status="active",payload={"date":today,"problem_id":problem_id,"created_at":_now()})
        db.add(row);db.commit();db.refresh(row)
    return {"date":today,"problem":get_problem(row.payload["problem_id"]),"completed":row.status=="completed","streak":_daily_streak(db)}


def mark_daily_challenge(db: Session, problem_id: str, result: dict[str, Any]) -> dict[str, Any]:
    today=datetime.now(timezone.utc).date().isoformat()
    row=db.scalar(select(Resource).where(Resource.resource_type=="daily_challenge",Resource.title==today))
    if not row or row.payload.get("problem_id")!=problem_id: raise ValueError("Submitted problem is not today's challenge")
    if result.get("status")=="accepted":
        row.status="completed";row.payload={**row.payload,"completed_at":_now(),"attempt_id":result.get("attempt_id"),"score":result.get("score")}
        db.commit();db.refresh(row)
    return {"completed":row.status=="completed","streak":_daily_streak(db),"daily_challenge":daily_challenge(db)}


def _interview_view(row: Resource) -> dict[str, Any]:
    payload=row.payload
    now=datetime.now(timezone.utc)
    expires=datetime.fromisoformat(payload["expires_at"])
    return {"id":row.id,"status":row.status,"track_id":payload["track_id"],"difficulty":payload["difficulty"],"duration_minutes":payload["duration_minutes"],"started_at":payload["started_at"],"expires_at":payload["expires_at"],"time_left_seconds":max(0,int((expires-now).total_seconds())),"questions":[{"problem_id":pid,"problem":get_problem(pid),"submitted":pid in payload.get("answers",{})} for pid in payload["problem_ids"]],"answers":payload.get("answers",{}),"score":payload.get("score")}


def has_active_interview(db: Session) -> bool:
    rows=db.scalars(select(Resource).where(Resource.resource_type=="engineering_interview",Resource.status=="active")).all()
    active=False
    for row in rows:
        if datetime.now(timezone.utc)>=datetime.fromisoformat(row.payload["expires_at"]): row.status="expired"
        else: active=True
    if rows: db.commit()
    return active


def start_interview(db: Session, track_id: str, difficulty: str="medium", duration_minutes: int=45) -> dict[str, Any]:
    if has_active_interview(db): raise PermissionError("An interview session is already active")
    if track_id not in {track["id"] for track in TRACKS}: raise ValueError("Unknown engineering track")
    if difficulty not in {"easy","medium","advanced","mixed"}: raise ValueError("Unsupported interview difficulty")
    if duration_minutes not in {15,30,45,60}: raise ValueError("Interview duration must be 15, 30, 45 or 60 minutes")
    pool=[pid for pid,p in PROBLEMS.items() if p["track_id"]==track_id and (difficulty=="mixed" or p["difficulty"]==difficulty)]
    if len(pool)<3: pool=[pid for pid,p in PROBLEMS.items() if p["track_id"]==track_id]
    if not pool: raise ValueError("No interview questions are available for this track")
    selected=random.SystemRandom().sample(pool,min(3,len(pool)))
    started=datetime.now(timezone.utc);expires=started+timedelta(minutes=duration_minutes)
    row=Resource(resource_type="engineering_interview",title=f"{track_id} interview · {started.isoformat()}",status="active",payload={"track_id":track_id,"difficulty":difficulty,"duration_minutes":duration_minutes,"started_at":started.isoformat(),"expires_at":expires.isoformat(),"problem_ids":selected,"answers":{}})
    db.add(row);db.commit();db.refresh(row)
    return _interview_view(row)


def get_interview(db: Session, session_id: int) -> dict[str, Any]:
    row=db.scalar(select(Resource).where(Resource.id==session_id,Resource.resource_type=="engineering_interview"))
    if not row: raise ValueError("Interview session not found")
    if row.status=="active" and datetime.now(timezone.utc)>=datetime.fromisoformat(row.payload["expires_at"]):
        row.status="expired";db.commit();db.refresh(row)
    return _interview_view(row)


def interview_history(db: Session, limit: int=20) -> list[dict[str, Any]]:
    rows=db.scalars(select(Resource).where(Resource.resource_type=="engineering_interview").order_by(Resource.created_at.desc()).limit(min(50,max(1,limit)))).all()
    return [{"id":row.id,"status":row.status,"track_id":row.payload.get("track_id"),"difficulty":row.payload.get("difficulty"),"started_at":row.payload.get("started_at"),"score":row.payload.get("score")} for row in rows]


def submit_interview_answer(db: Session, session_id: int, problem_id: str, language: str, code: str, approach: str="", explanation: str="") -> dict[str, Any]:
    row=db.scalar(select(Resource).where(Resource.id==session_id,Resource.resource_type=="engineering_interview"))
    if not row: raise ValueError("Interview session not found")
    if row.status!="active": raise PermissionError("Interview session is not active")
    if datetime.now(timezone.utc)>=datetime.fromisoformat(row.payload["expires_at"]):
        row.status="expired";db.commit();raise PermissionError("Interview time has expired")
    if problem_id not in row.payload.get("problem_ids",[]): raise ValueError("Problem is not part of this interview")
    answers=dict(row.payload.get("answers",{}))
    if problem_id in answers: raise ValueError("This interview question has already been submitted")
    result=submit_solution(db,problem_id,language,code,explanation,approach)
    answers[problem_id]={"attempt_id":result["attempt_id"],"status":result["status"],"score":result.get("score"),"functional_score":result.get("functional_score"),"submitted_at":_now()}
    payload={**row.payload,"answers":answers}
    if len(answers)>=len(row.payload.get("problem_ids",[])):
        row.status="completed";payload["score"]=round(sum(float(answer.get("functional_score",0)) for answer in answers.values())/max(1,len(answers)))
    row.payload=payload;db.commit();db.refresh(row)
    return {"result":result,"session":_interview_view(row)}


def mentor(problem_id: str, mode: str, language: str, code: str = "", question: str = "", hint_level: int = 1) -> dict:
    problem = PROBLEMS.get(problem_id)
    if not problem: raise ValueError("Engineering problem not found")
    if mode not in {"logic","example","pseudocode","flowchart","complexity","debug","optimize","review","interview","hint"}: raise ValueError("Unsupported mentor mode")
    lang_name = "Hindi" if language.lower().startswith("hi") else "English"
    if mode == "hint":
        hints = HINTS.get(problem_id, [problem["approach"]])
        index = max(0,min(len(hints)-1,hint_level-1))
        return {"mode":mode,"language":lang_name,"hint_level":index+1,"content":hints[index],"more_hints":index+1<len(hints),"source":"curated-progressive-hints"}
    if mode == "example": content = "Walkthrough: " + (problem["examples"][0]["stdin"] if problem["examples"] else "Start with a small input, trace each state change and verify the output.") + "\nExpected: " + (problem["examples"][0]["expected"] if problem["examples"] else "Use the problem requirements as the oracle.")
    elif mode == "pseudocode": content = problem["approach"] + "\n\nPseudocode:\n" + _pseudo(problem_id)
    elif mode == "flowchart": content = _flowchart(problem_id)
    elif mode == "complexity": content = "Expected approach: " + problem["approach"] + "\nState the complexity of your own implementation separately; do not assume the expected complexity proves your code achieves it."
    elif mode == "debug": content = "Debug checklist:\n1. Reproduce the failing visible case.\n2. Check input parsing and boundary values.\n3. Trace loop invariants and index updates.\n4. Test empty/singleton/negative/duplicate cases where constraints permit.\n5. Compare actual and expected output exactly.\n" + ("\nYour code was provided for contextual review." if code else "Paste your code to make this review contextual.")
    elif mode == "optimize": content = "Optimization direction: " + problem["approach"] + "\nCompare asymptotic complexity, auxiliary memory and constant factors; preserve correctness on edge cases."
    elif mode == "review": content = "Static review is advisory. Check input validation, edge cases, invariants, naming and complexity. Automated tests determine correctness; complexity and code quality are not automatically certified in this local baseline."
    elif mode == "interview": content = f"Interview follow-up: Explain why your chosen pattern is appropriate for {problem['title']}. What invariant does it maintain, and which edge case would most likely break a naive implementation?"
    else: content = problem["approach"]
    if lang_name == "Hindi":
        hindi_hints = {
          "two-sum":["हर संख्या के लिए सोचें कि लक्ष्य तक पहुँचने के लिए कौन-सी दूसरी संख्या चाहिए।","क्या आप पहले देखे गए मान और उनके इंडेक्स को याद रख सकते हैं? Hash Map इस काम में मदद कर सकता है।","वर्तमान संख्या जोड़ने से पहले उसका complement खोजें, ताकि एक ही element दो बार इस्तेमाल न हो।","Pseudocode: खाली map बनाएँ; हर index और value पर complement निकालें; map में मिले तो दोनों index लौटाएँ; नहीं तो current value store करें।"],
          "max-subarray":["हर position पर सबसे अच्छा subarray या तो पिछले subarray को आगे बढ़ाता है या यहीं से शुरू होता है।","वर्तमान position तक का best sum और अब तक का global maximum रखें।","current = max(x, current + x); फिर best = max(best, current)।"],
          "sliding-window-max":["हर window में केवल वे candidates रखें जो अभी भी window के अंदर हैं।","Decreasing deque के पीछे से छोटे values हटाएँ।","Index store करें, expired indices हटाएँ और deque के front से maximum लें।"],
          "prefix-range-sum":["कई range queries के लिए हर बार पूरा range जोड़ना महँगा है।","पहले cumulative prefix sum एक बार बना लें।","Inclusive range l..r का उत्तर prefix[r+1] - prefix[l] होगा।"],
          "lower-bound":["उत्तर वह पहला index है जहाँ a[i] >= target सही होता है।","Search interval को [lo, hi) रखें।","यदि a[mid] >= target तो hi=mid, अन्यथा lo=mid+1 करें।"],
        }
        if mode == "hint" and problem_id in hindi_hints:
            content = hindi_hints[problem_id][min(hint_level-1, len(hindi_hints[problem_id])-1)]
        elif mode == "logic": content = "समस्या को छोटे steps में बाँटें। पहले input और constraints समझें, फिर सही data structure चुनें।\n\n" + problem["approach"]
        elif mode == "example": content = "उदाहरण को धीरे-धीरे trace करें। हर iteration में variables और data structure की state लिखें।\n\n" + content
        elif mode == "complexity": content = "Time complexity बताती है कि input बढ़ने पर समय कैसे बढ़ता है। Space complexity अतिरिक्त memory बताती है।\n\n" + content
        elif mode == "debug": content = "पहले failing input दोहराएँ। फिर index boundaries, loop invariant, empty/singleton input और duplicate values जाँचें।\n\n" + content
        else: content = "हिंदी में मार्गदर्शन:\n" + content
    return {"mode":mode,"language":lang_name,"content":content,"source":"curated-problem-mentor","code_highlights":[],"speech_text":content}

def _pseudo(problem_id: str) -> str:
    snippets = {
      "two-sum":"seen = empty map\nfor each index i and value x:\n    complement = target - x\n    if complement exists in seen: return seen[complement], i\n    seen[x] = i",
      "max-subarray":"current = first value\nbest = first value\nfor each remaining value x:\n    current = max(x, current + x)\n    best = max(best, current)\nreturn best",
      "sliding-window-max":"deque = empty\nfor each index i:\n    remove expired indices from front\n    remove smaller/equal values from back\n    append i\n    when window is full, output value at front",
      "prefix-range-sum":"prefix[0] = 0\nfor i from 0 to n-1: prefix[i+1] = prefix[i] + a[i]\nfor each [l,r]: output prefix[r+1] - prefix[l]",
      "lower-bound":"lo = 0; hi = n\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if a[mid] >= target: hi = mid\n    else: lo = mid + 1\nreturn lo if lo < n else -1",
      "graph-shortest-path":"dist[source] = 0; all other dist = infinity\npush (0, source) into min-heap\nwhile heap not empty:\n    pop smallest (distance, node)\n    if distance is stale: continue\n    for each neighbor and weight:\n        if distance + weight improves neighbor:\n            update distance and push new pair\nreturn dist[target] or -1",
      "merge-sort":"mergeSort(left, right):\n    if range has at most one item: return\n    mid = (left + right) // 2\n    mergeSort(left, mid)\n    mergeSort(mid + 1, right)\n    merge both sorted halves",
      "ship-capacity":"lo = max(weights); hi = sum(weights)\nwhile lo < hi:\n    mid = (lo + hi) // 2\n    if days_needed(mid) <= deadline: hi = mid\n    else: lo = mid + 1\nreturn lo",
      "dsu-components":"find(x):\n    if parent[x] != x: parent[x] = find(parent[x])\n    return parent[x]\nunion(a,b):\n    find both roots; attach smaller tree to larger",
      "graph-dfs":"dfs(u):\n    visited[u] = true\n    output u\n    for v in sorted(neighbors[u]):\n        if not visited[v]: dfs(v)",
      "kruskal-mst":"sort edges by weight\ninitialize DSU\nfor edge (u,v,w) in sorted edges:\n    if find(u) != find(v):\n        union(u,v); total += w\nreturn total if n-1 edges selected else -1",
      "quick-sort":"quickSort(lo,hi):\n    if lo >= hi: return\n    p = partition(array,lo,hi)\n    quickSort(lo,p-1)\n    quickSort(p+1,hi)",
      "infix-postfix":"for token in expression:\n    if operand: append to output\n    elif opening parenthesis: push\n    elif closing parenthesis: pop until opening\n    else: pop higher precedence operators, then push token\npop remaining operators",
      "coin-change-min":"dp[0] = 0; other dp = infinity\nfor amount x from 1 to target:\n    for coin in coins:\n        if coin <= x: dp[x] = min(dp[x], dp[x-coin] + 1)\nreturn dp[target] or -1",
      "huffman-cost":"push all frequencies into minHeap\ncost = 0\nwhile heap size > 1:\n    a = popMin(); b = popMin()\n    merged = a + b\n    cost += merged; push(merged)\nreturn cost",
      "reverse-linked-list":"previous = null; current = head\nwhile current exists:\n    next = current.next\n    current.next = previous\n    previous = current\n    current = next\nhead = previous",
    }
    snippets.update({
      "frontend-cart-state":"state = map product_id -> {price, quantity}\nfor action in actions:\n    validate product ID and positive quantity\n    apply add/remove/set_quantity immutably\n    delete products whose quantity becomes zero\nsubtotal = sum(price * quantity)\nreturn sorted items, subtotal and distinct count",
      "frontend-infinite-scroll":"loaded = empty set\nfor requested page:\n    if page is valid and not loaded: add page\nloaded_items = min(total_items, len(loaded) * page_size)\nhas_more = loaded_items < total_items\nreturn sorted loaded pages and state",
      "backend-url-shortener":"for each URL with insertion ID starting at 1:\n    code = base62(ID)\n    persist code -> original URL mapping\n    emit code and URL",
      "backend-job-queue":"for each job in FIFO order:\n    attempts = min(success_after, max_attempts)\n    if success_after is within retry budget: mark COMPLETED\n    else: mark DEAD_LETTER\n    emit job ID, attempts and state",
      "database-customer-ltv":"SELECT customer_id, SUM(amount) AS lifetime_value\nFROM orders WHERE status = 'paid'\nGROUP BY customer_id\nORDER BY lifetime_value DESC, customer_id ASC",
      "database-ledger-reconciliation":"for each transfer:\n    validate accounts, amount and sender balance\n    if invalid: increment rejected count; continue\n    atomically debit sender and credit receiver\nreturn sorted balances and rejected count",
      "api-pagination":"cursor = max(0, valid cursor)\npage = items[cursor : cursor + limit]\nnext_cursor = cursor + len(page) if more items else null\nreturn page, cursor and has_more",
      "api-idempotency":"for each request:\n    if key is empty: reject\n    elif key already exists: count replay\n    else: store key and apply side effect once\nreturn processed count, replay count and total",
      "ml-classification-metrics":"initialize TP, FP, FN, TN = 0\nfor each actual/predicted pair: update one confusion cell\nprecision = TP/(TP+FP) with zero guard\nrecall = TP/(TP+FN) with zero guard\nF1 = harmonic mean with zero guard",
      "ml-temporal-leakage":"for each record:\n    flag target/label/outcome aliases\n    flag feature timestamps later than prediction_time\nreturn sorted unique leaked record IDs",
      "llm-token-budget":"remaining = limit - system_tokens - output_tokens\ninclude history in original order while it fits\nsort retrieved chunks by descending score\ninclude each chunk only when it fits\nreturn selected history and chunk IDs",
      "llm-structured-output":"try parse candidate as JSON object\nif parsing fails: return error=true\nmissing = required keys - actual keys\nunexpected = actual keys - required keys\nvalid = both sets are empty",
      "rag-chunking":"size = clamp(chunk_size); overlap = clamp(overlap, 0, size-1)\nstart = 0\nwhile start < text length:\n    emit text[start : start+size]\n    start = start + size - overlap\nreturn chunks",
      "rag-retrieval-eval":"relevant = unique relevant IDs\nranked = retrieved IDs in order\nhits = intersection(relevant, ranked)\nrecall = hits / relevant count\nprecision = hits / ranked count\nMRR = reciprocal rank of first relevant result",
      "agent-planning":"validate unique task IDs and dependency references\ncompute indegree for each task\npush zero-indegree tasks into min-heap\nwhile heap not empty: emit smallest task; decrement dependents\nvalid = emitted task count equals total tasks",
      "agent-tool-approval":"for each requested tool:\n    allowed = tool in capability allowlist\n    if tool requires approval: allowed &= explicit approval exists\nreturn ordered decisions and allowed count",
      "system-design-cache":"identify read/write paths and consistency target\ndefine cache keys, TTL and invalidation\nprotect hot keys and prevent stampedes\ndefine stale-read and database fallback policy\nmodel failure modes, scaling and cost trade-offs",
      "agent-memory":"deduplicate records by key using importance then timestamp\nfilter records whose values contain any query term\nsort by importance descending, created descending, key ascending\nreturn the first three keys",
      "agent-orchestration":"completed = empty set; waves = []\nwhile unfinished tasks remain:\n    ready = tasks whose dependencies are completed\n    if ready is empty: return invalid cycle\n    wave = first max_parallel IDs from sorted ready\n    append wave; mark every wave task completed\nreturn waves",
      "bpe-tokenizer":"tokens = list(text characters)\nfor (left,right) in merges in rank order:\n    scan tokens from left to right\n    when adjacent pair matches: emit left+right and advance by 2\n    otherwise emit current token and advance by 1\nreturn tokens",
      "llm-evaluation":"normalize reference and candidate\nexact_match = normalized texts equal\ncoverage = required terms present / required terms count\nforbidden_hits = sorted forbidden terms present\nreturn metrics",
      "system-design-notifications":"accept event with idempotency key\ncheck user preferences and channel policy\npersist delivery intent and enqueue work\nretry with bounded backoff; fail over providers\nrecord delivery status and dead-letter failures",
    })
    return snippets.get(problem_id,"Validate the input, define the invariant, process each item once and return the required output.")

def _flowchart(problem_id: str) -> str:
    diagrams = {
      "two-sum":"flowchart TD\n A([Start]) --> B[Read array and target]\n B --> C[Create empty seen map]\n C --> D[Read current value x]\n D --> E[Compute target - x]\n E --> F{Complement in map?}\n F -- Yes --> G[Return stored index and current index]\n F -- No --> H[Store x and index]\n H --> D\n G --> I([End])",
      "max-subarray":"flowchart TD\n A([Start]) --> B[Read first value]\n B --> C[Initialize current and best]\n C --> D[Read next value x]\n D --> E[current = max x, current + x]\n E --> F[best = max best, current]\n F --> G{More values?}\n G -- Yes --> D\n G -- No --> H[Print best] --> I([End])",
      "sliding-window-max":"flowchart TD\n A([Start]) --> B[Read array and k]\n B --> C[Initialize decreasing deque]\n C --> D[Evict expired indices]\n D --> E[Pop smaller values from back]\n E --> F[Push current index]\n F --> G{Window full?}\n G -- Yes --> H[Output deque front value]\n G -- No --> I{More values?}\n H --> I\n I -- Yes --> D\n I -- No --> J([End])",
      "prefix-range-sum":"flowchart TD\n A([Start]) --> B[Read array]\n B --> C[Build prefix sums once]\n C --> D[Read query l,r]\n D --> E[Answer prefix r+1 minus prefix l]\n E --> F{More queries?}\n F -- Yes --> D\n F -- No --> G([End])",
      "lower-bound":"flowchart TD\n A([Start]) --> B[Set lo=0, hi=n]\n B --> C{lo < hi?}\n C -- No --> H[Return index or -1]\n C -- Yes --> D[Compute mid]\n D --> E{a[mid] >= target?}\n E -- Yes --> F[hi = mid]\n E -- No --> G[lo = mid + 1]\n F --> C\n G --> C\n H --> I([End])",
      "reverse-linked-list":"flowchart TD\n A([Start]) --> B[prev = null, current = head]\n B --> C{current exists?}\n C -- No --> G[New head = prev] --> H([End])\n C -- Yes --> D[next = current.next]\n D --> E[current.next = prev]\n E --> F[Advance prev and current] --> C",
      "graph-bfs":"flowchart TD\n A([Start]) --> B[Enqueue start and mark visited]\n B --> C[Dequeue vertex]\n C --> D[Visit sorted unvisited neighbors]\n D --> E[Enqueue and mark each neighbor]\n E --> F{Queue non-empty?}\n F -- Yes --> C\n F -- No --> G([End])",
      "merge-sort":"flowchart TD\n A([Start]) --> B[Split array into halves]\n B --> C{Range has one item?}\n C -- No --> D[Recursively sort both halves]\n D --> E[Merge sorted halves]\n C -- Yes --> F[Return single item]\n E --> G([Sorted range])\n F --> G",
      "ship-capacity":"flowchart TD\n A([Start]) --> B[Set lower and upper capacity bounds]\n B --> C[Check midpoint capacity]\n C --> D{Days needed within deadline?}\n D -- Yes --> E[Reduce upper bound]\n D -- No --> F[Increase lower bound]\n E --> G{Bounds meet?}\n F --> G\n G -- No --> C\n G -- Yes --> H([Minimum capacity])",
      "graph-dfs":"flowchart TD\n A([Start]) --> B[Mark start visited]\n B --> C[Visit current vertex]\n C --> D[Choose next sorted unvisited neighbor]\n D --> E{Neighbor exists?}\n E -- Yes --> F[Recurse into neighbor] --> D\n E -- No --> G[Backtrack] --> H([End])",
      "kruskal-mst":"flowchart TD\n A([Start]) --> B[Sort edges by weight]\n B --> C[Initialize DSU]\n C --> D[Read next edge]\n D --> E{Endpoints in different sets?}\n E -- Yes --> F[Union sets and add weight]\n E -- No --> G[Skip edge]\n F --> H{n-1 edges selected?}\n G --> H\n H -- No --> D\n H -- Yes --> I([MST cost])",
      "quick-sort":"flowchart TD\n A([Start]) --> B[Choose pivot]\n B --> C[Partition around pivot]\n C --> D[Sort left partition]\n D --> E[Sort right partition]\n E --> F([Sorted array])",
      "infix-postfix":"flowchart TD\n A([Start]) --> B[Read next token]\n B --> C{Operand?}\n C -- Yes --> D[Append to output]\n C -- No --> E{Operator or parenthesis?}\n E --> F[Apply precedence and stack rules]\n D --> G{More tokens?}\n F --> G\n G -- Yes --> B\n G -- No --> H[Pop remaining operators] --> I([Postfix output])",
      "coin-change-min":"flowchart TD\n A([Start]) --> B[Initialize dp[0]=0]\n B --> C[Process each amount]\n C --> D[Try every coin]\n D --> E[Relax dp[x] from dp[x-coin]+1]\n E --> F{More coins or amounts?}\n F -- Yes --> D\n F -- No --> G([Minimum coin count])",
      "huffman-cost":"flowchart TD\n A([Start]) --> B[Build min heap of frequencies]\n B --> C{Heap size > 1?}\n C -- Yes --> D[Pop two smallest]\n D --> E[Merge and add to total cost]\n E --> F[Push merged weight] --> C\n C -- No --> G([Return total cost])",
      "graph-shortest-path":"flowchart TD\n A([Start]) --> B[Initialize distances and min heap]\n B --> C{Heap empty?}\n C -- Yes --> H[Return target distance or -1] --> I([End])\n C -- No --> D[Pop smallest distance]\n D --> E{Entry stale?}\n E -- Yes --> C\n E -- No --> F[Relax outgoing edges and push improvements] --> C",
    }
    diagrams.update({
      "frontend-cart-state":"flowchart TD\n A([Start]) --> B[Initialize product map]\n B --> C[Read next action]\n C --> D{Valid product and quantity?}\n D -- No --> C\n D -- Yes --> E[Apply immutable state transition]\n E --> F{More actions?}\n F -- Yes --> C\n F -- No --> G[Derive subtotal and sorted items] --> H([End])",
      "frontend-infinite-scroll":"flowchart TD\n A([Start]) --> B[Read requested page]\n B --> C{Page valid and not loaded?}\n C -- No --> E{More requests?}\n C -- Yes --> D[Record page once] --> E\n E -- Yes --> B\n E -- No --> F[Calculate loaded count and hasMore] --> G([End])",
      "backend-url-shortener":"flowchart TD\n A([Start]) --> B[Read URL]\n B --> C[Allocate unique ID]\n C --> D[Encode ID as base62]\n D --> E[Persist code-to-URL mapping]\n E --> F{More URLs?}\n F -- Yes --> B\n F -- No --> G([End])",
      "backend-job-queue":"flowchart TD\n A([Start]) --> B[Dequeue next job]\n B --> C[Attempt job]\n C --> D{Succeeded within retry budget?}\n D -- Yes --> E[Mark completed]\n D -- No --> F[Move to dead-letter state]\n E --> G{More jobs?}\n F --> G\n G -- Yes --> B\n G -- No --> H([End])",
      "api-pagination":"flowchart TD\n A([Start]) --> B[Normalize cursor and limit]\n B --> C[Read stable ordered slice]\n C --> D{More items remain?}\n D -- Yes --> E[Return next cursor]\n D -- No --> F[Return null cursor]\n E --> G([Response])\n F --> G",
      "api-idempotency":"flowchart TD\n A([Start]) --> B[Read idempotency key]\n B --> C{Key valid?}\n C -- No --> H[Reject request]\n C -- Yes --> D{Key already stored?}\n D -- Yes --> I[Return original result]\n D -- No --> E[Apply side effect once] --> F[Persist key and result]\n H --> G([End])\n I --> G\n F --> G",
      "ml-classification-metrics":"flowchart TD\n A([Start]) --> B[Initialize confusion counts]\n B --> C[Read actual and predicted labels]\n C --> D[Update TP FP FN or TN]\n D --> E{More samples?}\n E -- Yes --> C\n E -- No --> F[Compute precision recall and F1] --> G([End])",
      "ml-temporal-leakage":"flowchart TD\n A([Start]) --> B[Read prediction timestamp]\n B --> C[Inspect feature provenance]\n C --> D{Target alias or future feature?}\n D -- Yes --> E[Flag record]\n D -- No --> F[Keep record]\n E --> G{More records?}\n F --> G\n G -- Yes --> C\n G -- No --> H([Leakage report])",
      "llm-token-budget":"flowchart TD\n A([Start]) --> B[Reserve system and output tokens]\n B --> C[Add history in order while it fits]\n C --> D[Sort retrieved chunks by score]\n D --> E{Chunk fits remaining budget?}\n E -- Yes --> F[Include chunk and reduce budget]\n E -- No --> G[Skip chunk]\n F --> H{More chunks?}\n G --> H\n H -- Yes --> E\n H -- No --> I([Context package])",
      "llm-structured-output":"flowchart TD\n A([Start]) --> B[Parse untrusted JSON]\n B --> C{Valid object?}\n C -- No --> D[Return parse error]\n C -- Yes --> E[Compare required and actual keys]\n E --> F[Return missing and unexpected keys] --> G([End])\n D --> G",
      "rag-chunking":"flowchart TD\n A([Start]) --> B[Clamp size and overlap]\n B --> C[Emit current text window]\n C --> D{End of document?}\n D -- No --> E[Advance by size minus overlap] --> C\n D -- Yes --> F([Chunk list])",
      "rag-retrieval-eval":"flowchart TD\n A([Start]) --> B[Read relevant and ranked IDs]\n B --> C[Calculate unique hits]\n C --> D[Compute Recall@K and Precision@K]\n D --> E[Find first relevant rank]\n E --> F([Return MRR])",
      "agent-planning":"flowchart TD\n A([Start]) --> B[Validate task graph]\n B --> C[Compute indegrees]\n C --> D[Push zero-indegree tasks to min heap]\n D --> E[Emit next task and release dependents]\n E --> F{Heap empty?}\n F -- No --> D\n F -- Yes --> G{All tasks emitted?}\n G -- Yes --> H([Valid plan])\n G -- No --> I([Cycle detected])",
      "agent-tool-approval":"flowchart TD\n A([Start]) --> B[Read requested tool]\n B --> C{In allowlist?}\n C -- No --> F[Reject]\n C -- Yes --> D{Approval required?}\n D -- No --> E[Allow]\n D -- Yes --> G{Explicit approval exists?}\n G -- Yes --> E\n G -- No --> F",
      "system-design-cache":"flowchart TD\n A([Start]) --> B[Define consistency and freshness]\n B --> C[Design cache keys and TTL]\n C --> D[Add invalidation and stampede controls]\n D --> E[Model hot keys and cache failure]\n E --> F[Define database fallback and trade-offs]",
      "agent-memory":"flowchart TD\n A([Start]) --> B[Deduplicate by key]\n B --> C[Filter by query terms]\n C --> D[Sort by importance and recency]\n D --> E[Return top three memories]",
      "agent-orchestration":"flowchart TD\n A([Start]) --> B[Find tasks with completed dependencies]\n B --> C{Ready tasks exist?}\n C -- No --> D([Cycle or invalid dependency])\n C -- Yes --> E[Select sorted batch up to max_parallel]\n E --> F[Mark batch completed]\n F --> G{All tasks complete?}\n G -- No --> B\n G -- Yes --> H([Execution waves])",
      "bpe-tokenizer":"flowchart TD\n A([Start]) --> B[Split text into characters]\n B --> C[Read next merge rule]\n C --> D[Replace adjacent matches left to right]\n D --> E{More merge rules?}\n E -- Yes --> C\n E -- No --> F([Subword tokens])",
      "llm-evaluation":"flowchart TD\n A([Start]) --> B[Normalize reference and candidate]\n B --> C[Compare exact match]\n C --> D[Measure required-term coverage]\n D --> E[Find forbidden terms]\n E --> F([Return evaluation metrics])",
      "system-design-notifications":"flowchart TD\n A([Start]) --> B[Accept idempotent event]\n B --> C[Check preferences and policy]\n C --> D[Persist delivery intent]\n D --> E[Queue delivery job]\n E --> F[Retry or fail over provider]\n F --> G[Record delivery status and dead letters]",
    })
    return diagrams.get(problem_id,"flowchart TD\n A([Start]) --> B[Read input]\n B --> C[Initialize state]\n C --> D{More input?}\n D -- Yes --> E[Update algorithm state]\n E --> D\n D -- No --> F[Produce result]\n F --> G([End])")
