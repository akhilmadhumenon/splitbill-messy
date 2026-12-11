# Zero-Friction Developer

HackCulture x Logitech. Bengaluru. SplitBill.

A two-hour workshop on repairing a real service with VS Code, Cursor, or Claude Code. The deck in the room is [index.html](index.html). Arrow keys move the slides.

---

## Bring this

- A laptop
- Git
- Python 3.11 or newer
- One of: VS Code with Copilot, Cursor, or Claude Code
- A GitHub account, and `gh auth login` on that account

You do not bring an MX Keypad. You do not need a Logitech account.

---

## Fork, then clone your fork

The starter is public: `akhilmadhumenon/splitbill-messy`.

```bash
gh repo fork akhilmadhumenon/splitbill-messy --clone
cd splitbill-messy
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Install this at home. The room network is a bad time to discover pip.

---

## The service is lying about dinner

Asha paid ₹100.00 for Dev, Rhea, and Asha, in that order.

Dev is first, so Dev owes ₹33.34. Rhea owes ₹33.33.

```bash
python -m app.demo
```

The starter does not say that. `pytest` still passes. Those tests are shallow. The score you compete on is a private contract.

---

## The rule you are restoring

Amounts are rupees, such as `"100.00"`.

Split the rupees evenly, down to ₹0.01. Each leftover ₹0.01 goes to the next earlier name in the expense.

Routes stay thin. A missing group is 404. A bad amount is 400 or 422, never 500. `O'Brien` is a valid name.

The full contract is [SPEC.md](../SPEC.md).

---

## Pick one IDE

Use the one you already have open.

- VS Code, with Copilot
- Cursor
- Claude Code

You will not install all three. The instructor will show the same repair in each.

---

## The keypad is the instructor's

Every demo has two paths.

The instructor fires one MX Keypad key. You use the command palette, a prompt file, or the terminal.

Same action. The keypad is there so you can see how little friction the physical key removes. Your score does not depend on owning one.

---

## How a score is made

Out of 100. The starter is under 40. The repairs from this session clear 70. The rest is yours.

- Contract, 30. Hidden checks. The starter fails most of them.
- Shape, 25. Ruff and complexity. The starter's tangled functions score almost nothing.
- Your tests, 45. Line coverage of `app/` from the tests you write. Coverage at or below 40% scores 0. 100% coverage takes the full 45.

The session gets the settlement right and covers the paths you were shown. The uncovered lines are the research. The checker clones your public fork. It does not run a workflow from your branch.

---

## Send the fork URL

Push your fork. It has to be public. The checker scores the default branch.

Open the checker: https://baseline-production-3bfd36c9.up.railway.app

Paste your public fork link and the city (`blr`). The leaderboard ranks each person by their best score.

You never get the reference solution. You get a score and a few hints.

---

## When we say pull, pull

During the workshop the starter gains a small contract change. You fetch the upstream repository and merge it.

Your fork stays yours. You do not get anyone else's fork.

---

## You are in

Clone the fork tonight if you can.

Run `python -m app.demo`.

Read SPEC.md once.

Bring the laptop.
