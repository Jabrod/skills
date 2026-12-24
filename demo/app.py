"""A small question app with real faults in it, so you can practise finding them.

python demo/app.py "When does the gate close?"

It searches rules.txt and answers from the best match. A tiny stand-in takes the place
of an AI model, so it is free to run and gives the same answer every time.
"""
import json
import re
import sys
from pathlib import Path

RULES = Path(__file__).with_name("rules.txt").read_text(encoding="utf-8").strip().split("\n\n")


def words(text):
    return re.findall(r"[a-z]+", text.lower())


def search(question):
    """Return the rule that shares the most words with the question."""
    return max(RULES, key=lambda rule: len(set(words(rule)) & set(words(question))))


def model(question, passage):
    """Stands in for an AI model: repeats the first sentence of the passage it was given."""
    sentence = passage.split(". ", 1)[1].split(". ")[0].rstrip(".")
    return f"{sentence}."


def ask(question):
    passage = search(question)
    return {"answer": model(question, passage), "passages": [passage]}


if __name__ == "__main__":
    print(json.dumps(ask(" ".join(sys.argv[1:])), indent=2))
