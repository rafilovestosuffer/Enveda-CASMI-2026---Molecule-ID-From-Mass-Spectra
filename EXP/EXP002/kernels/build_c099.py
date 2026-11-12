"""D-2026-11-09-06: child-099 = child-098 + ExtLib rank-2 band (expA197 PASS, rule D-2026-11-09-05).
The overlay cell (code cell 14) gets one elif branch: a best external match with BAND_LO <= cosine < TAU (same K 4,
10 ppm + 0.002 Da, same ion mode, same library_max >= 0.9 protection) puts the matched structure at rank 2 (no change if it
is already rank 1 or 2; moved up if lower; inserted and the list cut to 25 if absent). The rank-1 rule (cosine >= TAU) is
unchanged. Audit gains band / band_moved. Every other code cell is byte-identical to child-098 except COMMIT_MODE.

    python EXP/EXP002/kernels/build_c099.py
      -> c099_mb45_extlib_band   rafiurrahman01, COMMIT_MODE 'fast' (the scoring rerun runs every stage in full)
      -> exp197_bandcheck        rafiurrahman01 CPU kernel: runs the patched cell on child-098's 400 visible lists
                                 (library_max protection off: frozen evidence is not in child-098's output)"""
import json
from pathlib import Path
K = Path(__file__).resolve().parent
SLUG = 'enveda-exp002-c099-mb45-extlib-band'
MSG = ('exp002 child-099 = child-098 (child-096 + ExtLib rank-1 overlay TAU 0.80) + ExtLib rank-2 band 0.70 <= cos < 0.80; '
       'expA197 PASS: HOLD-180 band fires 4/1200 (0 with truth), NP precision 0.68, NPX dbdrop +0.009 [+0.003, +0.017]; '
       'D-2026-11-09-06')
src = lambda c: ''.join(c['source'])
REPL = [
    ("# All operations fail safe: any exception preserves the 0.480 Variant M submission.csv untouched.\n",
     "# All operations fail safe: any exception preserves the 0.480 Variant M submission.csv untouched.\n"
     "# expA197 (D-2026-11-09-05 / -06): a best match with BAND_LO <= cosine < TAU puts the matched structure at rank 2.\n"),
    ("    LIB_TAU = 0.90      # Protect queries already strong in pipeline library\n",
     "    LIB_TAU = 0.90      # Protect queries already strong in pipeline library\n"
     "    BAND_LO = 0.70      # expA197 rank-2 band: BAND_LO <= cosine < TAU\n"),
    ("    promoted_count = 0\n",
     "    promoted_count = 0\n    band_count = 0\n    band_moved = 0\n"),
    ("                else:\n                    new_smis = ([match_smi] + smis)[:25]\n                    promoted_count += 1\n",
     "                else:\n                    new_smis = ([match_smi] + smis)[:25]\n                    promoted_count += 1\n"
     "            elif match_smi is not None and best_cos >= BAND_LO:\n"
     "                band_count += 1\n"
     "                if match_smi not in smis[:2]:\n"
     "                    rest = [s for s in smis if s != match_smi]\n"
     "                    new_smis = (rest[:1] + [match_smi] + rest[1:])[:25]\n"
     "                    band_moved += 1\n"),
    ("    audit = dict(molecules=len(sub), hits=hits_count, promoted=promoted_count, elapsed_s=elapsed)\n",
     "    audit = dict(molecules=len(sub), hits=hits_count, promoted=promoted_count, band=band_count, band_moved=band_moved,\n"
     "                 band_lo=BAND_LO, elapsed_s=elapsed)\n"),
    ("          f'{promoted_count} Rank-1 promotions applied in {elapsed}s.')\n",
     "          f'{promoted_count} Rank-1 promotions applied in {elapsed}s; band {band_count} ({band_moved} moved to rank 2).')\n"),
]


def patch(ov):
    for a, b in REPL:
        assert ov.count(a) == 1, a
        ov = ov.replace(a, b)
    compile(ov, 'cell', 'exec')
    return ov


def main():
    d98 = K / 'c098_mb45_extlib'
    nb = json.loads((d98 / 'enveda-exp002-c098-mb45-extlib.ipynb').read_text(encoding='utf-8'))
    meta = json.loads((d98 / 'kernel-metadata.json').read_text(encoding='utf-8'))
    code = [c for c in nb['cells'] if c['cell_type'] == 'code']
    code0 = [src(c) for c in code]
    assert len(code0) == 16 and code0[14].startswith('# ===== 0.500 APEX OVERLAY') and "COMMIT_MODE = 'smoke'" in code0[0]
    ov = patch(code0[14])
    code[14]['source'] = ov.splitlines(True)
    code[0]['source'] = code0[0].replace("COMMIT_MODE = 'smoke'", "COMMIT_MODE = 'fast'", 1).splitlines(True)
    code1 = [src(c) for c in code]
    assert all(code1[i] == code0[i] for i in range(16) if i not in (0, 14))
    for s in code1:
        compile(s, 'cell', 'exec')
    out = K / 'c099_mb45_extlib_band'; out.mkdir(exist_ok=True)
    (out / f'{SLUG}.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    meta.update(id=f'rafiurrahman01/{SLUG}', title=SLUG.replace('-', ' '), code_file=f'{SLUG}.ipynb', is_private=True)
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    (out / 'message.txt').write_text(MSG + '\n', encoding='utf-8')
    print('built', out.name, '| datasets', len(meta['dataset_sources']))

    # runtime check kernel (CPU, internet off): patched cell on child-098's visible lists
    chk = K / 'exp197_bandcheck'; chk.mkdir(exist_ok=True)
    body = (
        "import glob, shutil, json, os\nimport pandas as pd\n"
        "src = sorted(glob.glob('/kaggle/input/**/enveda-exp002-c098-mb45-extlib/submission.csv', recursive=True)"
        " or glob.glob('/kaggle/input/**/submission.csv', recursive=True), key=len)[0]\n"
        "print('base', src)\nshutil.copy(src, '/kaggle/working/submission.csv')\n"
        "base = pd.read_csv(src, dtype=str, keep_default_na=False)\n"
        "OVERLAY = " + repr(ov) + "\n"
        "exec(compile(OVERLAY, 'overlay', 'exec'))\n"
        "new = pd.read_csv('/kaggle/working/submission.csv', dtype=str, keep_default_na=False)\n"
        "audit = json.load(open('/kaggle/working/apex_extlib_audit.json'))\n"
        "b = base.set_index('molecule_id').smiles.str.split(';'); n = new.set_index('molecule_id').smiles.str.split(';').reindex(b.index)\n"
        "chg = [m for m in b.index if b[m] != n[m]]\n"
        "audit.update(changed_lists=len(chg), max_len=int(n.map(len).max()), rank1_changed=int(sum(b[m][0] != n[m][0] for m in b.index)),\n"
        "             same_set_or_one_added=all(set(n[m]) - set(b[m]) <= {n[m][0], n[m][1] if len(n[m]) > 1 else n[m][0]} for m in chg))\n"
        "json.dump(audit, open('/kaggle/working/bandcheck.json', 'w'), indent=1)\nprint(json.dumps(audit, indent=1))\n"
    )
    compile(body, 'chk', 'exec')
    (chk / 'enveda_exp197_bandcheck.py').write_text(body, encoding='utf-8')
    cm = dict(id='rafiurrahman01/enveda-exp197-bandcheck', title='enveda exp197 bandcheck', code_file='enveda_exp197_bandcheck.py',
              language='python', kernel_type='script', is_private=True, enable_gpu=False, enable_tpu=False, enable_internet=False,
              dataset_sources=['takumuhata/casmi26-extlib', 'samartalwar/casmi-2026-spectral-library-massbankharmonized'],
              competition_sources=['enveda-CASMI26-molecule-id-mass-spectra'],
              kernel_sources=['rafiurrahman01/enveda-exp002-c098-mb45-extlib'], model_sources=[])
    (chk / 'kernel-metadata.json').write_text(json.dumps(cm, indent=2) + '\n', encoding='utf-8')
    print('built', chk.name)


if __name__ == '__main__':
    main()
