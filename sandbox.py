"""Compare two statistical CSV files, compute Pearson correlation, and draw a scatter plot.

Expected input format:
  area_code,value,unit

Optional y-axis normalization:
  - divide y by sample/table_area.csv
  - divide y by sample/table_population_2023.csv

Examples:
  python sandbox.py
  python sandbox.py sample/table_birthrate_2023.csv sample/table_birthrate_delta.csv --y-normalize area
  python sandbox.py data/a.csv data/b.csv --output output/scatter/a_vs_b.png
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib as mpl
from matplotlib import font_manager
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import pearsonr

TITLE = "r = 0.51074"
X_LABEL = "合計特殊出生率変化 (人)"
Y_LABEL = "住宅当たり敷地面積 (m²)"

ROOT = Path(__file__).resolve().parent
SAMPLE_DIR = ROOT / "sample"
DEFAULT_X = SAMPLE_DIR / "table_birthrate_2023.csv"
DEFAULT_Y = SAMPLE_DIR / "table_birthrate_delta.csv"
AREA_FILE = SAMPLE_DIR / "table_area.csv"
POPULATION_FILE = SAMPLE_DIR / "table_population_2023.csv"
DEFAULT_OUTPUT = ROOT / "output" / "scatter_plot.png"


def configure_japanese_font() -> str:
	"""Set a Japanese-capable font if one is installed on the machine."""
	candidates = [
		"Yu Gothic",
		"Yu Gothic UI",
		"Meiryo",
		"MS Gothic",
		"Noto Sans CJK JP",
		"IPAexGothic",
	]
	available_fonts = {font.name for font in font_manager.fontManager.ttflist}
	for font_name in candidates:
		if font_name in available_fonts:
			mpl.rcParams["font.family"] = font_name
			mpl.rcParams["axes.unicode_minus"] = False
			return font_name

	mpl.rcParams["axes.unicode_minus"] = False
	return ""


def load_table(path: Path, value_name: str) -> pd.DataFrame:
	df = pd.read_csv(path, encoding="utf-8-sig")
	required = {"area_code", "value"}
	missing = required.difference(df.columns)
	if missing:
		raise ValueError(f"{path} is missing columns: {', '.join(sorted(missing))}")

	df = df[["area_code", "value"]].copy()
	df["area_code"] = pd.to_numeric(df["area_code"], errors="coerce")
	df["value"] = pd.to_numeric(df["value"], errors="coerce")
	df = df.dropna(subset=["area_code", "value"])
	df["area_code"] = df["area_code"].astype(int)

	# Some sample tables contain duplicate area_code rows, so average them.
	df = df.groupby("area_code", as_index=False)["value"].mean()
	return df.rename(columns={"value": value_name})


def load_normalizer(path: Path, value_name: str) -> pd.DataFrame:
	df = load_table(path, value_name)
	if (df[value_name] == 0).any():
		raise ValueError(f"{path} contains zero values, which cannot be used for division")
	return df


def build_merged_frame(x_path: Path, y_path: Path, y_normalize: str) -> pd.DataFrame:
	x_df = load_table(x_path, "x")
	y_df = load_table(y_path, "y")

	merged = x_df.merge(y_df, on="area_code", how="inner")

	if y_normalize == "area":
		norm_df = load_normalizer(AREA_FILE, "area")
		merged = merged.merge(norm_df, on="area_code", how="inner")
		merged["y"] = merged["y"] / merged["area"]
	elif y_normalize == "population":
		norm_df = load_normalizer(POPULATION_FILE, "population")
		merged = merged.merge(norm_df, on="area_code", how="inner")
		merged["y"] = merged["y"] / merged["population"]

	merged = merged[["area_code", "x", "y"]].dropna()
	return merged


def compute_correlation(df: pd.DataFrame) -> tuple[float, float, int]:
	if len(df) < 2:
		return float("nan"), float("nan"), len(df)

	try:
		corr, p_value = pearsonr(df["x"], df["y"])
	except ValueError:
		corr, p_value = float("nan"), float("nan")
	return corr, p_value, len(df)


def draw_scatter(df: pd.DataFrame, title: str, output_path: Path) -> None:
	output_path.parent.mkdir(parents=True, exist_ok=True)

	fig, ax = plt.subplots(figsize=(8, 6), dpi=150)
	ax.scatter(df["x"], df["y"], s=35, alpha=0.8)
	ax.set_title(title)
	ax.set_xlabel(X_LABEL)
	ax.set_ylabel(Y_LABEL)
	ax.grid(True, alpha=0.25)
	fig.tight_layout()
	fig.savefig(output_path, bbox_inches="tight")
	plt.close(fig)


def parse_args() -> argparse.Namespace:
	parser = argparse.ArgumentParser(description="Compute correlation and draw a scatter plot for two CSV tables.")
	parser.add_argument("x_csv", nargs="?", default=str(DEFAULT_X), help="X-axis CSV path")
	parser.add_argument("y_csv", nargs="?", default=str(DEFAULT_Y), help="Y-axis CSV path")
	parser.add_argument(
		"--y-normalize",
		choices=("none", "area", "population"),
		default="none",
		help="Divide y by sample table_area.csv or table_population_2023.csv before correlation",
	)
	parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Output PNG path")
	parser.add_argument("--show", action="store_true", help="Display the plot window after saving")
	return parser.parse_args()


def main() -> int:
	args = parse_args()
	font_name = configure_japanese_font()
	x_path = Path(args.x_csv)
	y_path = Path(args.y_csv)
	output_path = Path(args.output)

	if not x_path.exists():
		raise FileNotFoundError(f"X file not found: {x_path}")
	if not y_path.exists():
		raise FileNotFoundError(f"Y file not found: {y_path}")

	merged = build_merged_frame(x_path, y_path, args.y_normalize)
	corr, p_value, n = compute_correlation(merged)

	title = TITLE
	if args.y_normalize != "none":
		title += f" (y / {args.y_normalize})"

	draw_scatter(merged, title, output_path)

	print(f"x: {x_path}")
	print(f"y: {y_path}")
	print(f"normalize_y: {args.y_normalize}")
	print(f"font: {font_name or 'default'}")
	print(f"matched rows: {n}")
	print(f"pearson r: {corr}")
	print(f"p-value: {p_value}")
	print(f"plot saved: {output_path}")

	if args.show:
		plt.figure(figsize=(8, 6), dpi=150)
		plt.scatter(merged["x"], merged["y"], s=35, alpha=0.8)
		plt.title(title)
		plt.xlabel(X_LABEL)
		plt.ylabel(Y_LABEL)
		plt.grid(True, alpha=0.25)
		plt.tight_layout()
		plt.show()

	return 0


if __name__ == "__main__":
	raise SystemExit(main())
