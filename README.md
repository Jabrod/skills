# Jabrod skills

Free tools for people who build with AI. Add them to Claude Code, Codex, Cursor or another coding tool, then ask in your own words.

| Skill | Ask for it like this | What you need |
|---|---|---|
| [check-ai-answers](skills/check-ai-answers) | "Test my chatbot's answers and tell me what to fix" | Nothing. No account. |
| [ask-my-docs](skills/ask-my-docs) | "Put our refund policy in Context and answer from it" | A free Jabrod account |
| [make-media](skills/make-media) | "Make a hero image for this page" | A free Jabrod account, with 50 credits a month |

## Add them

**Claude Code**: type these two lines, one at a time.

```
/plugin marketplace add Jabrod/skills
/plugin install jabrod@jabrod
```

**Codex**: run these two lines in a terminal.

```
codex plugin marketplace add Jabrod/skills
codex plugin add jabrod@jabrod
```

**Cursor and others** (needs [Node.js](https://nodejs.org)):

```
npx skills add Jabrod/skills
```

## Start with check-ai-answers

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

The skill uses a small [Python](https://www.python.org/downloads/) script, version 3.9 or newer, with nothing to install.

## What leaves your computer

- **check-ai-answers** sends nothing to Jabrod. Your coding tool reads the questions and answers, as it reads the rest of your project. Your app is called once for each question, which can use your AI provider's credits.
- If you choose to upload the results to [Jabrod Evals](https://jabrod.com/evals), take out personal and confidential details first.
- **ask-my-docs** and **make-media** send the documents or descriptions you agree to, to your Jabrod account.
- You sign in to Jabrod in your browser. The skills never ask for your password.

## Help

Something wrong, or an idea for a skill? [Open an issue](https://github.com/Jabrod/skills/issues) or write to contact@jabrod.com.

Want to understand the ideas behind this? [Jabrod Learn](https://jabrod.com/learn) has free lessons on how AI works.

[MIT licence](LICENSE)
