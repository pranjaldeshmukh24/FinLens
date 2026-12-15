# Review gate
Run `python src/prepare_corpus_review.py` once after the provenance audit. It produces a CSV for the readable reports without opening report contents. It refuses to overwrite a prior review. No approvals are assigned automatically. The 10 older reports need actual source evidence, not merely a candidate URL. Review identity by permitted viewing: company, date, annual/full quarterly filing, standalone/consolidated/both, revisions; record page reference and source URL. Record permissions by intended activity, including written evidence and conditions. A download-log match alone is not permission. Keep the queue local. This is a preparatory register, not an enforcement mechanism or legal determination. No extraction/indexing/third-party upload until applicable permission is established.

## Permission request draft (send separately to each company's investor relations team)
Subject: Permission request — educational financial reporting AI prototype

Hello Investor Relations Team,

I am building FinLens, an independent, non-commercial educational portfolio prototype that answers factual questions about published financial statements with source citations. It does not provide investment recommendations. I would like to request permission to use your annual reports and quarterly financial results for FY2023–24 through FY2025–26 for this project.

Could you confirm whether the following uses are permitted, and under what conditions: automated acquisition from authorized URLs; local text/table extraction and vector indexing; storage of excerpts and embeddings in a third-party hosted database (Supabase); limited transmission of relevant excerpts to an external language-model API (Groq); and a public portfolio demonstration displaying short factual answers and source citations? Raw reports would not be publicly redistributed. Please advise if any use requires a separate license, attribution, restrictions, or a specific approved data source. If only some uses are permitted, please identify those separately.

Thank you for your guidance.
