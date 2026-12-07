"""Steps 1-2 of the PV/IP resolution measurement, as parallel condor jobs.

  python fill_hists.py range <period>   list the input files, submit the "range" jobs
  python fill_hists.py fill  <period>   merge range_*.root -> range.root, submit the "fill" jobs
  python fill_hists.py merge <period>   merge fill_*.root -> fill.root

Step 3: pv_res.cc (PV fits, pull table), then ip_res.cc (IP fits, PV error subtraction).
"""
import glob
import json
import os
import re
import subprocess
import sys

FILES_PER_JOB = 10

MACRO_DIR = "/afs/cern.ch/work/k/kakang/IPres/CMSSW_15_0_16/src/TrackingAnalysis/analysis/macros/ZeroBias"
STORAGE = "/eos/home-k/kakang/IPres/analysis/ZeroBias"
PROXY = "/afs/cern.ch/user/k/kakang/tmp/x509up_u158898"


def cmsenv_run(cmd):
    """Run a shell command in the CMSSW environment. Its xrootd client (5.7.2) works with IIHE;
    the system one (5.9.8) fails the GSI handshake ("malformed random tag ... kXGS_cert").
    The el8 release runs in the cmssw-el8 container (lxplus9: xrdfs does not start natively, and a
    library compiled on el9 cannot be loaded by the el8 jobs). The script goes through stdin because
    cmssw-el8 -- "..." breaks on single quotes."""
    script = ("source /cvmfs/cms.cern.ch/cmsset_default.sh && "
              "cd /afs/cern.ch/work/k/kakang/IPres/CMSSW_15_0_16/src && eval $(scramv1 runtime -sh) && "
              f"export X509_USER_PROXY={PROXY} && cd {MACRO_DIR} && {cmd}")
    return subprocess.run(["/cvmfs/cms.cern.ch/common/cmssw-el8", "--", "bash", "-s"], input=script,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)


def list_files(period):
    """List the input files on the submit host, so the jobs need no directory listing."""
    tuplelist = json.load(open(f"{MACRO_DIR}/tuplelist.json"))
    files, sizes = [], {}
    for entry in tuplelist[period]["data"]:
        m = re.match(r"(root://[^/]+)/(/.*)", entry["path"])
        server, path = m.group(1), m.group(2)
        out = cmsenv_run(f"xrdfs {server} ls -l {path}")
        if out.returncode != 0:
            sys.exit(f"cannot list {entry['path']}: {out.stderr.strip()}")
        n = 0
        for line in out.stdout.splitlines():
            parts = line.split()
            if parts and parts[-1].endswith(".root") and int(parts[3]) > 0:
                files.append(f"{server}/{parts[-1]}")
                sizes[files[-1]] = int(parts[3])
                n += 1
        print(f"{entry['path']}: {n} files")
    return drop_empty(files, sizes)


def drop_empty(files, sizes):
    """Drop files whose tree has 0 entries: a crab job whose events all fail HLT_ZeroBias_v* writes an empty tree
    (2025D runs 395896-395948: the ZeroBias PD there holds only HLT_Random events). Only files under 1 MB are opened;
    a file that cannot be opened or has no tree stops the listing."""
    small = [f for f in files if sizes[f] < 1000000]
    if not small:
        return files
    script = ("python3 - <<'EOF'\nimport sys, ROOT\n"
              f"for f in {small!r}:\n"
              "    t = ROOT.TFile.Open(f)\n"
              "    tr = t.Get('residuals/tree') if t and not t.IsZombie() else None\n"
              "    if not tr: print('BAD', f); sys.exit(1)\n"
              "    print('ENTRIES', tr.GetEntries(), f)\nEOF")
    out = cmsenv_run(script)
    if out.returncode != 0:
        sys.exit("cannot check the small files:\n" + out.stdout + out.stderr)
    empty = {l.split()[2] for l in out.stdout.splitlines() if l.startswith("ENTRIES 0 ")}
    if len([l for l in out.stdout.splitlines() if l.startswith("ENTRIES ")]) != len(small):
        sys.exit("small-file check incomplete:\n" + out.stdout + out.stderr)
    print(f"dropped {len(empty)} files with an empty tree ({len(small)} files under 1 MB checked)")
    return [f for f in files if f not in empty]


def njobs(period):
    nfiles = sum(1 for line in open(f"{STORAGE}/hists/{period}/files.txt") if line.strip())
    return (nfiles + FILES_PER_JOB - 1) // FILES_PER_JOB


def hadd(period, step):
    """Merge the per-job outputs; refuse if any job output is missing."""
    n = njobs(period)
    parts = [f"{STORAGE}/hists/{period}/{step}/{step}_{i}.root" for i in range(n)]
    missing = [i for i, p in enumerate(parts) if not os.path.exists(p)]
    if missing:
        sys.exit(f"{step}: {len(missing)}/{n} job outputs missing: {missing}")
    out = cmsenv_run(f"hadd -f {STORAGE}/hists/{period}/{step}.root " + " ".join(parts))
    if out.returncode != 0:
        sys.exit(f"hadd {step} failed:\n" + out.stdout + out.stderr)


def submit(period, step):
    n = njobs(period)
    os.makedirs(f"{STORAGE}/logs/{period}/fill", exist_ok=True)
    os.makedirs(f"{STORAGE}/hists/{period}/{step}", exist_ok=True)
    for old in glob.glob(f"{STORAGE}/hists/{period}/{step}/{step}_*.root"):
        os.remove(old)

    scheduler_log = f"./condor_logs/{step}_{period}.log"
    if os.path.exists(scheduler_log):
        os.remove(scheduler_log)

    submit_description = f"""
executable = fill_hists.sh
arguments = {period} {step} $(Process) {FILES_PER_JOB}
log = {scheduler_log}
JobBatchName = IPres_ZeroBias_{step}_{period}
MY.WantOS = "el8"
request_cpus = 1
request_memory = 2G
request_disk = 10M
+JobFlavour = "longlunch"
notify_user = kai.kang@cern.ch
notification = error
max_retries = 3
should_transfer_files = NO
queue {n}
"""
    subprocess.run(["condor_submit"], input=submit_description.encode(), check=True)


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("range", "fill", "merge"):
        sys.exit(__doc__)
    step, period = sys.argv[1], sys.argv[2]
    os.chdir(MACRO_DIR)
    # compile once here with CMSSW's ROOT (as the jobs use it), so the jobs do not all compile at once
    out = cmsenv_run("root -b -q -e 'gSystem->SetBuildDir(\"build_cmssw\", kTRUE);' -e '.L fill_hists.cc+O'")
    if out.returncode != 0 or "error" in out.stdout.lower() + out.stderr.lower():
        sys.exit("compilation of fill_hists.cc failed:\n" + out.stdout + out.stderr)

    if step == "range":
        os.makedirs(f"{STORAGE}/hists/{period}", exist_ok=True)
        files = list_files(period)
        with open(f"{STORAGE}/hists/{period}/files.txt", "w") as f:
            f.write("\n".join(files) + "\n")
        print(f"{len(files)} files -> {njobs(period)} jobs")
        submit(period, "range")
    elif step == "fill":
        hadd(period, "range")
        submit(period, "fill")
    else:
        hadd(period, "fill")


if __name__ == "__main__":
    main()
