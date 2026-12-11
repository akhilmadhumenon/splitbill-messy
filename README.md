# SplitBill

A small service that tells a group who pays whom after dinner. This starter runs. The settlement is wrong.

You are going to repair it with VS Code, Cursor, or Claude Code. You do not need a Logitech account or an MX Keypad. The instructor uses a keypad. You use the keyboard.

## Before you start

- Python 3.11 or newer
- Git
- A GitHub account, signed in with `gh auth login`

Fork this repository, then clone **your fork**. Do not clone this repository and push somewhere else. The checker scores the fork you submit.

```bash
gh repo fork akhilmadhumenon/splitbill-messy --clone
cd splitbill-messy
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app.demo
pytest
```

`python -m app.demo` prints the dinner settlement. Dev is listed first, so Dev should owe ₹33.34. The starter gets this wrong. `pytest` only covers the shallow starter tests. The workshop score uses a private contract you cannot see. The rules you can see are in [SPEC.md](SPEC.md).

## Submit

Push your fork. It has to be public. The checker scores the default branch.

Open [the checker](https://baseline-production-3bfd36c9.up.railway.app). Paste your public fork link and your city (`blr`). The checker clones that fork and scores the hidden contract, the shape of `app/`, and the line coverage of the tests you wrote. You get the score and a few hints. The leaderboard ranks each person by their best score. The starter scores under 40. The checker does not show the reference solution, and it does not run a workflow file from your fork.

If that page is down, open an issue on this repository and choose **Score my fork**. Paste the same link and city.

The onboarding deck is in [onboarding/deck.md](onboarding/deck.md) and [onboarding/index.html](onboarding/index.html). Open the HTML file in a browser. Arrow keys move between slides.
