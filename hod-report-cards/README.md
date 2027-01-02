# HOD report cards

Code of the "HOD report cards" Claude artifact: teachers fill in a term report for each student and save it as an A4 PDF.

- No student data is here. Names and reports are in the artifact's private database: `settings/roster`, `added`, `reports`.
- `settings/roster` is a copy of names, batches and coaches from HOD CRM (`{batches:[{id,name,days,start,coach}], students:[{id,name,batchId}]}`). To refresh it, rebuild it from the CRM's `students` and `batches`, keeping the ids. Never copy phone numbers, parents or payments.

This repository is public. Never commit student names, reports or PDFs.
