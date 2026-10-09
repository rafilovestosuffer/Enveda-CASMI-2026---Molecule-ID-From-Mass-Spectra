import os, sys, platform, shutil, subprocess
print("python", sys.version.split()[0], "| platform", platform.platform())
print("cpu_count", os.cpu_count())
try:
    import psutil; print("ram_gb", round(psutil.virtual_memory().total / 1e9, 1))
except Exception:
    print(open("/proc/meminfo").read().splitlines()[0])
print("disk_free_gb", round(shutil.disk_usage("/kaggle/working").free / 1e9, 1))
for m in ("torch", "torch_xla", "jax", "numpy", "pandas", "pyarrow"):
    try:
        mod = __import__(m); print(m, getattr(mod, "__version__", "?"))
    except Exception as e:
        print(m, "missing")
print("inputs", sorted(os.listdir("/kaggle/input"))[:10])
