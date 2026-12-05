"""Server-side Python challenge definitions. Test inputs/expected outputs are never exposed by the listing API."""
from __future__ import annotations

PYTHON_CHALLENGES: dict[str, dict] = {
    "sum-two-numbers": {
        "title": "Sum Two Numbers", "difficulty": "beginner", "category": "programming",
        "description": "Read two integers from standard input and print their sum.",
        "starter_code": "values = list(map(int, input().split()))\n# Print the sum of the two integers.\n",
        "tests": [
            {"label": "positive integers", "stdin": "2 3\n", "expected": "5\n"},
            {"label": "negative and positive", "stdin": "-8 3\n", "expected": "-5\n"},
            {"label": "zero values", "stdin": "0 0\n", "expected": "0\n"},
            {"label": "larger integers", "stdin": "123456 789012\n", "expected": "912468\n"},
        ],
    },
    "count-vowels": {
        "title": "Count Vowels", "difficulty": "beginner", "category": "strings",
        "description": "Read one line and print the number of English vowels (a, e, i, o, u), case-insensitively.",
        "starter_code": "text = input()\n# Count and print the vowels.\n",
        "tests": [
            {"label": "mixed word", "stdin": "Companion\n", "expected": "4\n"},
            {"label": "uppercase", "stdin": "EDUCATION\n", "expected": "5\n"},
            {"label": "no vowels", "stdin": "rhythm\n", "expected": "0\n"},
            {"label": "empty line", "stdin": "\n", "expected": "0\n"},
        ],
    },
    "binary-search-lower-bound": {
        "title": "Binary Search Lower Bound", "difficulty": "intermediate", "category": "dsa",
        "description": "Input: n, then n sorted integers, then target. Print the first index whose value is greater than or equal to target, or -1 if none exists.",
        "starter_code": "n = int(input())\nvalues = list(map(int, input().split()))\ntarget = int(input())\n# Implement O(log n) lower-bound search.\n",
        "tests": [
            {"label": "exact match", "stdin": "5\n1 3 5 7 9\n5\n", "expected": "2\n"},
            {"label": "between values", "stdin": "5\n1 3 5 7 9\n6\n", "expected": "3\n"},
            {"label": "duplicate boundary", "stdin": "6\n1 2 2 2 4 8\n2\n", "expected": "1\n"},
            {"label": "target below range", "stdin": "4\n3 5 7 9\n1\n", "expected": "0\n"},
            {"label": "target above range", "stdin": "3\n2 4 6\n8\n", "expected": "-1\n"},
        ],
    },
    "is-palindrome": {
        "title": "Normalized Palindrome", "difficulty": "beginner", "category": "strings",
        "description": "Read one line, ignore spaces/punctuation and case, and print True if its alphanumeric characters form a palindrome; otherwise print False.",
        "starter_code": "text = input()\n# Normalize and check the string.\n",
        "tests": [
            {"label": "simple palindrome", "stdin": "level\n", "expected": "True\n"},
            {"label": "mixed case and punctuation", "stdin": "A man, a plan, a canal: Panama!\n", "expected": "True\n"},
            {"label": "not a palindrome", "stdin": "Companion OS\n", "expected": "False\n"},
            {"label": "single character", "stdin": "x\n", "expected": "True\n"},
        ],
    },
    "factorial": {
        "title": "Factorial", "difficulty": "beginner", "category": "programming",
        "description": "Read a non-negative integer n and print n factorial. For negative input print Invalid.",
        "starter_code": "n = int(input())\n# Compute n! and handle negative input.\n",
        "tests": [
            {"label": "zero", "stdin": "0\n", "expected": "1\n"},
            {"label": "one", "stdin": "1\n", "expected": "1\n"},
            {"label": "small number", "stdin": "5\n", "expected": "120\n"},
            {"label": "larger number", "stdin": "10\n", "expected": "3628800\n"},
            {"label": "negative input", "stdin": "-3\n", "expected": "Invalid\n"},
        ],
    },
}


def public_challenges() -> list[dict]:
    return [{key: value for key, value in challenge.items() if key != "tests"} | {"id": challenge_id, "test_count": len(challenge["tests"])}
            for challenge_id, challenge in PYTHON_CHALLENGES.items()]
