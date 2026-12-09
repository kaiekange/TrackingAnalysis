from WMCore.Configuration import Configuration
config = Configuration()

config.section_('General')
config.General.requestName = 'JetMET0_Run2025E_PromptReco_v1_MINIAOD_S0M0_ver0_rec1'
config.General.transferLogs = True
config.section_('JobType')
config.JobType.psetName = '../test/residuals.py'
config.JobType.pluginName = 'Analysis'
config.JobType.pyCfgParams = ['RunOnData=True', 'GlobalTag=150X_dataRun3_Prompt_v1', 'EventScale=0', 'EventModulo=0', 'SampleType=JetHT']
config.JobType.allowUndistributedCMSSW = True
#config.JobType.maxMemoryMB = 4000
config.JobType.maxJobRuntimeMin = 1440 # min; most sites give glideins of at most 48 h, a 3000 min request never matches there

config.section_('Data')
config.Data.splitting='LumiBased'
config.Data.totalUnits = -1
config.Data.unitsPerJob = 50

#config.Data.allowNonValidInputDataset = True
config.Data.lumiMask = "JSON/recovery_20261208/mask_JetMET0_Run2025E_PromptReco_v1.json"
config.Data.publication = False
config.Data.inputDataset = '/JetMET0/Run2025E-PromptReco-v1/MINIAOD'
config.Data.outputDatasetTag = 'Run2025E_PromptReco_v1_MINIAOD_S0M0'
config.Data.publishDBS = 'https://cmsweb.cern.ch/dbs/prod/phys03/DBSWriter'
config.Data.outLFNDirBase = '/store/user/kakang/Run3TrackingAnalysis/Ntuple/Track-v20261122'

config.section_('User')
config.User.voGroup = 'becms'
config.section_('Site')
# config.Site.storageSite = 'T2_CH_CERN'
# config.Site.storageSite = 'T3_CH_CERNBOX'
config.Site.storageSite = 'T2_BE_IIHE'
config.Site.whitelist = ['T1_DE_KIT','T1_ES_PIC','T1_FR_CCIN2P3','T1_IT_CNAF','T1_UK_RAL','T1_US_FNAL','T2_BE_IIHE','T2_BE_UCL','T2_CH_CERN','T2_CH_CSCS','T2_DE_DESY','T2_DE_RWTH','T2_ES_CIEMAT','T2_IT_Bari','T2_IT_Legnaro','T2_US_Purdue']
config.section_('Debug')
config.Debug.extraJDL = ['+CMS_ALLOW_OVERFLOW=False']
