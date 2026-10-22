"""22 Oct (D-2026-10-22-11): k4 (shahedtheboss) dry runs of the 24 Oct slate while Rafi/rhrh GPU quota is out.
k4 kernels get their own slugs (suffix -k4) so their reports/val dirs never collide with the submittable Rafi/rhrh
runs; swaplib comes from a k4-owned copy of the team swaplib dataset. k4 runs are never queued or submitted."""
import json, shutil, glob, os
os.makedirs('tmp/ds_swaplib_k4', exist_ok=True)
shutil.copy('tmp/ds_swaplib/swaplib.parquet', 'tmp/ds_swaplib_k4/swaplib.parquet')
m = json.load(open('tmp/ds_swaplib/dataset-metadata.json'))
m['id'] = 'shahedtheboss/enveda-swaplib'
m['description'] = m['description'].replace('Rafi-account kernels', 'k4 (shahedtheboss) dry-run kernels')
json.dump(m, open('tmp/ds_swaplib_k4/dataset-metadata.json', 'w'), indent=1)

def mk(src, dst, slug, swap):
    if os.path.isdir(dst): shutil.rmtree(dst)
    os.makedirs(dst)
    nb = glob.glob(f'{src}/*.ipynb')[0]
    shutil.copy(nb, f'{dst}/{slug}.ipynb')
    k = json.load(open(f'{src}/kernel-metadata.json'))
    k.update(id=f'shahedtheboss/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb')
    if swap:
        k['kernel_sources'] = []
        k['dataset_sources'] = k['dataset_sources'] + ['shahedtheboss/enveda-swaplib']
    json.dump(k, open(f'{dst}/kernel-metadata.json', 'w'), indent=2)
    print(dst, k['id'], k['dataset_sources'][-1], k['kernel_sources'], k['competition_sources'])

mk('tmp/c060b_gluzdov_v18_k4', 'tmp/k4_c060b', 'enveda-exp002-c060b-k4', False)
for r in (3, 2):
    mk(f'tmp/c063b_r{r}_rhrh', f'tmp/k4_c063b_r{r}', f'enveda-exp002-c063b-c3sr{r}-k4', True)
