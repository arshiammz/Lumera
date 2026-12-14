# Assessment conversation index (not a full transcript)

This index records the visible user prompts and resulting artifacts. AI-generated code and prose were substantial; these are not claimed to be independently written by the candidate. Full conversation text must be attached separately.

| Stage | User prompt (Persian, verbatim for phases 1–7) | Result |
|---|---|---|
| Initial review | این فایل مربوط به take-home assessment موقعیت شغلی AI Engineer هست. [Full multi-paragraph prompt in chat: review Welcome, Brief, data, draft; check contradictions, missing records, duplicates, reliability and dates.] | Source review and initial requirements interpretation |
| Roadmap | خب من میخوام این پروژه رو به بهترین و کاملترین شکل ممکن بزنم فاز بندییش کن که چه مراحلی داریم برای پیاده سازیش فاز بندیت خیلی جزئی نباشه | Seven-phase plan |
| 1 | خب بریم فاز ۱ رو انجام بدیم | Requirements, fact contract, architecture, evaluation plan |
| 2 | خب فاز ۱ انجام شد حالا فاز ۲ رو انجام بده و فایل کامل و نهایی رو بفرست | Frozen Shore facts, statuses, draft review and validation |
| 3 | خب فاز ۳ رو انجام بده و فایل کامل و نهاییشو بفرست | Local ingestion CLI, adapters, OCR, tests and extraction comparison |
| 4 | خب حالا فاز ۴ رو انجام بده و فایل کامل و نهایی رو بفرست | SQLite temporal evidence store, query policies and tests |
| 5 | خب حالا فاز ۵ رو انجام بده و فایل کامل و نهایی رو بفرست | Reliability fixes, transformed/negative tests, measured Deep Water design |
| 6 | خب حالا فاز ۶ رو انجام بده و فایل کامل و نهایی رو بفرست | Physical weekly replay, retention rules, compression and cost evaluation |
| 7 | خب حالا فاز ۷ رو انجام بده و فایل کامل و نهایی رو بفرست | Final offline verification, hand-over, owner note, AI-record draft, ideas and packaging |

The complete responses, code/tool work and additional messages are not reproduced here. See the candidate instructions in `README.md` in this folder.

| Final review | اینم پیاده سازی من بود کامل و با دقت بخونش و چک کن چقدر از نیازمندی هارو و با چه کیفتی تونستم پیاده سازی کنم; then asked to implement improvements, generate new test data, run leakage and label-shuffle tests, update documentation and finalize the package. | Code review, OCR variant-consensus and correction-proof hardening, 96-test suite, 68-assertion synthetic hold-out, 1,000 label permutations, filename invariance and gold-canary leakage checks. Full transcript for this exchange still needs to be added by candidate.
