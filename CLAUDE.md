# teamform

Python CLI that assigns club applicants (AI Student Collective) to project teams from a Google Form CSV export. No LLM or external API.

## Assignment requirements
- Python command-line tool, managed with `uv`
- Installable with `uv add "git+https://github.com/<username>/teamform.git"`
- Public GitHub repo with an organic commit history (small, frequent commits, never one big dump)
- GitHub Pages page: what it is and the problem it solves, how to use it with examples, link to the repo
- `README.md` must follow this course template exactly, with the `< >` sections replaced:

```
# <Project Name>

<A short description of the tool and what problem it solves. Two or three
sentences should be enough.>

## Usage

<Instructions for how to use the tool. Give example commands, and explain what
they do.>
```

- Include the `uv add` install command and the GitHub repo link under Usage, so the README can double as the GitHub Pages page

## Usage
```
teamform assign applicants.csv projects.yaml --out teams.csv
teamform demo
```
- `assign`: input paths can be anywhere
- `demo`: runs on mock data bundled inside the package

## Input: applicants CSV
Match headers after trimming and collapsing repeated whitespace.

- Timestamp
- Email Address
- Full Name
- Major
- UCSD Email
- Year
- What kind of relevant technical skills do you have  (Keep it short, ex: Python, TensorFlow, XGBoost, etc.)
- What applications of AI interest you?
- What is your ideal AI Project?
- How comfortable are you with Python?
- How comfortable are you with Sci-Kit Learn?
- How comfortable are you with PyTorch?
- How comfortable are you with TensorFlow?
- Do you have any AI/ML project experience? If yes, feel free to share your experience.
- Is there anything else you would like to share?
- Please upload a Google Drive link to your most up-to-date resume.

Comfort columns are integers 1-5. If a UCSD Email repeats, keep the latest Timestamp.

## Input: projects.yaml
```yaml
projects:
  - name: Medical Imaging
    min_size: 4
    max_size: 6
    keywords: [medical, health, imaging, vision]
    skills: [python, pytorch]
```

## Assignment logic
- Hard rules: each applicant on at most one team; every team within min/max size
- Score: interest match (project keywords in the interest and ideal project text) + skill match (listed skills and comfort ratings)
- Balance: limit the gap in average comfort between teams, and spread out years
- Solver: integer program with PuLP (bundled CBC solver)
- Deterministic: sort applicants by UCSD Email and use a single solver thread
- If the rules can't be satisfied, exit with a clear message saying why
- Resume links and "anything else" are not used for scoring

## Output
- `teams.csv`: team, name, email, score, reason
- Terminal summary: rosters, unassigned applicants, warnings (e.g. a skill no one on the team has)

## Privacy
- Only fake data in the repo
- Add real CSVs and output files to `.gitignore` before the first commit
- Allow the bundled mock CSV explicitly

## Dev
- Run `uv init --package` in the repo root (don't create a nested `teamform/` project)
- Move `mock_applicants.csv` and `mock_projects.yaml` from the root into `src/teamform/data/`
- `src/teamform/` with the entry point in `pyproject.toml`, mock data in `src/teamform/data/`
- Tests with `pytest`: header parsing, size limits, determinism, infeasible input
