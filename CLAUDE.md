# CLAUDE.md

Branch `CMSSW_16_0_7`: ntuple production (EDAnalyzer + crab) for the CMS IP/PV resolution analysis in release **CMSSW_16_0_7** (`el8_amd64_gcc13`). The analysis macros (`analysis/`) and the full documentation live on `master` (CMSSW_15_0_16); see `master:CLAUDE.md` for the EDAnalyzer description.

## Rules for this branch

- Keep `EDAnalyzers/` identical to `master` except for changes the release forces, so analyzer fixes on `master` can be cherry-picked. Release-specific changes so far:
  - `plugins/Residuals.cc`: `ROOT::RCompressionSetting::EAlgorithm::kZSTD` instead of `ROOT::kZSTD` (the ROOT of 16_0 has no `ROOT::kZSTD`).
- The full `process.residuals` configuration (`dumpPython`) is identical to the one of 15_0_15_patch4 (2026-12-09): `residuals_cfi.py` sets every PV-refit parameter explicitly.

## Setup and build (inside `cmssw-el8` only; crab runs there too, no condor in the container)

```bash
source /cvmfs/cms.cern.ch/cmsset_default.sh
cd /afs/cern.ch/work/k/kakang/IPres/CMSSW_16_0_7/src
cmsenv
scram b -j8
objdump -T ../lib/el8_amd64_gcc13/*TrackingAnalysis*.so | grep -o 'GLIBC_2\.[0-9]*' | sort -uV | tail -1   # must be <= GLIBC_2.28
```

## Crab production

From `EDAnalyzers/crab/` after `cmsenv` in this area (crab ships the current release): set `SAMPLETYPE` and `YEAR` in `submitData.sh`, then `DRYRUN=1 bash submitData.sh` and `crab proceed -d <dir>` per task, or `bash submitData.sh` to submit directly. Same setup as branch `CMSSW_15_0_15_patch4` (2025), plus no overflow.

- `UNITSPERJOB` per sample in `submitData.sh`: 25 lumis for ZeroBias, 50 for JetHT. 2026 ZeroBias has about the events/lumi of 2025 (B 3771, D 3132); JetMET about 1.4x 2025 (~6200).
- `maxJobRuntimeMin = 1440` in the template (most sites give glideins of at most 48 h).
- `config.Debug.extraJDL = ['+CMS_ALLOW_OVERFLOW=False']` in the template: jobs run only at whitelisted sites that hold the data. In 2025 overflow caused most failures (a black-hole node at T2_FR_GRIF; remote multi-source reads that crashed in `XrdAdaptor`), and `--siteblacklist` on resubmit does not stop overflow. Check `SPOOL_DIR/Job.N.submit` in the task webdir: `CMS_ALLOW_OVERFLOW = False`, `DESIRED_SITES` = whitelist ∩ data location.
- Move `crab_<task>/local` out of `src/` right after each dryrun (nested copies blow up the sandbox; see the 2025 branch).
- Dataset lists `DatasetList/data_<YEAR>_<SAMPLETYPE>.txt` (force-added): `<dataset> <globaltag> [whitelist]` per line. The whitelist holds every site with a DISK replica (DAS, 2026-12-09) except T2_IT_Pisa, T2_US_Caltech, T2_US_MIT, T2_FR_GRIF and T2_US_UCSD; every dataset keeps ≥ 2 full copies.
- Version tag `Track-v20261122`, output `/store/user/kakang/Run3TrackingAnalysis/Ntuple/Track-v20261122/<PD>/<era>/` on T2_BE_IIHE.

| Period | Datasets (PromptReco MINIAOD, reco release 16_0_2_patch1) | Global tag |
|---|---|---|
| 2026 | B, D (JetMET0+1 / ZeroBias) | 161X_dataRun3_Prompt_v1 |

- Only 2026B and 2026D are used: 2026C is a low-PU run (no run in the golden JSON) and 2026A is not used.
- The global tag 161X_dataRun3_Prompt_v1 is the user's choice. The PromptReco GT is 160X_dataRun3_Prompt_v1; both give bit-identical ntuples (1000-event tests, 2026-12-09).

Lumi mask: `JSON/Cert_Collisions2026_401624_403937_golden.json` (latest official golden, 2026-08-04): B 61 runs / 35983 lumis, D 31 runs / 20801 lumis (up to run 403867).
