"""Diagnostic script to test dependency resolution on head vs worker nodes.

Uses a local dummy package 'mylib' (version 2, with _cleanup_cuda) shipped
via working_dir. If a stale version 1 (without _cleanup_cuda) is installed
in site-packages on the Docker image, this test reveals which version wins.

Structure:
  mylib/           -> Version 2 (shipped in working_dir, has _cleanup_cuda)
  mylib_v1/        -> Version 1 (simulates Docker image, no _cleanup_cuda)
"""

import os
import sys
import importlib
import traceback

import ray

TARGET_MODULE = "mylib.actor"
TARGET_CLASS = "MyActor"
TARGET_ATTR = "_cleanup_cuda"


def check_module():
    """Import the target module and return diagnostic info."""
    info = {
        "hostname": os.uname().nodename,
        "pid": os.getpid(),
        "sys_path": sys.path[:],
        "module_file": None,
        "module_version": None,
        "has_target_attr": None,
        "class_attrs": [],
        "error": None,
    }

    try:
        # Force reimport to avoid cached modules
        for mod_name in list(sys.modules):
            if mod_name == "mylib" or mod_name.startswith("mylib."):
                del sys.modules[mod_name]

        mod = importlib.import_module(TARGET_MODULE)
        info["module_file"] = getattr(mod, "__file__", "unknown")
        info["module_version"] = getattr(mod, "VERSION", "unknown")

        cls = getattr(mod, TARGET_CLASS, None)
        if cls is None:
            info["error"] = f"{TARGET_CLASS} not found in module"
        else:
            info["has_target_attr"] = hasattr(cls, TARGET_ATTR)
            info["class_attrs"] = [
                a for a in dir(cls) if not a.startswith("__")
            ]
    except Exception:
        info["error"] = traceback.format_exc()

    return info


@ray.remote(num_cpus=1)
class WorkerChecker:
    """Actor scheduled on a worker node to check module resolution."""

    def check(self):
        return check_module()


def print_info(label, info):
    """Pretty-print diagnostic info."""
    print(f"\n{'='*60}")
    print(f"  {label}")
    print(f"{'='*60}")
    print(f"  Hostname : {info['hostname']}")
    print(f"  PID      : {info['pid']}")
    print(f"  Module   : {TARGET_MODULE}")
    print(f"  Version  : {info['module_version']}")
    print(f"  File     : {info['module_file']}")
    print(f"  Has {TARGET_ATTR}: {info['has_target_attr']}")

    if info["error"]:
        print(f"\n  ERROR:\n{info['error']}")

    print(f"\n  sys.path (first 10 entries):")
    for i, p in enumerate(info["sys_path"][:10]):
        marker = ""
        if "runtime_resources/working_dir" in p:
            marker = " <-- working_dir"
        elif "site-packages" in p:
            marker = " <-- site-packages"
        print(f"    [{i}] {p}{marker}")
    if len(info["sys_path"]) > 10:
        print(f"    ... ({len(info['sys_path'])} total)")

    print(f"\n  Class attributes:")
    for attr in sorted(info["class_attrs"]):
        marker = " <-- TARGET" if attr == TARGET_ATTR else ""
        print(f"    - {attr}{marker}")


def main():
    print(f"Target module : {TARGET_MODULE}")
    print(f"Target class  : {TARGET_CLASS}")
    print(f"Target attr   : {TARGET_ATTR}")
    print(f"Expected      : version=2, {TARGET_ATTR}=True")

    ray.init()

    # Check head node (driver)
    head_info = check_module()
    print_info("HEAD NODE (driver)", head_info)

    # Check worker node (via actor)
    checker = WorkerChecker.remote()
    worker_info = ray.get(checker.check.remote())
    print_info("WORKER NODE (actor)", worker_info)

    # Compare
    print(f"\n{'='*60}")
    print(f"  COMPARISON")
    print(f"{'='*60}")

    head_file = head_info["module_file"] or "N/A"
    worker_file = worker_info["module_file"] or "N/A"
    head_ver = head_info["module_version"]
    worker_ver = worker_info["module_version"]

    print(f"  Head   -> version={head_ver}, file={head_file}")
    print(f"  Worker -> version={worker_ver}, file={worker_file}")
    print(f"  Head   has {TARGET_ATTR}: {head_info['has_target_attr']}")
    print(f"  Worker has {TARGET_ATTR}: {worker_info['has_target_attr']}")

    # Verdict
    print(f"\n{'='*60}")
    ok = True

    if head_ver != 2:
        print(f"  FAIL: Head loaded version {head_ver} (expected 2)")
        ok = False
    if worker_ver != 2:
        print(f"  FAIL: Worker loaded version {worker_ver} (expected 2)")
        ok = False
    if not head_info["has_target_attr"]:
        print(f"  FAIL: Head missing {TARGET_ATTR}")
        ok = False
    if not worker_info["has_target_attr"]:
        print(f"  FAIL: Worker missing {TARGET_ATTR}")
        ok = False
    if head_file != worker_file:
        print(f"  WARN: Head and worker load from different paths")

    if ok:
        print("  PASS: Both nodes loaded version 2 with _cleanup_cuda.")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
