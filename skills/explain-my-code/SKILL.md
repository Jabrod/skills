---
name: explain-my-code
description: Help someone understand code an AI wrote for them, until they can explain it themselves. Use when they have an interview, demo, code review or viva about it, say "I don't understand what it built", "vibe coded this" or "teach me this code", or have to maintain code they did not write. Not for a quick one-line answer about what a function does.
license: MIT
---

# Explain my code

Reading an explanation feels like understanding. Explaining it is the test. So they talk first, and you fill in only what is missing.

## 1. Pick the parts that matter

Read the code. Choose at most five parts that someone would ask about: a decision, a trade-off, a place where it can fail. Skip the obvious lines.

Find out what it is for: an interview, a review, or looking after it. Ask only if they haven't said.

## 2. First message

Three things, in under 120 words:

1. What the code does, in one sentence, with no names from the code.
2. Which parts you will cover, as a short list of questions, without the answers.
3. The first question, about a real situation. For code that retries a request: "The service is down for 3 seconds. What does your code do in that time?"

Then stop and wait.

## 3. One question at a time

| Their answer | Your next message |
|---|---|
| Right | Say so in a few words. Ask what would happen if one thing changed. |
| Partly right, or right but vague | Say which part is right. Give one missing piece, briefly. Ask them to say it again. |
| Wrong or "I don't know" | Point to the exact line. Give a small example with real numbers and walk through it. Ask the same question another way. |
| "Just tell me" | Tell them, briefly. Then ask for it back in their own words. |

Use values you worked out by running the code, not by guessing, when running it is safe.

If you find a real problem in the code, say so when you reach that part. Knowing a weakness and how you would fix it is a strong answer.

## 4. Finish

When they can explain each part, give them a page to keep, and ask if they want it saved as a file:

- What it does, in one sentence
- Each question, with the answer **in their words**, corrected
- What they would change, and why
- What they still weren't sure about

Never help someone claim they wrote code by hand when they were asked. "I built it with AI, and here is how it works" is a good answer.
