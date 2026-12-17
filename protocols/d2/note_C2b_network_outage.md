# Note C2b: network outage during extraction (operational, no model output exists)

At draw 28-29 the Mac lost network access (DNS failure) and the extractor recorded the remaining 552 drawn patients
as failures. These are download failures, not exclusions: they were removed from extract_status.jsonl (the original
file is kept as extract_status_with_network_failures.jsonl) and extraction resumed at the same draw position. The
extractor now waits and retries on network errors instead of recording them. Genuine exclusions are unchanged.
Recorded 2026-11-30T23:05:26.590800+00:00
