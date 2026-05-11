from pathlib import Path
import csv
import re
import sys

ROOT = Path(__file__).resolve().parent
CORREL_CSV = ROOT / 'output_delta' / 'correl_delta' / 'correlation_results_0001.csv'
INDICATOR_CSV = ROOT / 'output_delta' / 'indicator_info.csv'

TABLE_RE = re.compile(r'table_(\d{19})')


def load_indicators(path):
    mapping = {}
    with path.open(newline='', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        # find header row that starts with 'indicatorCd'
        for row in reader:
            if not row:
                continue
            if row[0].strip().lower().strip('"') == 'indicatorcd':
                # header found; next rows are data
                break
        else:
            return mapping
        for row in reader:
            if not row:
                continue
            try:
                code = int(row[0].strip().strip('"'))
            except Exception:
                continue
            name = row[1].strip().strip('"') if len(row) > 1 else ''
            mapping[code] = name
    return mapping


def load_correlations(path):
    rows = []
    with path.open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for r in reader:
            file_field = (r.get('file') or r.get('file_path') or '').strip()
            m = TABLE_RE.search(file_field)
            if not m:
                continue
            table_id = int(m.group(1))
            try:
                corr = float(r.get('correlation', 0))
            except Exception:
                corr = 0.0
            target = (r.get('target') or '').strip()
            rows.append({'id': table_id, 'corr': corr, 'file': file_field, 'target': target})
        # fallback: if no rows parsed, do a line-scan
        if not rows:
            f.seek(0)
            for line in f:
                m = TABLE_RE.search(line)
                if not m:
                    continue
                table_id = int(m.group(1))
                parts = line.strip().split(',')
                corr = 0.0
                if len(parts) >= 4:
                    try:
                        corr = float(parts[3])
                    except Exception:
                        pass
                # parts: file,target,n,correlation,...
                target = parts[1].strip() if len(parts) >= 2 else ''
                rows.append({'id': table_id, 'corr': corr, 'file': line.strip(), 'target': target})
    return rows



if __name__ == '__main__':
    if not CORREL_CSV.exists():
        print(f"missing: {CORREL_CSV}")
        sys.exit(1)
    indicators = load_indicators(INDICATOR_CSV)
    corrs = load_correlations(CORREL_CSV)
    if not corrs:
        print('No correlations parsed from', CORREL_CSV)
        sys.exit(0)
    corrs.sort(key=lambda x: abs(x['corr']), reverse=True)

    print(f"indicators loaded: {len(indicators)}, correlations: {len(corrs)}")
    for i, row in enumerate(corrs, start=1):
        name = indicators.get(row['id'])
        title = name if name else str(row['id'])
        targ = row.get('target') or ''
        print(f"{i}. {title} [{targ}] (corr={row['corr']})")
