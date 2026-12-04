#!/bin/bash

source /cvmfs/cms.cern.ch/crab3/crab.sh

SAMPLETYPE="ZeroBias"
# SAMPLETYPE="JetHT"

# CMSSW_15_0_15_patch4: the global tag is given per dataset in the dataset list (2nd column)
YEAR="2025"  # one of: 2025

# golden JSON per YEAR (2022-2024: official versions after the TrkML2026 review)
case "${YEAR}" in
    2025) LUMIMASK="JSON/Cert_Collisions2025_391658_398903_Golden.json" ;;
    *) echo "ERROR: unknown YEAR ${YEAR}" >&2; exit 1 ;;
esac

datasetlist="DatasetList/data_${YEAR}_${SAMPLETYPE}.txt"

configtemplate="crabConfigTemplateData.py"
ver="Track-v20261122"
# prodv="/store/group/phys_tracking/kakang/Run3TrackingAnalysis/Ntuple/${ver}"
prodv="/store/user/kakang/Run3TrackingAnalysis/Ntuple/${ver}"
pver="0"
EVENTSCALE=0
EVENTMODULO=0
# lumis per job at EventScale=0, sized for a median of ~3-6 h (2025 ZeroBias has 1.4-2x the events/lumi of 2024)
case "${SAMPLETYPE}" in
    ZeroBias) UNITSPERJOB=25 ;;
    JetHT) UNITSPERJOB=50 ;;
esac
DRYRUN="${DRYRUN:-0}"  # DRYRUN=1 bash submitData.sh: crab submit --dryrun, then crab proceed -d <dir>

datasets=()
globaltags=()
whitelists=()
while read -r name gt wl; do
  if [[ -z ${name} || ${name:0:1} == '#' ]]; then
    continue
  fi
  if [[ -z ${gt} ]]; then
    echo "ERROR: no global tag for ${name} in ${datasetlist}" >&2
    exit 1
  fi
  datasets+=("$name")
  globaltags+=("$gt")
  whitelists+=("$wl")
done < "$datasetlist"

for i in "${!datasets[@]}"; do

    dataset=${datasets[i]}
    GLOBALTAG=${globaltags[i]}

    split=(${dataset//\// })
    content=${split[0]}
    format=${split[2]}
    era_pro=$(echo ${split[1]} | sed "s|-|_|g")

	INPUTDATASET=${dataset}
	OUTLFN="${prodv}"

	rm -f crabConfig.py*

    REQUESTNAME="${content}_${era_pro}_${format}_S${EVENTSCALE}M${EVENTMODULO}_ver${pver}"
	OUTPUTDATASETTAG="${era_pro}_${format}_S${EVENTSCALE}M${EVENTMODULO}"

    cat ${configtemplate} | sed "s|REQUESTNAME|${REQUESTNAME}|g" \
        | sed "s|INPUTDATASET|${INPUTDATASET}|g" \
        | sed "s|OUTPUTDATASETTAG|${OUTPUTDATASETTAG}|g" \
        | sed "s|OUTLFN|${OUTLFN}|g" \
        | sed "s|GLOBALTAG|${GLOBALTAG}|g" \
        | sed "s|EVENTSCALE|${EVENTSCALE}|g" \
        | sed "s|EVENTMODULO|${EVENTMODULO}|g" \
        | sed "s|SAMPLETYPE|${SAMPLETYPE}|g" \
        | sed "s|LUMIMASK|${LUMIMASK}|g" \
        | sed "s|UNITSPERJOB|${UNITSPERJOB}|g" \
        > "crabConfig.py"

    # optional 3rd column of the dataset list: site whitelist (comma separated)
    if [[ -n ${whitelists[i]} ]]; then
        echo "config.Site.whitelist = ['${whitelists[i]//,/\',\'}']" >> crabConfig.py
    fi

    if [[ ${DRYRUN} == 1 ]]; then
        crab submit -c crabConfig.py --dryrun
    else
        crab submit -c crabConfig.py
    fi

done
