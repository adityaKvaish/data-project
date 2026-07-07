import dagster as dg
import kagglehub
from pathlib import Path
from .resourses import AWSClientResource

# Download latest version

@dg.asset
def load_kaggle(bucket: AWSClientResource):
  path = kagglehub.dataset_download("khandelwalmanas/daily-commodity-prices-india")
  b = bucket.client()

  b.upload_file(
    path,
    "data-project",
    "bronze/kaggle/raw/khandelwalmanas/daily-commodity-prices-india",
    Config=bucket.transfer_config()
  )
  return path
  