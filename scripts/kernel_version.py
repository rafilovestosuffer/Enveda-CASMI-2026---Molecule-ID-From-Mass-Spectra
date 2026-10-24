"""Print the current version number of a Kaggle kernel (official Kaggle API, the account given by the environment).
    python scripts/kernel_version.py owner/slug [owner/slug ...]        (rhrh / k4: run through scripts/kg_rhrh.sh --py / kg_k4.sh --py)
25 Oct 2026: smoke_check.sh used to write version 1 into every queue line; a re-pushed kernel (c068, V0, V2) then pointed the
daily submitter at the dead first version. Prints 'owner/slug<TAB>version' per kernel; exit 1 if a lookup fails."""
import sys

from kaggle.api.kaggle_api_extended import KaggleApi
from kagglesdk.kernels.types.kernels_api_service import ApiGetKernelRequest

api = KaggleApi()
api.authenticate()
rc = 0
for ref in sys.argv[1:]:
    owner, slug = ref.split('/', 1)
    try:
        with api.build_kaggle_client() as kg:
            req = ApiGetKernelRequest()
            req.user_name = owner
            req.kernel_slug = slug
            v = int(kg.kernels.kernels_api_client.get_kernel(req).metadata.current_version_number)
        print(f'{ref}\t{v}')
    except Exception as exc:
        print(f'{ref}\tERROR {type(exc).__name__}: {exc}')
        rc = 1
sys.exit(rc)
