"""Print Kaggle accelerator quota (GPU/TPU used / total, refresh) for the account the CLI is authenticated as.
    python scripts/gpu_quota.py            (use KAGGLE_API_TOKEN=<path> for the team account)"""
from kaggle.api.kaggle_api_extended import KaggleApi
from kagglesdk.kernels.types.kernels_api_service import ApiGetAcceleratorQuotaStatisticsRequest

api = KaggleApi(); api.authenticate()
with api.build_kaggle_client() as kaggle:
    r = kaggle.kernels.kernels_api_client.get_accelerator_quota_statistics(ApiGetAcceleratorQuotaStatisticsRequest())
d = r.to_dict() if hasattr(r, "to_dict") else r.__dict__
def walk(x, pre=""):
    if isinstance(x, dict):
        for k, v in x.items():
            walk(v, f"{pre}{k}.")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            walk(v, f"{pre}{i}.")
    else:
        print(pre[:-1], x)
walk(d)
