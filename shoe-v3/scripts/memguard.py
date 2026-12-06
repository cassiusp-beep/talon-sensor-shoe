"""Memory guard for every heavy Python job on Cassius's Mac (MISTAKES 2026-12-06: ~88 GB on a 36 GB machine froze it).
macOS does not enforce RLIMIT_AS, so a watchdog thread polls this process's resident memory and kills the job past the cap.
It also refuses to start when the machine is short of memory (another heavy job running).
Use first thing in a script:  import memguard; memguard.guard(6)
"""
import os, sys, threading, time
import psutil


def guard(cap_gb=6.0, min_free_gb=10.0, poll_s=0.5):
    vm = psutil.virtual_memory()
    if vm.available < min_free_gb * 1024 ** 3:
        sys.exit(f"memguard: only {vm.available / 1024 ** 3:.1f} GB available (< {min_free_gb}); another heavy job is running. Not starting.")
    proc = psutil.Process(os.getpid())
    cap = cap_gb * 1024 ** 3

    def watch():
        while True:
            rss = 0
            try:
                kids = proc.children(recursive=True)
            except Exception:
                kids = []
            for p in [proc] + kids:
                try:
                    rss += p.memory_info().rss
                except Exception:                                                             # a child ended mid-poll: skip it, keep guarding
                    pass
            if rss > cap:
                sys.stderr.write(f"\nmemguard: {rss / 1024 ** 3:.1f} GB > cap {cap_gb} GB, killing this job\n"); sys.stderr.flush()
                for c in proc.children(recursive=True):
                    try: c.kill()
                    except Exception: pass
                os._exit(97)
            time.sleep(poll_s)

    threading.Thread(target=watch, daemon=True).start()
