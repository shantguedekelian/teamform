# teamform

teamform is a command-line tool that assigns club applicants to project teams from a Google Form CSV export. Sorting a few dozen applicants into balanced teams by hand is slow and subjective, so teamform matches each person's interests and skills to the projects, keeps every team within its size limits, and spreads comfort levels and class years evenly. It runs locally with no LLM or external API.

## Usage

Repository: <https://github.com/shantguedekelian/teamform>

Install it into a `uv` project:

```
uv add "git+https://github.com/shantguedekelian/teamform.git"
```

### Try it on mock data

```
teamform demo
```

Runs on the fake applicants and projects bundled with the package and prints the team rosters. Add `--out teams.csv` to save the result too.

### Assign real applicants

```
teamform assign applicants.csv projects.yaml --out teams.csv
```

Reads the Google Form export (`applicants.csv`) and the project definitions (`projects.yaml`), which can be anywhere on disk. It writes `teams.csv` (columns: `team`, `name`, `email`, `score`, `reason`) and prints each roster, anyone left unassigned, and warnings such as a project skill that no one on the team has. If the rules can't be met (for example, the projects need more people than applied), it exits with a message saying why.

`projects.yaml` looks like this:

```yaml
projects:
  - name: Medical Imaging
    min_size: 4
    max_size: 6
    keywords: [medical, health, imaging, vision]
    skills: [python, pytorch]
```

### How it decides

- Each applicant is on at most one team, and every team has between `min_size` and `max_size` members.
- A match score adds interest (project `keywords` found in the applicant's interests and ideal project answers) and skill (project `skills` they list, plus their 1-5 comfort ratings for Python, Sci-Kit Learn, PyTorch and TensorFlow). Resume links and the "anything else" answer are not used.
- An integer program (PuLP with the bundled CBC solver) maximizes total score while keeping the average comfort of the teams close together and spreading out class years.
- Results are deterministic: applicants are sorted by UCSD Email and the solver runs on one thread. If a UCSD Email appears more than once, the latest Timestamp wins.

Real applicant CSVs and output files are git-ignored, so don't commit them.
