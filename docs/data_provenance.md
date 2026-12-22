# Data provenance and collection

## Delivered dataset

180 synthetic practice scenarios from 30 role specializations crossed with 6 assignment contexts, all fictitious organizations. The job schema contains provenance, location, skill, eligibility, compensation, duration, dates and application fields. Unknown optional facts remain null. Fictional records cannot expose an application URL. No verified real vacancies are present. The assignment contexts are generated and repetitive across role families; zero detected duplicates does not prove real-world authenticity or diversity.

Data-quality report: 180 inputs, 180 accepted, zero exact/near duplicates under current rules, zero rejected. Near-duplicate filtering compares titles and descriptions within company/location/work-mode groups; this is a heuristic, not proof of complete deduplication. Human review of required skills and eligibility remains necessary for imported records.

## Possible public datasets (discovered, not collected)

- https://huggingface.co/datasets/emrekuruu/job-search-distill — dataset card describes a static corpus of LinkedIn-derived job descriptions and URLs, with synthetic teacher labels and upstream terms/data-protection caveats. The adapter `scripts/import_historical.py` uses only the jobs config, not personal resumes or teacher labels. It requires explicit acknowledgement of source terms, writes a historical review queue, preserves supplied source URLs and labels them unverified. It does not verify currentness, infer required skills, or invent application links. Network-restricted here; untested.
- https://huggingface.co/datasets/HeadcountLabs/internships — ODbL internship snapshot with employer names, locations and source links. The dataset card states that description text is not included. It cannot alone support meaningful skills matching; permitted original descriptions must be collected and reviewed.
- https://huggingface.co/datasets/SiftwrightData/company-career-page-jobs — candidate source discovered in search, but full dataset card could not be fetched. No records from this source were used.

Review licenses and upstream terms before collecting, using, or publishing real records. A source URL is not proof a posting is still active. Use verified status only after checking the employer's official posting. Maintain collection dates and provenance; if employer application URL is absent, do not invent it.

## Import workflow

1. Review permission and choose data source(s).
2. Create 150–200 meaningful records with distinct responsibilities; map known fields to `backend/jobs.py::Job`.
3. Distinguish required vs preferred skills by direct evidence. Keep unknown requirements empty/null; do not silently infer.
4. `python -m scripts.collect_jobs reviewed_jobs.json`, then `python -m scripts.clean_jobs`.
5. Review report and manually inspect near duplicates, employer URLs, role relevance, India/remote mix and eligibility.
6. Stop API, seed and rebuild semantic index, restart API.
7. Create new independent relevance judgments for evaluation. Do not reuse the synthetic fixture ground truth.
