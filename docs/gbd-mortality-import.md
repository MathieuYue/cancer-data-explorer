# Import GBD 2023 cancer mortality

Sign in to the [IHME GBD Results Tool](https://vizhub.healthdata.org/gbd-results/) and
select **Cause of death or injury**, **Deaths**, national-level locations, the
cancer causes in the app, and years **1990–2023**. Export IDs and names together.
Request these slices:

| Age | Sex | Metric |
| --- | --- | --- |
| All ages | Both | Rate and Number |
| 50–69 years | Both, Male, Female | Rate |

Split large requests by cause and keep the batches disjoint. Extract the CSVs
from the downloads. The importer uses point estimates, which match the app's
current database schema.

With the backend dependencies installed and the target database configured in
`backend/.env`, run from the repository root:

```sh
backend/.venv/bin/python backend/scripts/import_gbd_mortality.py /path/to/exports/*.csv
```

The preview reports unmatched IDs and coverage of the staged all-ages rate
data against the app's countries, cancer types, and years. Review gaps against
the requested export scope. The full grid can include inapplicable combinations.

The importer matches names exactly after trimming whitespace and ignoring case.
For names that differ, supply `--locations` with an `ihme_id,iso3_code` CSV
and/or `--causes` with an `ihme_id,type_id` CSV. The target values are existing
keys in `Country` and `CancerType`. Rerun the preview after adding crosswalks
or correcting the selection.

Run the same command with `--apply` to insert or update the staged statistics
in one transaction. Matching values are skipped on repeat imports. Keep each
batch's GBD release and query settings with the source exports.
