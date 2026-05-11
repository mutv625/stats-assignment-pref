# tables_2023 をまるごとバックアップするスクリプト
import shutil

src_dir = "output_delta/tables_delta"
backup_dir = "output_delta/tables_delta_bak"

# 既にバックアップが存在する場合は削除
shutil.rmtree(backup_dir, ignore_errors=True)
# バックアップを作成
shutil.copytree(src_dir, backup_dir)
print(f"Backup created: {backup_dir}")
