# How I used AI

I started by asking AI to read the Welcome, Brief, every data file and the previous draft before proposing code.
I asked it to separate the company's four depths from a seven-phase engineering plan.
AI assisted substantially with the fact annotations, design, code, tests, documentation and evaluations throughout those phases.
One important decision was to preserve conflicting evidence and separate when a fact applies from when it becomes available.
We selected local OCR and deterministic parsing/validation rather than an online language model, to meet the offline requirement and make errors traceable.
An early AI-assisted OCR implementation read a 4.9°C maintenance observation as 49°C; I compared the OCR output with the source, tuned the render scale and added a regression check.
Other AI-generated code was revised after failures involving duplicate ERP postings, conflicting evidence, OCR candidate disagreement, joined asset labels and a truncated report.
A new synthetic hold-out, label-permutation negative control, opaque-filename test and gold-canary leakage test were added; their results are curated test evidence, not hidden-set accuracy. The frozen original reference was not changed to hide its two remaining scope mismatches.
The current local suite passes 99/99; the supplied-set comparison remains 394/396. The official Ubuntu 24.04 / Python 3.12 target run is still not verified.
Before handing in, I will attach the full AI chats privately and review the code and claims myself so I can explain a file without AI in the interview.
