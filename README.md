# claim-check

Enter a claim about a substance to see which studies tested it in people. A model reads titles and abstracts while the code checks quotes and counts studies.

## Example result

The [saved check](examples/sore-elbow.json) ran on 24 December 2026.

```
BPC-157 helps a sore elbow
No study in people found for this
127 abstracts read
4 studies in people asked other questions
8 of 8 quotes match the paper word for word
```

## Run it

You need Git and Python 3.11 or newer. The page needs no extra Python packages. We tested it on macOS and Linux. Windows is untested.

```
git clone https://github.com/DarrenZal/claim-check
cd claim-check
python3 -m claim_check --serve
```

Open [the local page](http://127.0.0.1:8157/). If the terminal says port 8157 is busy, run this command and open the address it prints.

```
python3 -m claim_check --serve --port 8158
```

Under **Saved results**, click **BPC-157 helps a sore elbow**. This works offline without a model. Click a participant count to see the sentence it came from.

A new check needs internet access and a model. Install [Claude Code](https://code.claude.com/docs/en/setup), bring it up to date and sign in, or choose another model below. With Claude, a check takes about a minute.

If a check says that Python can't check web certificates, open **Applications** on your Mac, then your Python folder, and double-click **Install Certificates**. Python from python.org needs this once.

**Leave personal details out.** Your claim, public titles and abstracts go to the chosen model. PubMed and ClinicalTrials.gov receive search terms. The default command asks Claude to skip saving the session. The tool saves completed checks in `runs/` on this computer. Git ignores that folder.

Click **New check**, type a claim and click **Check it**. Write one substance and what it should do, such as `Collagen supplements reduce wrinkles`. Use **Stop check** to cancel. With an API key, answers already under way finish first. Press Ctrl-C in the terminal to stop the server.

You can also check a claim in the terminal. Progress goes to standard error. A completed check prints JSON to standard output. Press Ctrl-C to stop a check.

```
python3 -m claim_check "BPC-157 helps a sore elbow"
```

## Other models

Stop the server before switching models. Use the same `--model` option for a terminal check.

To use an **Anthropic API key**, set the `ANTHROPIC_API_KEY` environment variable in your terminal. Then install the optional package in a virtual environment and start the server.

```
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install anthropic
python3 -m claim_check --serve --model anthropic:claude-sonnet-5-6
```

A new API account has a low limit on words per minute. The check then waits and goes on by itself, which can take a few minutes.

To run a model **on this computer**, start Ollama and download a model that can read ten abstracts at once. Replace `MODEL` with its name. Searches still need the internet. The model reads one batch after another, so a check can take many minutes. Small local models often miss the required format, and then the check fails.

```
python3 -m claim_check --serve --model ollama:MODEL
```

## How a check works

1. **This tool gives no medical advice.** It refuses questions about amounts, timing, injecting, mixing and buying.
2. The model suggests names for the substance and words for the effect. When a name could mean something else, the model looks at paper titles and decides. The page lists the search names and any names it left out.
3. PubMed supplies titles and abstracts. The search includes papers listed under humans and papers still waiting for classification. It skips retracted papers and second copies of an abstract. If more than 240 abstracts could be about people, it takes up to 80. Reviews and trials that use the claim's own word for the effect come first.
4. The model reads up to ten abstracts at a time. Titles help it identify randomised trials. It copies sentences about the findings and the number of participants. When a paper compares groups, the model is asked to quote and judge the difference between them.
5. The code checks that each quote matches the abstract word for word and doesn't start or stop in the middle of a statement. It checks participant counts against those sentences. It hides amounts in titles and quotes, such as `20 mg`, `two cups` or the strength of a cream. It has rules for this, and the model marks amounts in its quotes too. Calories stay visible, and so do the protection factor of a sunscreen and settings of devices, such as the light of a lamp, the pressure in an oxygen chamber or the dose of a radiation beam. An unusual one can still slip through, and now and then a number that was a result gets hidden.
6. A study counts if it tested the substance itself in people and has a verified quote about the effect. For example, both groups can receive usual care if only one also receives the substance. Studies of foods or mixtures appear separately if they cannot isolate the effect of the substance.
7. The headline uses randomised trials first, then other comparisons, then studies without a comparison group. It speaks of several trials only when two of the papers share no author, registration number or trial name, because many papers can report one trial. A paper whose title says it is a secondary analysis does not count as another trial. The page shows up to three systematic reviews separately, the newest first.

ClinicalTrials.gov supplies counts of registered studies that name the substance as a treatment. Its search is wide, so open the link to see which studies it found. A study can be registered before it starts.

## What it can get wrong

This doesn't check side effects. Finding no study doesn't show that it works, or that it doesn't.

- The model decides whether a study tested the substance itself and can be wrong about it.
- A model can copy a sentence exactly and misunderstand it. Open the linked papers to check the reading.
- A quote can contain a paper's own advice. That is the paper's view, not advice from this tool.
- The rules that hide amounts were made for questions about supplements and peptides. In other medical topics they also hide some measured results, such as lung function in ml, blood loss, antibody levels, salt or protein in urine and birth weight. If a quote says `[amount]` where you expect a result, open the paper. In a test with 40 everyday questions and 1,563 papers, a result was hidden by mistake in 4.4% of the papers, and an amount stayed visible in 1.4%.
- The search can miss a name or a study. The model does not read full papers.
- For a substance with many papers it reads only 80. A second check can pick others and count differently.
- PubMed files some cohort studies as randomised trials. The code looks for words such as "cohort" and "case-control", and it can miss one.
- Two authors with the same full name count as one person.
- The tally counts papers. Reports of small and large studies carry equal weight. Several papers can describe the same trial, and one paper can describe two. The tool never adds up participants across papers.
- A failed batch can leave gaps. The page reports unread abstracts. If more than a quarter go unread, the check stops without a result.

## Build on it

Start with [claim_check/run.py](claim_check/run.py). Its `execute` function connects the steps and saves the result.

- [sources.py](claim_check/sources.py) searches PubMed and ClinicalTrials.gov.
- [models.py](claim_check/models.py) sends text to the chosen model.
- [check.py](claim_check/check.py) holds the prompts, refusals and checks on model answers.
- [amounts.py](claim_check/amounts.py) hides amounts and leaves results such as `12 mg/dL` readable.
- [label.py](claim_check/label.py) chooses the headline and counts the findings.
- [`__main__.py`](claim_check/__main__.py) reads terminal options. [server.py](claim_check/server.py) serves [web/index.html](web/index.html) and streams progress.

To add a trial register, start its function next to `pool.submit(registry)` in `sources.search` and add its counts alongside `reg.result()`. Give tests a sample reply in [tests/replay.py](tests/replay.py) and update `summarize()` in `label.py`, which writes the sentence about registered studies.

### Read the JSON stream

Send `POST /run` with `Content-Type: application/json` and this body.

```json
{"claim":"BPC-157 helps a sore elbow"}
```

Read one JSON object per line. Each has an `event` and a `value`.

- `papers` gives the number of PubMed matches.
- `reading` gives the number of abstracts selected.
- `quotes` gives two counts in order, confirmed and offered.
- `dots` gives one entry per abstract. Each is `claim`, `people`, `other`, `lab` or an empty string while unread.
- `result` ends the stream. Check `value.status` for `done`. Otherwise read `value.message`.

Send `POST /stop` with an empty JSON object to cancel. Use `GET /runs` for saved results and `GET /model` for the model type.

### Ideas to try

- Let everyone answer the same question and count the answers without anyone seeing individual replies.
- Add a public source such as a trial register in another country.
- Remember past checks and tell me when a new study appears.
- Read the full paper when it is free.
- Compare what two models say about the same paper.

## Tests

The unit tests use invented records and stand-in models. They need no network or extra packages.

```
python3 -m unittest
```

The optional browser test needs Google Chrome, Playwright for Python and a free local port 8171. It checks the saved result and runs a fake check at three screen sizes.

```
python3 -m tests.browser
```

## Licence

The code uses the [MIT licence](LICENSE). The fonts Fraunces and Manrope use the [SIL Open Font License](web/fonts/OFL.txt).
