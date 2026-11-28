# Legacy SQL and reference data (not run automatically)

These scripts used to live in `database/init/`, which PostgreSQL runs on a brand-new data volume.
They were moved here because they broke fresh setups:

- `02-university-redesign.sql` alters the `universities` and `programs` tables, which do not exist yet
  when PostgreSQL runs its init scripts. The database container exited on the first statement. Its
  sample rows also used hardcoded university/program IDs.
- `03-government-jobs.sql` created `government_jobs` with narrower columns than the ORM model
  (`backend/app/models/government_job.py`), which could truncate scraped data.
- `university_data.csv` is a hand-compiled reference sheet (15 universities and programmes with merit
  formulas and sources). No code reads it; the live dataset is `backend/app/data/universities_seed.py`.

All tables are now created by the backend on startup (`Base.metadata.create_all`), and an empty
universities table is seeded automatically from `backend/app/data/` (see
`backend/app/services/universities/seed.py`). Keep these files only as a
historical reference.
