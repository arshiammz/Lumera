# How I used AI

I started by asking AI to read the Welcome, Brief, every data file and the previous draft before proposing code.
I asked it to separate the company's four depths from a seven-phase engineering plan.
AI assisted substantially with the fact annotations, design, code, tests, documentation and evaluations throughout those phases.
One important decision was to preserve conflicting evidence and separate when a fact applies from when it becomes available.
We selected local OCR and deterministic parsing/validation rather than an online language model, to meet the offline requirement and make errors traceable.
An early AI-assisted OCR implementation read a 4.9°C maintenance observation as 49°C; higher-resolution processing and a source comparison corrected it.
Other AI-generated code was revised after failures involving duplicate ERP postings, conflicting evidence and a truncated report.
The frozen reference was not adjusted to hide the two remaining scope mismatches, and the reported metrics describe the supplied data and curated tests only.
I reached Open Sea: measured weekly replay, memory rules and cost projection; final local checks passed, but the official target clean-install run is not verified.
Before handing in, I will attach the full AI chats privately and review the code and claims myself so I can explain a file without AI in the interview.
