# CLAUDE.md

Branch `CMSSW_15_0_15_patch4`: ntuple production (EDAnalyzer + crab) for the CMS IP/PV resolution analysis in release **CMSSW_15_0_15_patch4** (`el8_amd64_gcc12`). The analysis macros (`analysis/`) and the full documentation live on `master` (CMSSW_15_0_16); see `master:CLAUDE.md` for the EDAnalyzer description.

## Rules for this branch

- Keep `EDAnalyzers/` identical to `master` except for changes the release forces, so analyzer fixes on `master` can be cherry-picked. Release-specific changes so far: none.
- The offline PV configuration (`offlinePrimaryVertices`) of this release is identical to 13_0_13 / 15_0_16, so `residuals_cfi.py` / `VertexReProducer` need no change.

## Setup and build (inside `cmssw-el8` only; crab runs there too, no condor in the container)

```bash
source /cvmfs/cms.cern.ch/cmsset_default.sh
cd /afs/cern.ch/work/k/kakang/IPres/CMSSW_15_0_15_patch4/src
cmsenv
scram b -j8
objdump -T ../lib/el8_amd64_gcc12/*TrackingAnalysis*.so | grep -o 'GLIBC_2\.[0-9]*' | sort -uV | tail -1   # must be <= GLIBC_2.28
```

## Crab production

From `EDAnalyzers/crab/` after `cmsenv` in this area (crab ships the current release): set `SAMPLETYPE` and `YEAR` in `submitData.sh`, then `DRYRUN=1 bash submitData.sh` (checks the splitting and runs a short local test) and `crab proceed -d <dir>` per task, or `bash submitData.sh` to submit directly.

- `UNITSPERJOB` is set per sample in `submitData.sh`: 25 lumis for ZeroBias, 50 for JetHT. 2025 ZeroBias has 1.4–2x the events/lumi of 2024; at 0.18 s/event (2024) a ZeroBias job takes about 4–8 h.
- `maxJobRuntimeMin = 1440` in the template. Most sites give glideins of at most 48 h, so a request of 3000 min (crab really asks for 50 h) never matches there: jobs whose data sit only at such sites stay idle forever (2023 JetHT, 2026-12).
- Move `crab_<task>/local` (the dryrun's unpacked copy of the release) out of `src/` right after each dryrun: the next task's sandbox packs every existing `local/`, so copies nest, and on 2026-12-06 the 8th JetHT dryrun hung for over an hour on AFS (sandbox 0.17 → 5.9 MB).
- The dryrun runtime estimate is useless: its local test runs 11 events and the first event (15–25 s) dominates the average. Use the event count and the measured time per event of earlier jobs instead.
- Dataset lists `DatasetList/data_<YEAR>_<SAMPLETYPE>.txt` (force-added): `<dataset> <globaltag> [whitelist]` per line; the global tag is per dataset. The optional 3rd column is a comma-separated site whitelist. For 2025 ZeroBias it holds every site with a DISK replica of the dataset (DAS, 2026-12-04) except T2_IT_Pisa (JetHT, DAS 2026-12-06: also except T2_US_Caltech and T2_US_MIT, after XRootD-client crashes at Caltech and bad_alloc at MIT in ZeroBias 2025; every dataset keeps ≥ 2 full copies): jobs then read locally, and remote reads through overflow were the main cause of read failures (8021/8028) in 2026-11.
- Version tag `Track-v20261122`, output `/store/user/kakang/Run3TrackingAnalysis/Ntuple/Track-v20261122/<PD>/<era>/` on T2_BE_IIHE.
- JetHT 2025 recovery (2026-12-08): 884 of 10443 jobs failed, mostly through overflow (a black-hole node at T2_FR_GRIF; JetMET0 G jobs at RALPP/IC reading RAL remotely crashed in `XrdAdaptor`). `--siteblacklist` on resubmit did not help, because overflow re-adds sites. Recovery tasks `<task>_rec1`: configs in `crab/recovery_20261208/`, masks in `crab/JSON/recovery_20261208/` (force-added). Mask = `crab report` notFinishedLumis minus the lumis of 21 failed jobs whose output was already valid on IIHE; `extraJDL = ['+CMS_ALLOW_OVERFLOW=False']`; whitelist without GRIF, IC, RALPP, UCSD, JINR (JetMET0 G: T1_UK_RAL only). All 863 jobs succeeded; processed lumis = mask for every task. The tuplelist needs both output dirs per dataset (original + `_rec1`).

| Period | Datasets (PromptReco MINIAOD, reco releases 15_0_6_patch1 … 15_0_15_patch4) | Global tag |
|---|---|---|
| 2025 | C–G (C, F: v1 + v2), JetMET0+1 / ZeroBias | 150X_dataRun3_Prompt_v1 |

Lumi mask: `JSON/Cert_Collisions2025_391658_398903_Golden.json`.

The newest prompt-reco release of 2025 is used, so every 2025 MINIAOD file can be read (an older release is not guaranteed to read files written by a newer one).
