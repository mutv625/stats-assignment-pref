from pathlib import Path
import shutil

ROOT = Path("output/tables_2023")

def list_candidate_dirs(root: Path | str = ROOT):
    """Return a list of directories under `root` that contain either:
    - only `_all_res.csv`, or
    - `_all_res.csv` plus one or more `_meta_*.csv` files
    and nothing else (files other than those are not allowed).
    """
    root = Path(root)
    if not root.exists():
        print(f"Root not found: {root}")
        return []

    candidates = []
    for p in sorted(root.iterdir()):
        if not p.is_dir():
            continue
        files = [f.name for f in p.iterdir() if f.is_file()]
        if not files:
            continue
        # Must contain _all_res.csv
        if "_all_res.csv" not in files:
            continue
        # Any file not _all_res.csv or not matching _meta_*.csv disqualifies
        others = [fn for fn in files if fn != "_all_res.csv" and not (fn.startswith("_meta_") and fn.endswith(".csv"))]
        if not others:
            candidates.append(p)
    return candidates


def handle_candidate_dirs(root: Path | str = ROOT, delete: bool = False):
    """List candidate dirs and optionally delete them when delete=True.

    Returns list of candidate Path objects.
    """
    cands = list_candidate_dirs(root)
    if not cands:
        print("No candidate directories found.")
        return cands

    print(f"Found {len(cands)} candidate directories under {root}:")
    for p in cands:
        print(" -", p)

    if delete:
        print("\nDeleting candidate directories...")
        for p in cands:
            try:
                shutil.rmtree(p)
                print("Deleted:", p)
            except Exception as e:
                print("Failed to delete:", p, "->", e)
    else:
        print('\nNo deletion performed. To remove these directories, call handle_candidate_dirs(delete=True)')

    return cands


# --- Usage examples (run interactively in the notebook) ---
candidates = list_candidate_dirs()
len(candidates)
# handle_candidate_dirs(delete=False)  # list only
handle_candidate_dirs(delete=True)   # delete (use with caution)
