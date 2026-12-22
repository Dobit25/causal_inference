# P1-v3 runtime/cost pilot v3 successor protocol

The successor changes only outcome handling. Model snapshot, prompt, response schema, 108 exact inputs, decoding, rate card and scientific evidence remain unchanged.

A completed response that fails the strict semantic contract is labeled `INVALID`, receives no corrective retry, contributes no direction, remains in every registered denominator and does not stop later calls. Provider transport failures retain the preregistered transport-only retry policy. Snapshot drift or a missing provider completion remains globally terminal.

The exact v2 lineage is reused without recall: 19 valid responses, 1 invalid response and 88 inputs that have never been called. The invalid parent response is not repaired or called again. At completion the study must report valid-response rate, self-contradiction rate, invalid-response rate, call and pair coverage, coverage lost, all token classes and cost.

This freeze made zero API calls. Live execution remains forbidden until a separate authorization checkpoint. BOSS/bootstrap, successor cohorts and final holdout remain sealed.
