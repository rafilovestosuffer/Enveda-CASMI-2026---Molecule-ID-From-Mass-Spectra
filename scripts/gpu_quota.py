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
# to_dict() renders the timedelta fields without their days part (1 day + 17,166 s printed as "17166.141.0s");
# read the hours from the timedelta objects instead (18 Oct 2026).
for name in ("gpu_quota", "tpu_quota"):
    q = getattr(r, name, None)
    if q is not None:
        used, allowed = q.time_used.total_seconds() / 3600, q.total_time_allowed.total_seconds() / 3600
        print(f"{name} HOURS used {used:.2f} of {allowed:.2f}, left {allowed - used:.2f}")
