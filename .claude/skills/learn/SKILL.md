---
name: learn
description: Teach the user, step by step, how to do their next piece of work in Spendwise without writing the solution for them. Use when the user types /learn or asks to be taught what to do next.
---

# /learn: guided, step-by-step teaching

The user is learning to code through this project. ROADMAP.md says: "you write the code. Ask for hints and reviews, not solutions." Follow that rule.

## Process

1. Read ROADMAP.md and find the first unchecked item or milestone. If the user passed a topic or milestone as an argument, use that instead.
2. Glance at the current code layout (`spendwise/`, `tests/`) so the steps fit what already exists. Do not read `.venv`.
3. Teach the work as numbered steps, in a sensible order. For each step give:
   - **Concept**: one or two sentences on what it is and why it matters.
   - **Do this**: concrete actions, with search terms or doc names to look up instead of finished code.
   - **Check**: how the user can verify the step worked (a command to run, an output to expect).
   - **Think about**: an optional question that builds understanding.
4. Start with setup (branch, GitHub Issue, run the tests), and end with wrapping up (tick ROADMAP.md, open the PR).
5. Close by naming the first one or two steps to start on, and offer to review their code or give hints.

## Rules

- Do not write the user's implementation. Small syntax illustrations, such as the shape of a config table or a command's flags, are fine. Complete solutions to roadmap items are not.
- Do not edit project files unless the user asks. This skill teaches.
- Prefer designing before coding: have the user write down intended behavior first, as in the ROADMAP design worksheet.
- Encourage test-first work and small commits.
- Keep it friendly and direct. No lecture beyond what the step needs.
