# Jabrod skills

Free skills for people who build with AI agents. Each one fixes one problem you meet every week. They work in Claude Code, Codex, Grok Build (Cursor), VS Code and other tools that use skills.

```
npx skills add Jabrod/skills
```

| When this happens | Skill | Ask for it like this |
|---|---|---|
| It said "fixed", and the bug came back | [prove-the-fix](skills/prove-the-fix) | "Prove that this fix works" |
| One small request changed 14 files | [review-ai-changes](skills/review-ai-changes) | "What did you change that I didn't ask for?" |
| You are about to share your app | [check-before-launch](skills/check-before-launch) | "Check my app before I launch it" |
| You hit the usage limit by noon | [cut-token-use](skills/cut-token-use) | "Where do my tokens go?" |
| It adds a package you never heard of | [check-packages](skills/check-packages) | "Are these packages real?" |
| You found a skill online | [check-a-skill](skills/check-a-skill) | "Is this skill okay to install?" |
| You must explain code AI wrote | [explain-my-code](skills/explain-my-code) | "Help me understand this before my interview" |
| The new chat forgot everything | [save-my-place](skills/save-my-place) | "Save my place" |
| Your chatbot is sure, and wrong | [check-ai-answers](skills/check-ai-answers) | "Test my chatbot's answers" |
| The answer is in a file somewhere | [ask-my-docs](skills/ask-my-docs) | "Answer from our refund policy" |
| The page still has grey boxes | [make-media](skills/make-media) | "Make a hero image for this page" |

The first nine need no account. `make-media` uses a free [Jabrod](https://jabrod.com) account (video starts at Plus), and `ask-my-docs` needs one on [Plus or Pro](https://jabrod.com/pricing).

## Add them

**One skill**, in any tool (needs [Node.js](https://nodejs.org)):

```
npx skills add Jabrod/skills --skill prove-the-fix
```

**All of them in Claude Code**: type these two lines, one at a time.

```
/plugin marketplace add Jabrod/skills
/plugin install jabrod@jabrod
```

**All of them in Codex**: run these two lines in a terminal.

```
codex plugin marketplace add Jabrod/skills
codex plugin add jabrod@jabrod
```

The checks are small [Python](https://www.python.org/downloads/) scripts, version 3.9 or newer, with nothing to install.

## Why prove-the-fix

An agent was asked to make a coupon take 10 percent off, not 10 rupees off. It changed the code and added a test: an order of 100 should cost 90. The test passed.

It also passes with the bug still there. 100 minus 10 is 90 both ways.

```
WITH THE FIX: pass
WITHOUT THE FIX: pass

NOT PROVEN. The tests pass without the fix too, so they don't check it.
```

With an order of 200, the test fails on the old code and passes on the new code. Now it means something.

## Why check-ai-answers

Does your AI app make things up? This skill reads your project, writes up to 20 questions with known answers, asks your app, and tells you which half to fix: the search or the model.

This is from our practice app:

```
6 of 14 answers are right (43%).

The model had what it needed and still answered wrongly   5
The search did not find the right passage                 3

Start with the instructions to the model.
Most of the wrong answers come from there.

Is there a swimming pool?
  It said:       The fine for a lost room key is 350 rupees, paid at the office.
  Right answer:  Say it does not know
```

Change your app, ask for the check again, and it shows what got better and what broke.

No AI app yet? Practise on ours. It has real faults in it:

```
git clone https://github.com/Jabrod/skills.git
cd skills
```

Then ask your coding tool: "Test the answers of the app in the demo folder."

## What leaves your computer

- **The first nine** send nothing to Jabrod. **check-packages** asks the public npm and PyPI websites about package names.
- **check-ai-answers**: your coding tool reads the questions and answers, as it reads the rest of your project. Your app is called once for each question, which can use your AI provider's credits.
- If you choose to upload the results to [Jabrod Evals](https://jabrod.com/evals), take out personal and confidential details first.
- **ask-my-docs** and **make-media** send the documents or descriptions you agree to, to your Jabrod account.
- You sign in to Jabrod in your browser. The skills never ask for your password.

## Run the tests

```
python -m unittest discover tests
```

## Help

Something wrong, or an idea for a skill? [Open an issue](https://github.com/Jabrod/skills/issues) or write to contact@jabrod.com.

Want to understand the ideas behind this? [Jabrod Learn](https://jabrod.com/learn) has free lessons on how AI works.

[MIT licence](LICENSE)
