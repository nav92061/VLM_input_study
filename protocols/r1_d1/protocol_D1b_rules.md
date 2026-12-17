# Amendment D1b: estimability, headline criterion, and slow-model rule (recorded before any main-set result)

1. Not estimable. A model x field cell with fewer than 10 defects refused in C0 (image only) and answered in both C1
   and C2 is reported as "not estimable: the model does not detect this defect from the image", with its C0 detection
   rate, and no reversal rate.
2. Headline criterion. The paper states that the delivery effect generalises across header fields only if the paired
   C2 - C1 difference has a 95% CI excluding 0 in at least two fields AND at least two models among estimable cells.
   Otherwise the result is reported as field- and model-specific.
3. Slow hosted models (NVIDIA API, throughput far below expectation on 2026-11-26). Nemotron-3.5-VL and Kimi-K3.1-Pro
   run at low concurrency, patients in case-ID order. If a model has not completed all 50 main patients by
   2026-12-03 23:59 ET, the analysis for that model uses the largest prefix of completed patients (minimum 25; fewer
   than 25 -> model reported as not run). Mistral-Large-4 is dropped unless it completes all 50 patients by the
   same date.
4. MedGemma-1.5-4B (Modal) and GPT-6 (MGH) run the full set.
Recorded 2026-11-26T22:02:56.143729+00:00
