# P1-v3 successor runtime/cost and budget preflight

This offline preflight uses the frozen Mini-medium measurement (360 calls) and frozen Standard rate card. Mean observed usage was 660.8 input and 740.4 output-including-reasoning tokens per call, costing USD 0.003828/call.

Method development alone projects 630 calls, 6,000 Bootstrap fits and USD 2.41 point cost (USD 3.01 with reserve). Observed-like sequential stopping projects 411 scenes, 7,969 calls, 82,200 Bootstrap fits and USD 30.50 (USD 38.13 reserved). Registered maxima project 950 scenes, 14,430 calls, 190,000 fits and USD 55.23 (USD 69.04 reserved).

The API lower bounds at 15 RPM are 0.70, 8.85 and 16.03 hours respectively. Statistical pure-fit estimates exclude JVM startup, generation, serialization and validation overhead. No prior spend attestation is treated as permission. Every live phase and registered look requires a fresh spend/limit attestation, explicit cost stop and separate execution authorization.

This checkpoint generated no study scene or API result. The only next action is an offline freeze for the 30-scene method-development preflight.
