"""
Scan a folder of correlation CSVs (correl2023) and print rows
whose absolute correlation is >= threshold (default 0.70).

Usage:
  python 09_get_best_correl.py --folder output/correl_2023 --threshold 0.7 
"""

from pathlib import Path
import argparse
import sys
import pandas as pd


def load_csv_files(folder: Path) -> pd.DataFrame:
	rows = []
	for p in sorted(folder.glob("*.csv")):
		try:
			df = pd.read_csv(p)
		except Exception as e:
			print(f"Skipping {p.name}: read error: {e}", file=sys.stderr)
			continue

		if "correlation" not in df.columns:
			# try lowercase
			if "Correlation" in df.columns:
				df = df.rename(columns={"Correlation": "correlation"})
			else:
				print(f"Skipping {p.name}: no 'correlation' column", file=sys.stderr)
				continue

		df = df.copy()
		df["__source_file"] = p.name
		rows.append(df)

	if not rows:
		return pd.DataFrame()
	return pd.concat(rows, ignore_index=True)


def main():
	parser = argparse.ArgumentParser()
	parser.add_argument("--folder", default="correl2023", help="Folder containing correlation CSVs")
	parser.add_argument("--threshold", type=float, default=0.7, help="Minimum absolute correlation to keep")
	parser.add_argument("--top", type=int, default=100, help="Maximum rows to print (0 = all)")
	args = parser.parse_args()

	folder = Path(args.folder)
	if not folder.exists() or not folder.is_dir():
		print(f"Folder not found: {folder}", file=sys.stderr)
		sys.exit(2)

	df = load_csv_files(folder)
	if df.empty:
		print("No valid correlation rows found.")
		return

	# Ensure numeric
	df["correlation"] = pd.to_numeric(df["correlation"], errors="coerce")
	if "n" in df.columns:
		df["n"] = pd.to_numeric(df["n"], errors="coerce").fillna(0).astype(int)
	else:
		df["n"] = 0

	# Filter by threshold
	mask = df["correlation"].abs() >= float(args.threshold)
	df = df[mask].copy()
	if df.empty:
		print("No rows meet the threshold.")
		return

	# Sort by absolute correlation desc
	df["abs_corr"] = df["correlation"].abs()
	df = df.sort_values(by=["abs_corr"], ascending=False)

	limit = args.top if args.top > 0 else None
	if limit:
		df = df.head(limit)

	# Print readable output
	for _, row in df.iterrows():
		source = row.get("__source_file", "")
		target = row.get("target", "")
		n = int(row.get("n", 0))
		corr = float(row.get("correlation", 0.0))
		p = row.get("p_value", "")
		note = row.get("note", "")
		print(f"{source}\t{target}\tn={n}\tcorr={corr:.4f}\tp={p}\tnote={note}")


if __name__ == "__main__":
	main()

