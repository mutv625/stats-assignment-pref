
import os
import shutil
target_dir = "C:\\Users\\mutv6\\Desktop\\Stats\\output_delta\\errors"

# target_dirの中身を削除

shutil.rmtree(target_dir)
os.makedirs(target_dir)