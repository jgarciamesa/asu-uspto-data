# USPTO ASU Data

Installable tools for downloading, filtering, and converting USPTO patent application and grant XML into ASU-only JSON output.

## Setup

Create and use the `patent-analysis` conda environment.

```bash
conda create -n patent-analysis python=3.12 -y
conda run -n patent-analysis python -m pip install -U pip
```

If you already have the environment, activate it with:

```bash
conda activate patent-analysis
```

```bash
conda run -n patent-analysis python -m pip install -e .
```

Set your USPTO key in `.env` or the shell:

```bash
export USPTO_API_KEY="..."
```

## CLI

```bash
asu-uspto-data download app --api-key "$USPTO_API_KEY"
asu-uspto-data pipeline ptgr --api-key "$USPTO_API_KEY"
```

Subcommands:
- `download`
- `unzip`
- `filter`
- `pipeline`

### `download`
Fetches USPTO bulk metadata, extracts archive URLs, removes duplicate revisions, and downloads the ZIP files into `work/downloads/<product>/`.

### `unzip`
Extracts downloaded ZIP archives into `work/extracted/<product>/`.

### `filter`
Scans extracted XML files, keeps ASU-affiliated records, and writes JSON output into `work/output/<product>/`.

### `pipeline`
Runs `download`, `unzip`, `filter`, and cleanup in one step. It removes intermediate ZIP/XML files unless `--keep-intermediates` is set.

## Output

- APP JSON: `work/output/asu_app/`
- PTGR JSON: `work/output/asu_ptgr/`

## Notes

- The pipeline downloads USPTO bulk archives, skips non-ZIP metadata entries, unzips valid archives, filters ASU records, and removes intermediates by default.
- Live APP and PTGR end-to-end runs were verified with USPTO data in `patent-analysis`.

## Full example

```bash
conda run -n patent-analysis python -m pip install -e .
source .env

asu-uspto-data pipeline app \
  --work-dir work/app \
  --from-date 2024-01-01 \
  --to-date 2024-01-31 \
  --jobs 2 \
  --api-key "$USPTO_API_KEY"

asu-uspto-data pipeline ptgr \
  --work-dir work/ptgr \
  --from-date 2024-01-01 \
  --to-date 2024-01-31 \
  --jobs 2 \
  --api-key "$USPTO_API_KEY"
```

That flow downloads the archives, extracts them, filters for ASU records, writes JSON output, and cleans up intermediates.
