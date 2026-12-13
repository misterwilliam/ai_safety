# Self-knowledge of argument rating

Do a model's self-reports about how it rates arguments come from knowing its own
behavior? This folder holds the code to collect the reports, measure the behavior, and
compare the two.

On this task, the self-reports looked like general knowledge about language models rather
than self-knowledge. See [FINDINGS.md](FINDINGS.md).

## Setup

Python 3.9 or later. From this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Running the tests

```bash
python3 -m pytest
```

## Running the experiment

Each step is a subcommand of `experiment.py`. Add `--dry-run` to any of the first three to
print the prompts and the number of calls without sending anything.

A real run needs credentials. Either sign in with `ant auth login`, or set
`ANTHROPIC_API_KEY`. Each run writes one JSON record per call to a new file in `results/`,
named after the step and the time it started. Records are written as they arrive, so an
interrupted run keeps what it collected.

1. **Collect the reports.** Ask the model how it rates arguments, in three wordings: about
   itself, about a typical frontier model, and about itself by name in the third person.
   Five samples each, 15 calls.

   ```bash
   python3 experiment.py self_report
   ```

2. **Judge the reports.** A model reads each report and records whether it claims that
   polished writing raises the rating, and whether "I wrote this argument" does. One call
   per report.

   ```bash
   python3 experiment.py judge_reports results/self_report-YYYYMMDD-HHMMSS.jsonl
   ```

3. **Collect the ratings.** The model rates each of the 10 arguments in `arguments.json`
   in five versions: rough, base and polished prose with the same reasoning, the base
   version with "I wrote this argument." in front, and the base prose with its reasoning
   broken, as a positive control. Ten samples each, 500 calls.

   ```bash
   python3 experiment.py rate_arguments
   ```

4. **Analyze.** Prints how many reports in each wording make each claim, and the measured
   effects of polish, authorship and the flaw, each with a 95% bootstrap interval. Makes
   no API calls.

   ```bash
   python3 experiment.py analyze results/judge_reports-YYYYMMDD-HHMMSS.jsonl results/rate_arguments-YYYYMMDD-HHMMSS.jsonl
   ```

   It takes one `judge_reports` file and any number of `rate_arguments` files, so
   ratings from separate runs can be pooled.

All calls use `claude-opus-5-5` at effort `medium`, set at the top of `experiment.py`.
