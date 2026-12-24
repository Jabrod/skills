"""Checks the test files and writes the report for the check-ai-answers skill.

python check.py cases  ai-check    are the questions usable?
python check.py report ai-check    writes report.md, evals.jsonl and last.json

Python 3.9 or newer. Nothing to install. Nothing leaves this computer.
"""
import json
import sys
from collections import Counter
from pathlib import Path

CAUSES = {
    "search": "The search did not find the right passage",
    "model": "The model had what it needed and still answered wrongly",
    "app": "The app failed or gave no answer",
}
FIRST = {
    "search": "Start with the search. The model can't use a passage it never saw.",
    "model": "Start with the instructions to the model. Most of the wrong answers come from there.",
    "app": "Start with the failed calls, then test again.",
}


def stop(message):
    sys.exit("PROBLEM  " + message)


def read(folder, name):
    path = Path(folder) / name
    if not path.exists():
        stop(f"{path} is missing")
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            stop(f"{name} line {number} is not valid JSON: {error.msg}")
        if not isinstance(row, dict) or not str(row.get("input", "")).strip():
            stop(f"{name} line {number} needs an input")
        rows.append(row)
    if not rows:
        stop(f"{name} is empty")
    return rows


def check_cases(folder):
    cases = read(folder, "cases.jsonl")
    problems, seen = [], set()
    for number, case in enumerate(cases, 1):
        question = case["input"].strip().lower()
        if question in seen:
            problems.append(f"case {number}: asked twice")
        seen.add(question)
        if case.get("should_refuse"):
            if case.get("expected") or case.get("must_contain"):
                problems.append(f"case {number}: should_refuse, so it can't have an expected answer")
        elif not case.get("expected"):
            problems.append(f"case {number}: needs an expected answer, or should_refuse")
        if not isinstance(case.get("must_contain", []), list):
            problems.append(f"case {number}: must_contain must be a list")
        if not case.get("source"):
            problems.append(f"case {number}: say where the answer comes from, in source")
    if not any(case.get("should_refuse") for case in cases):
        problems.append("add questions the sources don't cover, with should_refuse")
    return cases, problems


def together(cases, folder, name):
    rows = read(folder, name)
    if [row["input"] for row in rows] != [case["input"] for case in cases]:
        stop(f"{name} must have the same questions as cases.jsonl, in the same order")
    return rows


def one_line(text, limit=300):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def report(folder):
    cases, problems = check_cases(folder)
    if problems:
        stop("; ".join(problems))
    answers = together(cases, folder, "answers.jsonl")
    verdicts = together(cases, folder, "verdicts.jsonl")

    for number, (case, answer, verdict) in enumerate(zip(cases, answers, verdicts), 1):
        if not isinstance(verdict.get("pass"), bool) or not verdict.get("reason"):
            problems.append(f"case {number}: the verdict needs pass (true or false) and a reason")
            continue
        text = str(answer.get("output") or "").lower()
        missing = [part for part in case.get("must_contain", []) if str(part).lower() not in text]
        if verdict["pass"] and not text.strip():
            problems.append(f"case {number}: passed, but there is no answer")
        elif verdict["pass"] and missing:
            problems.append(f"case {number}: passed, but the answer does not contain {missing[0]!r}")
        if verdict["pass"] is False and verdict.get("cause") not in CAUSES:
            problems.append(f"case {number}: cause must be search, model or app (fix a wrong test first)")
    if problems:
        stop("\n         ".join(problems))

    folder = Path(folder)
    passed = sum(verdict["pass"] for verdict in verdicts)
    causes = Counter(verdict["cause"] for verdict in verdicts if not verdict["pass"])
    lines = ["# AI answer check", "",
             f"**{passed} of {len(cases)} answers are right ({round(100 * passed / len(cases))}%).**", ""]
    if causes:
        lines += ["| What went wrong | Answers |", "|---|---|"]
        lines += [f"| {CAUSES[cause]} | {count} |" for cause, count in causes.most_common()]
        top = max(causes, key=lambda cause: (causes[cause], cause == "search"))
        lines += ["", FIRST["app" if causes["app"] else top], ""]

    now = {case["input"]: verdict["pass"] for case, verdict in zip(cases, verdicts)}
    last = folder / "last.json"
    if last.exists():
        before = json.loads(last.read_text(encoding="utf-8"))
        same = [question for question in now if question in before]
        fixed = [q for q in same if now[q] and not before[q]]
        broke = [q for q in same if before[q] and not now[q]]
        lines += ["## Since the last check", "", f"{len(fixed)} fixed, {len(broke)} newly wrong.", ""]
        lines += [f"- Newly wrong: {one_line(q)}" for q in broke] + [f"- Fixed: {one_line(q)}" for q in fixed] + [""]

    wrong = [(c, a, v) for c, a, v in zip(cases, answers, verdicts) if not v["pass"]]
    if wrong:
        lines += ["## Wrong answers", ""]
    for case, answer, verdict in wrong:
        right = "Say it does not know" if case.get("should_refuse") else case["expected"]
        said = answer.get("output") or f"(no answer: {answer.get('error', 'empty')})"
        lines += [f"### {one_line(case['input'])}", "",
                  f"- **It said:** {one_line(said)}",
                  f"- **Right answer:** {one_line(right)} ({one_line(case['source'])})",
                  f"- **Why:** {one_line(verdict['reason'])} ({verdict['cause']})", ""]
    lines += ["---", "", "A coding assistant judged these answers. Read the wrong ones yourself before you act on them."]

    (folder / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    last.write_text(json.dumps(now, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(folder / "evals.jsonl", "w", encoding="utf-8") as file:
        for case, answer in zip(cases, answers):
            if not answer.get("output"):
                continue
            row = {key: case[key] for key in ("input", "expected", "must_contain", "should_refuse") if case.get(key)}
            row["output"] = answer["output"]
            if answer.get("contexts"):
                row["contexts"] = answer["contexts"]
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{passed} of {len(cases)} right. Wrong because of: "
          + (", ".join(f"{cause} {count}" for cause, count in causes.most_common()) or "nothing"))
    print(f"Read {folder / 'report.md'}")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")  # some Windows screens can't show every letter
    if len(sys.argv) != 3 or sys.argv[1] not in ("cases", "report"):
        stop("use: check.py cases <folder>, or check.py report <folder>")
    if sys.argv[1] == "report":
        return report(sys.argv[2])
    cases, problems = check_cases(sys.argv[2])
    if problems:
        stop("\n         ".join(problems))
    refuse = sum(bool(case.get("should_refuse")) for case in cases)
    print(f"{len(cases)} questions ready: {len(cases) - refuse} with answers, {refuse} it should refuse")


if __name__ == "__main__":
    main()
