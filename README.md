# Personal Twins: The Invisible Architecture of Trust

**TrustSpan™ — Foundation · Frame · Façade (FFF)**  
Research lead: Patcharin Gruenert

> Make the invisible visible. Make sharing a choice. Make trust the foundation.

## Start here: what are we building?

As an architect, I see a personal health twin as a parallel environment of
health, surroundings and human connection. Just as a physical building needs
a foundation, a frame and an adjustable façade, a digital system needs a way
to measure risk, verify what happened and choose what to share.

| FFF layer | Architectural question | What this prototype does |
|---|---|---|
| **Foundation — Measure** | What can someone learn about me? | Estimates the increase in a recipient's best-guess probability as disclosures accumulate. |
| **Frame — Verify** | Can I independently check the record? | Links public disclosure records with SHA-256; tests alterations against a retained checkpoint. |
| **Façade — Enable** | Can I open, filter or close selectively? | Compares release rules and filters under a declared risk threshold. |

This is an open, synthetic research starter for studying the privacy–utility
trade-off. It is **not a clinical model, a real patient record, or a guarantee
of real-world privacy**. The underlying probabilities are illustrative
assumptions, disclosed in full below; they are not measured from people.

### One simple example

In week 1 of the unrestricted-sharing scenario, the synthetic recipient's
initial best-guess probability is 50%. After a health-signal disclosure,
their best-guess success probability is 80.375% **on average over all possible
responses**. This is an increase of 30.375 percentage points in Bayes
vulnerability. Individual outcomes have different posterior probabilities.

That is the invisible inference this research aims to make visible.

### How to read the repository

- Open `report.html` locally for the interactive human-facing demonstration.
- Read the pilot results table below for the privacy–utility trade-off.
- `timeline.csv` and `results.json` are machine-readable synthetic research
  outputs; do not edit them by hand.
- The runnable implementation and tests, not the proposal PDF, are the
  evidence that the demonstration can be independently reproduced.

## Quick start

Requirements: Python 3.10 or later (standard library only). No credentials,
patient data, dependencies, or network calls.

```bash
python trustspan.py
python -m unittest -v
```

The first command exhaustively enumerates the model's possible observable
disclosure histories and writes `results.json`,
`timeline.csv`, and a standalone interactive
`report.html`. Open the HTML file locally in a browser; the week
slider explores the computed privacy and utility trajectories. GitHub's
file view displays HTML source; download the file and open it to interact.

Optional sensitivity example (up to 16 simulated weeks):

```bash
python trustspan.py --weeks 12 --threshold 0.85 --output results-sensitivity
```

The default 9-week pilot is deliberately small enough to reproduce quickly.
A future research implementation must validate a scalable method for the
proposed ten-year horizon.

## The experiment

- **Foundation — Measure:** calculate cumulative Bayes-vulnerability gain
  for a hypothetical binary mobility limitation. Account for correlation and
  observed release or refusal histories.
- **Frame — Verify:** use a SHA-256 hash chain and a separately retained
  checkpoint to test the detection of edits, rehashed edits and truncation.
- **Façade — Enable:** compare fixed permission rules with transcript-aware
  selective sharing. All requests are for binary synthetic signals, with
  precise sharing, randomized response (a demonstration of filtering), or
  refusal.

The protected attribute S is binary, with prior P(S=1)=0.5. A persistent binary
context Z has P(Z=1|S=0)=0.25 and P(Z=1|S=1)=0.75. The four latent states
(S,Z) have masses (0.375, 0.125, 0.125, 0.375). For each weekly request, a
synthetic binary value X is drawn conditional on S and Z:

| Signal | P(X=1 given S,Z) in state order (0,0), (0,1), (1,0), (1,1) |
|---|---|
| Health | 0.12, 0.38, 0.62, 0.85 |
| Environment | 0.18, 0.78, 0.26, 0.84 |
| Social | 0.15, 0.55, 0.42, 0.75 |

These are illustrative probabilities, not empirical population estimates.
Conditional independence given S,Z still produces correlated signals given S,
because Z persists. Requests cycle through health, environment and social.
The observer knows the model, prior, public request sequence and policy, and
observes all responses, including refusals. Unmodelled side information,
collusion and a changing protected attribute are outside this pilot.

### Four policies

1. **Unrestricted:** return every binary value.
2. **Fixed:** allow health and environment; refuse social requests.
3. **Refusal-aware withholding:** return a value only when every possible
   output would keep the posterior best-guess probability below the selected
   threshold (inclusive); otherwise make a deterministic public-history-based
   refusal. This refusal, unlike a true-value-dependent refusal, adds no
   information conditional on the public history.
4. **Adaptive façade:** choose the highest truthfulness probability from
   (1.00, 0.95, ..., 0.60) meeting the threshold for every possible output.
   Use symmetric randomized response, reporting the true binary value with
   that probability. Otherwise refuse. Policy selection depends only on the
   declared model, prior, request and observable history, not the raw value.

There is no optimization of allocation across time in this starter. A greedy
adaptive policy can consume the inference budget earlier and perform worse
than withholding over a sequence; this is precisely a research question.
The threshold applies to the observer's posterior under the declared model,
not to an arbitrary real-world recipient.

### Metrics

For an observed history h, v(h) = max_s P(S=s given h). Expected Bayes
vulnerability V(t) = sum_h P(h) v(h). Cumulative leakage is L(t)=V(t)-V(0).
We enumerate histories and update the joint posterior over (S,Z); no
Monte Carlo sampling is used. Calculations use floating-point arithmetic.

Task utility is the expected proportion of requested binary answers that
are correct; a refusal is counted as a failure, and randomized response is
correct with its stated truthfulness probability. This is a simplified
benchmark, not a clinical-utility metric. We additionally report the
worst-case posterior, probability of threshold breach and response
probability. The identical request sequence and model are applied to all
four policies.

Leakage reduction = (L_fixed - L_policy) / L_fixed.
Utility retention = U_policy / U_fixed.
If the relevant baseline is zero, that relative metric is undefined and
reported as null; it is not counted as a success.

The research hypothesis (not an established result) is at least 30% leakage
reduction and at least 90% utility retention relative to fixed permissions.
A full study must preregister development and held-out evaluation rules,
sensitivity analyses, longer-horizon inference, and decision criteria.

### Data dictionary: what the CSV means

Each row describes one policy at one simulated week. Values are probabilities
from 0 to 1 unless otherwise noted. For example, 0.35 means 35%.

| Column | Plain-language meaning |
|---|---|
| policy | Sharing strategy: unrestricted, fixed, refusal-aware or adaptive. |
| week | Index of the synthetic weekly request, not a calendar date. |
| request | Domain of the requested signal: health, environment or social. |
| expected_vulnerability | Expected best-guess probability for the binary secret, averaged across possible observed histories. |
| cumulative_leakage | Increase in expected vulnerability above the prior. Multiply by 100 to obtain percentage points. |
| utility | Expected proportion of requested answers that are correct up to that week, including refusals as failures. |
| worst_posterior | Highest best-guess probability across all possible observed histories at that week. |
| threshold_breach_probability | Probability mass of histories where the best-guess probability exceeds the declared threshold. |
| response_probability | Probability that the policy releases an answer at this week's request. |
| histories | Number of possible observable histories enumerated by the benchmark. |

The reference output uses nine requests, a prior of 0.50 and a threshold of
0.80. A value of 0 for cumulative leakage means no gain over the specified
prior under this model; it does **not** imply absence of all real-world
privacy risks. These values can be regenerated from the disclosed probability
model using the commands above.

## Verified starter results

Default 9-week synthetic pilot, posterior threshold 0.80. Percentages below
are rounded; see JSON for full values. Leakage is an absolute probability
gain; utility retention and reduction compare against the fixed baseline.

| Policy | Leakage (percentage points) | Task utility | Leakage reduction vs fixed | Utility retention vs fixed |
|---|---:|---:|---:|---:|
| Unrestricted | 38.54 | 100.00% | -1.05% | 150.00% |
| Fixed permissions | 38.15 | 66.67% | 0.00% | 100.00% |
| Refusal-aware withholding | 26.86 | 34.57% | 29.59% | 51.85% |
| Adaptive façade | 29.12 | 26.68% | 23.67% | 40.03% |

**The pilot did not meet the proposed research targets.** The two
threshold-constrained policies had zero threshold-breach probability within the
enumerated model; the greedy adaptive policy did not improve the overall
privacy–utility trade-off over withholding in this setup. The results are
specific to the declared synthetic model, threshold and request sequence.

The original example record passed verification. Modified, rehashed-modified
and truncated records failed verification against the retained checkpoint.
This verifies the anchored record, not complete logging, access authorization
or absence of unrecorded copying. The example chain is not a signed or
externally witnessed production audit log.

Five automated tests verify model normalization, shared-context correlation,
non-informative deterministic refusal, numerical metrics, threshold checks,
tamper detection and repeatability. Two local executions reproduced the
generated JSON, CSV and HTML byte for byte.

## Where the research goes next

Co-design with prospective specialist collaborators; improve the allocation
of disclosure budgets across uses and time; assess robust priors and distinct
recipient roles; validate scalable inference; conduct held-out comparisons;
and explore a clearer, individual-facing risk view. The actual interface
should emerge from research and feedback, rather than being predetermined.

No institutional partnership, endorsement or patient-data access is claimed.
No real personal data or clinical predictions are used.

## Scientific foundations

- Geoffrey Smith, *On the Foundations of Quantitative Information Flow* (2009):
  https://cs.au.dk/~askarov/lbs-course/2017/reading/fossacs09.pdf — basis for the best-guess vulnerability metric.
- Kenthapadi, Mishra and Nissim, *Simulatable Auditing* (2005):
  https://theory.stanford.edu/~nmishra/SimulatableAuditing.pdf — why the refusal mechanism itself must be considered.
- NIST, Secure Hash Standard (SHA-256): https://csrc.nist.gov/pubs/fips/180-4/final — standard defining the SHA-256 hash function used in the Frame.

- Cao, Yoshikawa, Xiao and Xiong, *Quantifying Differential Privacy in Continuous Data Release Under Temporal Correlations* (2019):
  https://doi.org/10.1109/TKDE.2018.2824328 — related research showing why temporally correlated data must be considered. TrustSpan’s pilot uses a different, Bayes-vulnerability metric, not a differential-privacy guarantee.

These works inform the scientific methods; they do not validate the illustrative probabilities or establish clinical accuracy.

## Integrity and authorship

AI assistance was used to draft the starter implementation, documentation,
tests and reporting interface. The repository is a starting artifact for
research, not evidence of independent specialist validation. The tests
described here are local software tests, not clinical or user studies.

Code and implementation: MIT (see LICENSE). Synthetic output data:
CC0 1.0. Research report and findings: CC BY 4.0 (see DATA_LICENSE.txt).
