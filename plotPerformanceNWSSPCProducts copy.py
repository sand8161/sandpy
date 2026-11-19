#############################################################################
#
#
#
# Example command: python 
#
# Author:    Thea Sandmael - 20250821
# Last edit: Thea Sandmael - 20260112
#
#############################################################################

import argparse, glob, re, time
import matplotlib.pyplot as plt
import geopandas as gpd
import numpy as np
import pandas as pd
import seaborn as sns
from calendar import timegm
from frechetdist import frdist
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, BoundaryNorm
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
from os import makedirs, path
from scipy.interpolate import interp1d
from scipy.spatial.distance import cdist
from shapely import wkt
from shapely.geometry import Point, LineString
from sklearn.cluster import DBSCAN
from sklearn.metrics import confusion_matrix
from sklearn.neighbors import NearestNeighbors
from statsmodels.distributions.empirical_distribution import ECDF
from sys import argv
from tqdm import tqdm

def main(years,     
         DATFolder       = "/Users/thea.sandmael/data/DATdata",
         mdFolder        = "/Users/thea.sandmael/data/SPC_mds",
         outlookFolder   = "/Users/thea.sandmael/data/SPC_outlooks",
         outputFolder    = "/Users/thea.sandmael/data",
         reportFolder    = "/Users/thea.sandmael/data/StormReports/expanded",
         spcReportFolder = "/Users/thea.sandmael/data/SPC_preliminary_reports",
         warningFolder   = "/Users/thea.sandmael/data/NWS_warnings",
         watchFolder     = "/Users/thea.sandmael/data/SPC_watches"):
   
   yearsstr = "{}".format(years[0]) if len(years) == 1 else "{}-{}".format(years[0], years[-1])
   print(yearsstr)
   datfiles = sorted(f for y in years for f in glob.glob(f"{DATFolder}/{y}/{y}_DAT_points_tornadoIDs.csv"))
   dats = {}
   yearlydat = pd.DataFrame()
   print("Reading in files {}:".format(", ".join(datfiles)))
   for f in tqdm(datfiles):
      try:
         r = pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)
         dats[f[f.rfind('/')+1:f.rfind('/')+5]] = r
         yearlydat = pd.concat([yearlydat, r])
      except OSError as err:
         print("Error reading file {}:\n{}\nExiting.".format(f, err))
         exit()
   # mdfiles = sorted(f for y in years for f in glob.glob(f"{mdFolder}/{y}/{y}_MDs_pop.csv"))
   # mds = {}
   # print("Reading in files {}:".format(", ".join(mdfiles)))
   # for f in tqdm(mdfiles):
   #    try:
   #       mds[f[f.rfind('/')+1:f.rfind('/')+5]] = pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)
   #    except OSError as err:
   #       print("Error reading file {}:\n{}\nExiting.".format(f, err))
   #       exit()
   # outlookfiles = sorted(f for y in years for f in glob.glob(f"{outlookFolder}/{y}/{y}_outlooks.csv"))
   # outlooks = {}
   # print("Reading in files {}:".format(", ".join(outlookfiles)))
   # for f in tqdm(outlookfiles):
   #    try:
   #       outlooks[f[f.rfind('/')+1:f.rfind('/')+5]] = pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)
   #    except OSError as err:
   #       print("Error reading file {}:\n{}\nExiting.".format(f, err))
   #       exit()   
   reportfiles = sorted(f for y in years for f in glob.glob(f"{reportFolder}/{y}_*Expanded.csv"))
   reports = {}
   yearlyrep = pd.DataFrame()
   print("Reading in files {}:".format(", ".join(reportfiles)))
   for f in tqdm(reportfiles):
      try:
         r = pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)
         reports[f[f.rfind('/')+1:f.rfind('/')+5]] = r
         yearlyrep = pd.concat([yearlyrep, r])
      except OSError as err:
         print("Error reading file {}:\n{}\nExiting.".format(f, err))
         exit()   
   spcfreportfiles = sorted(f for y in years for f in glob.glob(f"{spcReportFolder}/{y}/{y}_filtered_reports_withIssueTime.csv"))
   spcfreports = {}
   print("Reading in files {}:".format(", ".join(spcfreportfiles)))
   yearlyspcfrep = pd.DataFrame()
   yearlyspcurep = pd.DataFrame()
   for f in tqdm(spcfreportfiles):
      try:
         r = pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)
         spcfreports[f[f.rfind('/')+1:f.rfind('/')+5]] = r
         yearlyspcfrep = pd.concat([yearlyspcfrep, r])
      except OSError as err:
         print("Error reading file {}:\n{}\nExiting.".format(f, err))
         exit()
   spcureportfiles = sorted(f for y in years for f in glob.glob(f"{spcReportFolder}/{y}/{y}_unfiltered_reports_withIssueTime.csv"))
   spcureports = {}
   print("Reading in files {}:".format(", ".join(spcureportfiles)))
   for f in tqdm(spcureportfiles):
      try:
         r = pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)
         spcureports[f[f.rfind('/')+1:f.rfind('/')+5]] = r
         yearlyspcurep = pd.concat([yearlyspcurep, r])
      except OSError as err:
         print("Error reading file {}:\n{}\nExiting.".format(f, err))
         exit()
   # warnfiles = sorted(f for y in years for f in glob.glob(f"{warningFolder}/{y}/{y}_warnings_withText_tags_pop_rep.csv"))
   # warnings = {}
   # print("Reading in files {}:".format(", ".join(warnfiles)))
   # for f in tqdm(warnfiles):
   #    try:
   #       warnings[f[f.rfind('/')+1:f.rfind('/')+5]] = pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)
   #    except OSError as err:
   #       print("Error reading file {}:\n{}\nExiting.".format(f, err))
   #       exit()
   # watchfiles = sorted(f for y in years for f in glob.glob(f"{watchFolder}/{y}/{y}_watches_pop_rep.csv"))
   # watches = {}
   # print("Reading in files {}:".format(", ".join(watchfiles)))
   # for f in tqdm(warnfiles):
   #    try:
   #       watches[f[f.rfind('/')+1:f.rfind('/')+5]] = pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)
   #    except OSError as err:
   #       print("Error reading file {}:\n{}\nExiting.".format(f, err))
   #       exit()     
   
   fp = FontProperties(fname='/Users/thea.sandmael/Library/Fonts/Montserrat-Regular.ttf')

   plt.rcParams['text.usetex'] = False  # MathText (default)
   plt.rcParams.update({
   'font.family': 'Montserrat',
   'mathtext.fontset': 'custom',
   'mathtext.rm': 'Montserrat',
   'mathtext.it': 'Montserrat:italic',
   'mathtext.bf': 'Montserrat:bold',})
   plt.rcParams['font.weight'] = "regular"
   # plt.rcParams['font.size'] = 16
   plt.rcParams['axes.edgecolor'] = '#595959'       # axes spines
   plt.rcParams['axes.labelcolor'] = '#595959'      # axis labels
   plt.rcParams['xtick.color'] = '#595959'          # tick lines on x-axis
   plt.rcParams['ytick.color'] = '#595959'          # tick lines on y-axis
   plt.rcParams['xtick.labelcolor'] = '#595959'     # tick labels on x-axis
   plt.rcParams['ytick.labelcolor'] = '#595959'     # tick labels on y-axis
   plt.rcParams['axes.titlecolor'] = '#595959'      # title text color
   plt.rcParams['text.color'] = '#595959'            # default text color
   plt.rcParams['hatch.linewidth'] = 0.5
   plt.rcParams['legend.fontsize'] = 12
   reports = {}
   reports[yearsstr] = yearlyrep
   spcfreports[yearsstr] = yearlyspcfrep
   spcureports[yearsstr] = yearlyspcurep
   dats[yearsstr] = yearlydat
   outname = "{}/{}_yearlyStats.csv".format(outputFolder, yearsstr)
   dfo = pd.DataFrame()
   for iRep, rep in reports.items():
      year = int(rep["year"].values[0]) if rep["year"].nunique() == 1 else yearsstr
      row = {'year' : year}
      print("\n\n---------------------------------\n\n")
      print("Year = {}".format(year))
      print("\n---------------\n")
      wcols = [c for c in rep.columns if "warning" in c.lower()]
      rep["convectiveDay"] = (pd.to_datetime(rep["unixTime"], unit="s", utc=True).sub(pd.Timedelta(hours=12)).dt.date)
      rep['magnitude'] = pd.to_numeric(rep['magnitude'].astype(str).str.replace(r'[<>]=?', '', regex=True).str.strip().replace('U', None), errors='coerce')
      rep['maxMagnitudeAcrossSeg'] = pd.to_numeric(rep['maxMagnitudeAcrossSeg'].astype(str).str.replace(r'[<>]=?', '', regex=True).str.strip().replace('U', None), errors='coerce')
      rep["subSevereHail"] = rep["hail"] & (rep["magnitude"] < 1)
      rep["subSevereWind"] = rep["wind"] & (rep["magnitude"] < 50)
      rep["subSevere"] = rep["subSevereHail"] | rep["subSevereWind"]
      rep["tornadoWidth"]    = 0.9144 * rep["tornadoWidth"]
      rep["maxTornadoWidth"] = 0.9144 * rep["maxTornadoWidth"]
      rep["tornadoAvgSpeed"]  = (1609.344 * rep["tornadoLength"])/(60 * rep["durationMin"])
      rep["tornadoLengthLinear"], rep["tornadoDirectionLinear"] = haversine(rep["beginLatitude"], rep["beginLongitude"], rep["endLatitude"], rep["endLongitude"], direction=True)
      rep["tornadoAvgSpeedLinear"]  = 1000*rep["tornadoLengthLinear"]/(60 * rep["durationMin"])
      rep["tornadoAvgSpeed"]        = rep.groupby("oneTorID")["tornadoAvgSpeed"].transform(lambda x:        round(x.mean(), 2) if not x.isnull().all() else pd.NA)
      rep["tornadoAvgSpeedLinear"]  = rep.groupby("oneTorID")["tornadoAvgSpeedLinear"].transform(lambda x:  round(x.mean(), 2) if not x.isnull().all() else pd.NA)
      rep["tornadoLengthLinear"]    = rep.groupby("oneTorID")["tornadoLengthLinear"].transform(lambda x:    round(x.sum(),  2) if not x.isnull().all() else pd.NA)
      rep["tornadoDirectionLinear"] = rep.groupby("oneTorID")["tornadoDirectionLinear"].transform(lambda x: round(x.mean(), 2) if not x.isnull().all() else pd.NA)
      if wcols:
         rep[wcols] = rep[wcols].fillna("").astype("string").replace({"-99900": pd.NA, "": pd.NA})
         for c in wcols: rep[c] = rep[c].str.split(";;")
         newCols = pd.DataFrame({"tornadoWarned" : [1 if isinstance(w, list) and "TO" in w else 0 for w in rep["warningType"]],
                                  "severeWarned":   [1 if isinstance(w, list) and "SV" in w else 0 for w in rep["warningType"]],
                                  "marineWarned":   [1 if isinstance(w, list) and "MA" in w else 0 for w in rep["warningType"]]})
         newCols["torpossibleWarned"] = [1 if isinstance(w, list) and "POSSIBLE" in w and s == 1 else 0 for w, s in zip(rep["warningTornadoTag"], newCols["severeWarned"])]
         newCols["wspoutWarned"]      = [1 if isinstance(w, list) and ("POSSIBLE" in w or "OBSERVED" in w) and s == 1 else 0 for w, s in zip(rep["warningTornadoTag"], newCols["marineWarned"])]
         newCols["tormaWarned"]       = newCols["wspoutWarned"] | newCols["tornadoWarned"]
         newCols["tormasvrWarned"]    = (newCols["tornadoWarned"] | newCols["marineWarned"] | newCols["severeWarned"])
         newCols["tormapoWarned"]     = (newCols["tornadoWarned"] | newCols["wspoutWarned"] | newCols["torpossibleWarned"])
         rep = pd.concat([rep.reset_index(drop=True), newCols.reset_index(drop=True)], axis=1)
      directionAnalysis(rep.groupby("oneTorID").first(), year)
      typreps = extractReportTypes(rep)
      for typ, df in typreps.items():
         lowertyp = typ.lower()
         if "stormEventsReportID" in df.columns:
            row["num{}{}Reports".format(typ.upper()[0], typ[1:])] = df["stormEventsReportID"].nunique()
            row["numSig{}{}Reports".format(typ.upper()[0], typ[1:])] = df[df["type"].str.contains("sig", case=False, na=False)]["stormEventsReportID"].nunique()
         else:
            row["num{}{}Reports".format(typ.upper()[0], typ[1:])] = len(df)
            if "hail" in lowertyp or "wind" in lowertyp:
               row["numSig{}{}Reports".format(typ.upper()[0], typ[1:])] = len(df[df["type"].str.contains("sig", case=False, na=False)])
         if "tornado" in lowertyp and "first" not in lowertyp and "spc" not in lowertyp:
            row["num{}{}es".format(typ.upper()[0], typ[1:])] = df["oneTorID"].nunique()
            row["numSig{}{}es".format(typ.upper()[0], typ[1:])] = df[df["type"].str.contains("sig", case=False, na=False)]["oneTorID"].nunique()
            row["numAntiCyclonic{}{}es".format(typ.upper()[0], typ[1:])] = df[df["anticyclonic"] == 1]["oneTorID"].nunique()
            
            if "DATpoint" in df.columns:
               row = DATanalysis(df, row, typ)
               row = DATpathComparison(dats[iRep], df, row, year, plotting=True)
      if iRep in spcfreports.keys():
         repf = spcfreports[iRep]
         repf["unixTime"] = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in repf["timestamp"]]
         repf["convectiveDay"] = (pd.to_datetime(repf["unixTime"], unit="s", utc=True).sub(pd.Timedelta(hours=12)).dt.date)
         typreps = {**typreps, **{k + "SPCf": v for k, v in extractReportTypes(repf).items()}}
         row = compareTornadoReports(typreps["tornado"].groupby("oneTorID").first(), typreps["tornadoSPCf"], row, plotting = True, prefix = "SPCprelimReportsFiltered", title="{} NCEI & SPC Filtered Tornado Report Comparison".format(row["year"]))
      if iRep in spcureports.keys():
         repu = spcureports[iRep]
         repu["unixTime"] = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in repu["timestamp"]]
         repu["convectiveDay"] = (pd.to_datetime(repu["unixTime"], unit="s", utc=True).sub(pd.Timedelta(hours=12)).dt.date)
         typreps = {**typreps, **{k + "SPCu": v for k, v in extractReportTypes(repu).items()}}
         row = compareTornadoReports(typreps["tornado"].groupby("oneTorID").first(), typreps["tornadoSPCu"], row, plotting = True, prefix = "SPCprelimReportsUnfiltered", title="{} NCEI & SPC Unfiltered Tornado Report Comparison".format(row["year"]))

      print(row)
      # exit()
      # if iRep in warnings.keys():
      #    warn = warnings[iRep]
      #    if "DATpoint" not in rep.columns:
      #       warn["hailMagnitudeWarningMax"] = pd.to_numeric(warn["hailMagnitudeWarningMax"].replace("U", pd.NA), errors="coerce")
      #       warn["windMagnitudeWarningMax"] = pd.to_numeric(warn["windMagnitudeWarningMax"].replace("U", pd.NA), errors="coerce")
      #       warn["severe"] = (warn["hailMagnitudeWarningMax"] >= 1) | (warn["windMagnitudeWarningMax"] >= 50)
      #       warn["HAILTAGNUM"] = (warn["HAILTAG"].astype(str).str.extract(r'(\d+\.?\d*)')[0].astype(float))
      #       warn["WINDTAGNUM"] = (warn["WINDTAG"].astype(str).str.extract(r'(\d+\.?\d*)')[0].astype(float))
      #       warn["SEVERETAG"] = (warn["HAILTAGNUM"] >= 1) | (warn["WINDTAGNUM"] >= 50)
      #       torwarns = warn[warn["warnUCT"] == "TOR"]
      #       svrwarns = warn[warn["warnUCT"] == "SVR"]
      #       svrnontorwarns = warn[(warn["warnUCT"] == "SVR") & (warn["TORNADOTAG"].isna())]
      #       torposswarns  = warn[(warn["warnUCT"] == "SVR") & (warn["TORNADOTAG"] == "POSSIBLE")]
      #       smwwarns  = warn[warn["warnUCT"] == "SMW"]
      #       smwnonsvrwarns = warn[(warn["warnUCT"] == "SMW") & ((warn["TORNADOTAG"].isna()) & (warn["SEVERETAG"].isna()))]
      #       smwnontorwarns = warn[(warn["warnUCT"] == "SMW") & (warn["TORNADOTAG"].isna())]
      #       smwsvrwarns  = warn[(warn["warnUCT"] == "SMW") & warn["SEVERETAG"]]
      #       smwsvrtorwarns  = warn[(warn["warnUCT"] == "SMW") & ((~warn["TORNADOTAG"].isna()) | (warn["SEVERETAG"]))]
      #       smwtorwarns  = warn[(warn["warnUCT"] == "SMW") & (~warn["TORNADOTAG"].isna())]
      #       row["numTorWarnings"] = len(torwarns)
      #       row["numSvrWarnings"] = len(svrwarns)
      #       row["numSvrTorPosWarnings"] = len(torposswarns)
      #       row["numSmwWarnings"] = len(smwwarns)
      #       row["numSmwSvrTorWarnings"] = len(smwsvrtorwarns)
      #       row["numSmwSvrWarnings"] = len(smwsvrwarns)
      #       row["numSmwTorWarnings"] = len(smwtorwarns)
      #       row["fpTor"]    = len(torwarns[torwarns["tornado"] == 0])
      #       row["fpSvr"]    = len(svrwarns[svrwarns["severe"] == 0])
      #       row["fpSmwSvrTor"] = len(smwsvrtorwarns[(smwsvrtorwarns["severe"] == 0) & (smwsvrtorwarns["tornado"] == 0)])
      #       row["fpSmwSvr"] = len(smwsvrwarns[smwsvrwarns["severe"] == 0])
      #       row["fpSmwTor"] = len(smwtorwarns[smwtorwarns["tornado"] == 0])
      #       row["fpTorPossible"] = len(torposswarns[torposswarns["tornado"] == 0])
      #       row["tnTor"]    = len(svrnontorwarns[svrnontorwarns["tornado"] == 0])
      #       row["tnSvr"]    = len(rep[(rep["subSevere"]) & (rep["warned"] == 0)])
      #       row["tnSmwSvrTor"] = len(smwnonsvrwarns[(smwnonsvrwarns["severe"] == 0) & (smwnonsvrwarns["tornado"] == 0)])
      #       row["tnSmwSvr"] = len(smwnonsvrwarns[(smwnonsvrwarns["severe"] == 0) & (smwnonsvrwarns["tornado"] == 0)])
      #       row["tnSmwTor"] = len(smwnontorwarns[smwnontorwarns["tornado"] == 0])
      #       row["tnTorPossible"] = len(len(svrnontorwarns[svrnontorwarns["tornado"] == 0]))
      #       row["verifTor"] = len(torwarns[torwarns["tornado"] == 1])
      #       row["verifSvr"] = len(svrwarns[svrwarns["severe"] == 1])
      #       row["verifSmwSvrTor"] = len(smwsvrtorwarns[(smwsvrtorwarns["severe"] == 1) | (smwsvrtorwarns["tornado"] == 1)])
      #       row["verifSmwSvr"] = len(smwsvrwarns[smwsvrwarns["severe"] == 1])
      #       row["verifSmwTor"] = len(smwtorwarns[smwtorwarns["tornado"] == 1])
      #       row["verifTorPossible"] = len(torposswarns[torposswarns["tornado"] == 1])
      #       print("Number of tornado warnings = {}".format(row["numTorWarnings"]))
      #       print("Number of severe thunderstorm warnings = {}".format(row["numSvrWarnings"]))
      #       print("Number of severe thunderstorm warnings with tornado possible = {}".format(row["numSvrTorPosWarnings"]))
      #       print("Number of special marine warnings = {}".format(row["numSmwWarnings"]))
      #       print("Number of special marine warnings with tags exceeding severe = {}".format(row["numSmwSvrWarnings"]))
      #       print("Number of special marine warnings with waterspout tags = {}".format(row["numSmwTorWarnings"]))

      #       for typ in ["tornado", "hail", "wind"]:
      #          temprep = rep[rep["severeType"] == typ.capitalize()].copy()
      #          firstEvents = temprep.groupby("convectiveDay").first()
      #          repid = "stormEventsReportID" if typ != "tornado" else "oneTorID"
      #          numReports  = temprep[repid].nunique()
      #          print("\n---------------\n")
      #          print("___{}___".format(typ.capitalize()))
      #          print("Number of {} reports = {}".format(typ, numReports))
      #          row["num{}Reports".format(typ)] = numReports
      #          if typ == "tornado":
      #             tordata = {}
      #             tordata["tors+spouts"] = temprep
      #             tordata["tors"] = temprep[temprep["spout"] == 0].copy()
      #             tordata["spouts"] = temprep[temprep["spout"] == 1].copy()
      #             row["numNonSpoutReports"] = tordata["tors"][repid].nunique()
      #             row["numSpoutReports"]    = tordata["spouts"][repid].nunique()
      #             datatype = list(tordata.keys())
      #             for t in datatype:
      #                data = tordata[t]
      #                numData = data[repid].nunique()
      #                print("{} stats ({}):".format(t, numData))
      #                firstEvents = data.groupby("convectiveDay").first()
      #                grouped = data.groupby(repid)
      #                print("Min duration    = {} min".format(round(grouped["totalDurationMin"].first().min())))
      #                print("Median duration = {} min".format(round(grouped["totalDurationMin"].first().median())))
      #                print("Mean duration   = {} min".format(round(grouped["totalDurationMin"].first().mean())))
      #                print("Max duration    = {} min".format(round(grouped["totalDurationMin"].first().max())))
      #                cats = {"{}".format(t): grouped["tormaWarned"], "{}TorPossible".format(t) : grouped["tormapoWarned"]}
      #                for n, c in cats.items():
      #                   row["tp_{}".format(n)]        = c.all().sum()
      #                   row["fn_{}".format(n)]        = numData - row["tp_{}".format(n)]
      #                   row["tppartial_{}".format(n)] = c.any().sum()
      #                   row["fnpartial_{}".format(n)] = numData - row["tppartial_{}".format(n)]
      #                cats = {"{}First".format(t): firstEvents, "{}Minutes".format(t): data}
      #                for n, c in cats.items():
      #                   row["tp_{}".format(n)] = c["tormaWarned"].sum()
      #                   row["fn_{}".format(n)] = len(c) - row["tp_{}".format(n)]
      #                   row["tpTorPossible_{}".format(n)] = c["tormapoWarned"].sum()
      #                   row["fnTorPossible_{}".format(n)] = len(c) - row["tp_{}".format(n)]
      #                print("Tornado POD:  {}/{} = {}%".format(row["tp_{}".format(t)], numData, round(100*row["tp_{}".format(t)]/numData, 2)))
      #                print("Tornado POD with tor possible:  {}/{} = {}%".format(row["tp_{}TorPossible".format(t)], numData, round(100*row["tp_{}TorPossible".format(t)]/numData, 2)))
      #                print("Tornado POD counting partially warned:  {}/{} = {}%".format(row["tppartial_{}".format(t)], numData, round(100*row["tppartial_{}".format(t)]/numData, 2)))
      #                print("Tornado POD with tor possible counting partially warned:  {}/{} = {}%".format(row["tppartial_{}TorPossible".format(t)], numData, round(100*row["tppartial_{}TorPossible".format(t)]/numData, 2)))
      #                print("First tornado POD:  {}/{} = {}%".format(row["tp_{}First".format(t)], len(firstEvents), round(100*row["tp_{}First".format(t)]/len(firstEvents), 2)))
      #                print("First tornado POD with tor possible:  {}/{} = {}%".format(row["tpTorPossible_{}First".format(t)], len(firstEvents), round(100*row["tpTorPossible_{}First".format(t)]/len(firstEvents), 2)))
      #                print("Tornado minutes POD:  {}/{} = {}%".format(row["tp_{}Minutes".format(t)], len(data), round(100*row["tpTorPossible_{}Minutes".format(t)]/len(data), 2)))
      #                print("Tornado minutes POD with tor possible:  {}/{} = {}%".format(row["tpTorPossible_{}Minutes".format(t)], len(data), round(100*row["tpTorPossible_{}Minutes".format(t)]/len(data), 2)))
      #                print("\n---------------\n")
      #          else:
      #             grouped = temprep.groupby(repid)
      #             firstEvents = temprep.groupby("convectiveDay").first()
      #             print("Min duration    = {} min".format(round(grouped["durationMin"].first().min())))
      #             print("Median duration = {} min".format(round(grouped["durationMin"].first().median())))
      #             print("Mean duration   = {} min".format(round(grouped["durationMin"].first().mean())))
      #             print("Max duration    = {} min".format(round(grouped["durationMin"].first().max())))
      #             tp         = grouped["tormasvrWarned"].all().sum()
      #             tppartial  = grouped["tormasvrWarned"].any().sum()
      #             tpfirstrep = firstEvents["tormasvrWarned"].sum()
      #             tprepmin   = temprep["tormasvrWarned"].sum()
      #             print("{} POD:  {}/{} = {}%".format(typ.capitalize(), tp, numReports, round(100*tp/numReports, 2)))
      #             print("{} POD counting partially warned:  {}/{} = {}%".format(typ.capitalize(), tppartial, numReports, round(100*tppartial/numReports, 2)))
      #             print("First {} POD:  {}/{} = {}%".format(typ, tpfirstrep, len(firstEvents), round(100*tpfirstrep/len(firstEvents), 2)))
      #             print("{} minutes POD:  {}/{} = {}%".format(typ.capitalize(), tprepmin, len(temprep), round(100*tprepmin/len(temprep), 2)))
      #             print("\n---------------\n")
      #    else:
      #       outname = "{}/yearlyPerformanceTornadoes.csv".format(outputFolder)
      #       wcols = [c for c in rep.columns if "warning" in c.lower()]
      #       for c in wcols:
      #          rep[c] = rep[c].fillna("").astype("string").str.split(";;").apply(
      #             lambda lst: [(np.nan if (x is None or x.strip() == "" or x.strip() == "-99900") else x.strip()) for x in lst])
      #       rep["tornadoWarned"] = [1 if "TO" in w else 0 for w in rep["warningType"]]
      #       rep["severeWarned"]  = [1 if "SV" in w else 0 for w in rep["warningType"]]
      #       rep["torpossibleWarned"]  = [1 if ("POSSIBLE" in w and s == 1) else 0 for w, s in zip(rep["warningTornadoTag"], rep["severeWarned"])]
      #       rep["marineWarned"]  = [1 if "MA" in w else 0 for w in rep["warningType"]]
      #       rep["wspoutWarned"]  = [1 if (("POSSIBLE" in w or "OBSERVED" in w) and s == 1) else 0 for w, s in zip(rep["warningTornadoTag"], rep["marineWarned"])]
      #       rep["tormaWarned"]   = rep["tornadoWarned"] | rep["wspoutWarned"]
      #       rep["tormapoWarned"] = rep["tornadoWarned"] | rep["wspoutWarned"] | rep["torpossibleWarned"]
      #       rep["convectiveDay"] = (pd.to_datetime(rep["unixTime"], unit="s", utc=True).sub(pd.Timedelta(hours=12)).dt.date)
      #       torwarns = warn[warn["warnUCT"] == "TOR"]
      #       torposswarns  = warn[(warn["warnUCT"] == "SVR") & (warn["TORNADOTAG"] == "POSSIBLE")]
      #       smwtorwarns  = warn[(warn["warnUCT"] == "SMW") & (~warn["TORNADOTAG"].isna())]
      #       row["numTorWarnings"] = len(torwarns)
      #       row["numSvrTorPosWarnings"] = len(torposswarns)
      #       row["numSmwTorWarnings"] = len(smwtorwarns)
      #       row["fpTor"]    = len(torwarns[torwarns["tornado"] == 0])
      #       row["fpSmw"]    = len(smwtorwarns[smwtorwarns["tornado"] == 0])
      #       row["fpTorPossible"] = len(torposswarns[torposswarns["tornado"] == 0])
      #       row["verifTor"]    = len(torwarns[torwarns["tornado"] == 1])
      #       row["verifSmw"]    = len(smwtorwarns[smwtorwarns["tornado"] == 1])
      #       row["verifTorPossible"] = len(torposswarns[torposswarns["tornado"] == 1])
      #       print("Number of tornado warnings = {}".format(row["numTorWarnings"]))
      #       print("Number of severe thunderstorm warnings with tornado possible = {}".format(row["numSvrTorPosWarnings"]))
      #       print("Number of special marine warnings with waterspout tags = {}".format(row["numSmwTorWarnings"]))
      #       typ = "tornado"
      #       temprep = rep[rep["severeType"] == "Tornado"].copy()
      #       firstEvents = temprep.groupby("convectiveDay").first()
      #       repid = "oneTorID"
      #       numReports  = temprep[repid].nunique()
      #       print("\n---------------\n")
      #       print("___{}___".format(typ.capitalize()))
      #       print("Number of {} reports = {}".format(typ, numReports))
      #       row["num{}Reports".format(typ)] = numReports
      #       tordata = {}
      #       tordata["tors+spouts"] = temprep
      #       tordata["tors"] = temprep[temprep["spout"] == 0].copy()
      #       tordata["spouts"] = temprep[temprep["spout"] == 1].copy()
      #       row["numNonSpoutReports"] = tordata["tors"][repid].nunique()
      #       row["numSpoutReports"]    = tordata["spouts"][repid].nunique()
      #       datatype = list(tordata.keys())
      #       for t in datatype:
      #          data = tordata[t]
      #          numData = data[repid].nunique()
      #          print("{} stats ({}):".format(t, numData))
      #          firstEvents = data.groupby("convectiveDay").first()
      #          grouped = data.groupby(repid)
      #          killerTornadoes = data[(data["deathsDirect"] > 0) | (data["deathsIndirect"] > 0)].groupby(repid)
      #          row["numKiller_{}".format(t)] = len(killerTornadoes.first())
      #          print("Min duration    = {} min".format(round(grouped["totalDurationMin"].first().min())))
      #          print("Median duration = {} min".format(round(grouped["totalDurationMin"].first().median())))
      #          print("Mean duration   = {} min".format(round(grouped["totalDurationMin"].first().mean())))
      #          print("Max duration    = {} min".format(round(grouped["totalDurationMin"].first().max())))
      #          cats = {"{}".format(t): grouped["tormaWarned"], "{}TorPossible".format(t) : grouped["tormapoWarned"],
      #                  "{}Killer".format(t): killerTornadoes["tormaWarned"], "{}KillerTorPossible".format(t) : killerTornadoes["tormapoWarned"]}
      #          for n, c in cats.items():
      #             row["tp_{}".format(n)]        = c.all().sum()
      #             row["fn_{}".format(n)]        = len(c.first()) - row["tp_{}".format(n)]
      #             row["tppartial_{}".format(n)] = c.any().sum()
      #             row["fnpartial_{}".format(n)] = len(c.first()) - row["tppartial_{}".format(n)]
      #          cats = {"{}First".format(t): firstEvents, "{}Minutes".format(t): data}
      #          for n, c in cats.items():
      #             row["tp_{}".format(n)] = c["tormaWarned"].sum()
      #             row["fn_{}".format(n)] = len(c) - row["tp_{}".format(n)]
      #             row["tpTorPossible_{}".format(n)] = c["tormapoWarned"].sum()
      #             row["fnTorPossible_{}".format(n)] = len(c) - row["tp_{}".format(n)]
      #          print("Tornado POD:  {}/{} = {}%".format(row["tp_{}".format(t)], numData, round(100*row["tp_{}".format(t)]/numData, 2)))
      #          print("Tornado POD with tor possible:  {}/{} = {}%".format(row["tp_{}TorPossible".format(t)], numData, round(100*row["tp_{}TorPossible".format(t)]/numData, 2)))
      #          print("Tornado POD counting partially warned:  {}/{} = {}%".format(row["tppartial_{}".format(t)], numData, round(100*row["tppartial_{}".format(t)]/numData, 2)))
      #          print("Tornado POD with tor possible counting partially warned:  {}/{} = {}%".format(row["tppartial_{}TorPossible".format(t)], numData, round(100*row["tppartial_{}TorPossible".format(t)]/numData, 2)))
      #          print("First tornado POD:  {}/{} = {}%".format(row["tp_{}First".format(t)], len(firstEvents), round(100*row["tp_{}First".format(t)]/len(firstEvents), 2)))
      #          print("First tornado POD with tor possible:  {}/{} = {}%".format(row["tpTorPossible_{}First".format(t)], len(firstEvents), round(100*row["tpTorPossible_{}First".format(t)]/len(firstEvents), 2)))
      #          print("Tornado minutes POD:  {}/{} = {}%".format(row["tp_{}Minutes".format(t)], len(data), round(100*row["tpTorPossible_{}Minutes".format(t)]/len(data), 2)))
      #          print("Tornado minutes POD with tor possible:  {}/{} = {}%".format(row["tpTorPossible_{}Minutes".format(t)], len(data), round(100*row["tpTorPossible_{}Minutes".format(t)]/len(data), 2)))
      #          # confusion = {"Tornado (with spouts)" : [row["tp_{}".format(n)], row["tp_{}".format(n)], row["fpTor"], row["tnTor"]]}
      #          # for iRep, con in confusion.items():
      #          #    performanceMetrics = calculatePerformanceMetrics(con[0], con[1], con[2], con[3]) # tp, fn, fp, tn
      #          #    print("{}:\n".format(iRep))
      #          #    print("POD:",      performanceMetrics["pod"],      flush=True)
      #          #    print("FAR:",      performanceMetrics["far"],      flush=True)
      #          #    print("CSI:",      performanceMetrics["csi"],      flush=True)
      #          #    print("Bias:",     performanceMetrics["bias"],     flush=True)
      #          #    if con[3] != -1:
      #          #       print("POFD:",     performanceMetrics["pofd"],     flush=True)
      #          #       print("Accuracy:", performanceMetrics["accuracy"], flush=True)
      #          #       print("HSS:",      performanceMetrics["hss"],      flush=True)
      #          #       print("PSS:",      performanceMetrics["pss"],      flush=True)
      #          #    print("\n---------------\n")
      #          print("\n---------------\n")
      if dfo.empty:
         dfo = pd.DataFrame([row])
      else:
         dfo.loc[len(dfo)] = row
   if iRep in dats.keys():
      dat = dats[iRep]
   # if iRep in mds.keys():
   #    md = mds[iRep]
   # if iRep in watches.keys():
   #    wtch = watches[iRep]
   # if iRep in outlooks.keys():
   #    otlk = outlooks[iRep]
   print("Writing file: {}".format(outname))
   dfo.to_csv("{}".format(outname), index = False, na_rep=-99900)

   # units = {"AzShear" : " (·10$^{-3}$ s$^{-1}$)", "DivShear" : " (·10$^{-3}$ s$^{-1}$)", "$V_R$ Gradient" : " (·10$^{-3}$ s$^{-1}$)", "$V_R$ MedianFiltered" : " (m s$^{-1}$)",
   #          "$\sigma_V$ MedianFiltered" : " (·10$^{-3}$ m s$^{-1}$)", "$\sigma_V$ Gradient" : " (·10$^{-3}$ s$^{-1}$)",
   #          "$Z_H$ MedianFiltered" : " (dBZ)",     "$Z_H$ Gradient" : " (dBZ km$^{-1}$)",
   #          "$Z_{DR}$ MedianFiltered" : " (dB)",   "$Z_{DR}$ Gradient" : " (dB km$^{-1}$)",
   #          "$\Phi_{DP}$ MedianFiltered" : " (°)", "$\Phi_{DP}$ Gradient" : " (° km$^{-1}$)",
   #          "$\\rho_{HV}$ MedianFiltered" : "", "$\\rho_{HV}$ Gradient" : " (km$^{-1}$)",
   #          "$V_{ROT}$" : " (kts)", "$V_{ROT}$ Distance" : " (m)"}
   # replDict = {'_' : ' ',
   #             'Zdr': '$Z_{DR}$',
   #             'SpectrumWidth': '$\sigma_V$',
   #             'PhiDP': '$\Phi_{DP}$',
   #             'Velocity': '$V_R$',
   #             'Reflectivity': '$Z_H$',
   #             'RhoHV': '$\\rho_{HV}$',
   #             'V rotDistance': '$V_{ROT}$ Distance',
   #             'V rot': '$V_{ROT}$'}

   # if subset:
   #    col, val = subset.split(',')
   #    data = data[data[col].astype('string') == val]

   # for k, r in replDict.items():
   #    data.columns = data.columns.str.replace(k, r, regex=False)

   # if variable[0] == "all":
   #    warnucts = ["AzShear", "DivShear", "$\Phi_{DP}$", "$Z_H$", "$\\rho_{HV}$", "$\sigma_V$", "$V_R$", "$V_{ROT}$", "$Z_{DR}$"]
      
   #    vars = [col for col in data.columns for var in warnucts if col.startswith(var)]
   #    unitvars = {v : re.sub(r' (min|max|mean|median|std|[0-9]+(th|st|nd|rd) percentile)$', '', v).replace(" Ran"," ").replace(" Az", " ") for v in vars}
   #    data["$V_{ROT}$"] = data["$V_{ROT}$"] * 1.94384
   #    grad = [v for v in vars if "Shear" in v or "Gradient" in v]
   #    data[grad] = data[grad] * 1000
   # else:
   #    variable = [v.replace('_', ' ') for v in variable]
   #    vars = variable
   #    for k, r in replDict.items():
   #       vars = [v.replace(k, r) for v in vars]
   #    grad = [v for v in vars if "Shear" in v or "Gradient" in v]
   #    unitvars = {v : re.sub(r' (min|max|mean|median|std|[0-9]+(th|st|nd|rd) percentile)$', '', v).replace(" Ran"," ").replace(" Az", " ") for v in vars}
   #    if len(grad) > 0:
   #       data[grad] = data[grad] * 1000
   #    if "$V_{ROT}$" in variable:
   #       data["$V_{ROT}$"] = data["$V_{ROT}$"] * 1.94384
         
   
   # setdpi = 96
   # fp = FontProperties(fname='/Users/thea.sandmael/Library/Fonts/Montserrat-Regular.ttf')

   # plt.rcParams['text.usetex'] = False  # MathText (default)
   # plt.rcParams.update({
   #  'font.family': 'Montserrat',
   #  'mathtext.fontset': 'custom',
   #  'mathtext.rm': 'Montserrat',
   #  'mathtext.it': 'Montserrat:italic',
   #  'mathtext.bf': 'Montserrat:bold',})
   # plt.rcParams['font.weight'] = "regular"
   # plt.rcParams['font.size'] = 20
   # plt.rcParams['axes.edgecolor'] = '#595959'       # axes spines
   # plt.rcParams['axes.labelcolor'] = '#595959'      # axis labels
   # plt.rcParams['xtick.color'] = '#595959'          # tick lines on x-axis
   # plt.rcParams['ytick.color'] = '#595959'          # tick lines on y-axis
   # plt.rcParams['xtick.labelcolor'] = '#595959'     # tick labels on x-axis
   # plt.rcParams['ytick.labelcolor'] = '#595959'     # tick labels on y-axis
   # plt.rcParams['axes.titlecolor'] = '#595959'      # title text color
   # plt.rcParams['text.color'] = '#595959'            # default text color

   # # AzShear
   # #values = list(np.arange(1, 25 + 1, 1))
   # # Vrot
   # values = list(np.arange(30, 70 + 1, 5))
   
   # #performanceMetrics = calculate_performanceMetrics(data, variable, plotType, values)
   # #
   # #print("POD:", performanceMetrics[0], flush=True)
   # #print("FAR:", performanceMetrics[1], flush=True)
   # #print("POFD:", performanceMetrics[2], flush=True)
   # #print("CSI:", performanceMetrics[3], flush=True)
   # #print("Bias:", performanceMetrics[4], flush=True)
   # #print("Accuracy:", performanceMetrics[5], flush=True)
   # #print("HSS:", performanceMetrics[6], flush=True)
   # #print("PSS:", performanceMetrics[7], flush=True)
   # #print()
   
   # con = calculateContingencyTables(data, vars[0], plotType, values)
   # print(con)
   # xlabel = "Success Ratio (1-FAR)"
   # ylabel = "Probability of Detection"
   # ticks = np.arange(0, 1.1, 0.1)
   # setdpi = 96
   # dpi = 700
   # csiCmap = ["#FAFDFF","#EDF6FA","#DFEFF6","#D1E8F2","#C2E1EE","#B4DAEB","#A6D2E7","#98CBE3","#89C4DF","#7BBDDB"]
   # csiLabel = "Critical Success Index"
   # title = re.sub(r'(\$|\_\{|\{|\}|\\)', '', vars[0]).replace('/',"(div)").title() + "(·10$^{{-3}}$ s$^{{-1}}$)" + " Performance Diagram"
   # plt.figure(figsize=(2000/setdpi, 1500/setdpi))
   # grid_ticks = np.arange(0, 1.01, 0.01)
   # srG, podG = np.meshgrid(grid_ticks, grid_ticks)
   # bias = podG / srG
   # csi = 1.0 / (1.0 / srG + 1.0 / podG - 1.0)
   # csiContour = plt.contourf(srG, podG, csi, np.arange(0.0, 1.1, 0.1), extend="max", colors=csiCmap, fontproperties=fp)
   # biasContour = plt.contour(srG, podG, bias, [0.5, 1, 1.5, 2, 4], colors="#595959", alpha=0.4,linestyles="dashed", linewidth=0.2, fontproperties=fp)
   # biasContour.set_linestyle((0, (10, 20)))
   # plt.clabel(biasContour, fmt="%1.1f", manual=[(0.2, 0.9), (0.4, 0.9), (0.6, 0.9), (0.7, 0.7)])
   # for iRep, v in enumerate(values):
   #    plt.plot(1 - con["far"][iRep], con["pod"][iRep], marker="D", color="#E391A7")
   #    plt.text(1 - con["far"][iRep], con["pod"][iRep]+0.013, "{}".format(v), ha = "left", va = "bottom", fontproperties=fp, fontsize=20)
      
   # cbar = plt.colorbar(csiContour)
   # cbar.set_label(csiLabel, fontproperties=fp, fontsize=20)
   # plt.xlabel(xlabel, fontproperties=fp, fontsize=20)
   # plt.ylabel(ylabel, fontproperties=fp, fontsize=20)
   # plt.xticks(ticks)
   # plt.yticks(ticks)
   # plt.title(title, fontproperties=fp, fontsize=20, fontweight="bold")
   # plt.text(0.48,0.5,"Frequency Bias",fontdict=dict(fontsize=16, rotation=45))
   # if ',' in figType:
   #    names = [outputFolder + '/' + vars[0] + '_' + plotType + "_performanceDiagram." + x for x in figType.split(',')]
   # else:
   #    names = [outputFolder + '/' + vars[0] + '_' + plotType + "_performanceDiagram." + figType]
   # for n in names:
   #    plt.savefig(n, bbox_inches='tight', pad_inches=0.2, dpi=dpi, transparent=True)
      
   # plt.close()
   return 0

def directionAnalysis(rep, year):
   # Filter tornadoes with positive path length
   repNonZero = rep[(rep["tornadoLengthLinear"] > 0) & (rep["tornado"] == 1)].copy()
   numZero = len(rep[rep["tornado"] == 1]) - len(repNonZero)
   bearingsRad = repNonZero["tornadoDirectionLinear"].values

   # Binning
   numBins = 32
   bins = np.linspace(0, 2*np.pi, numBins+1)
   width = (2*np.pi)/numBins
   compassLabels = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']

   # Prepare groups and colors
   repNonZero["maxMagnitudeAcrossSeg"] = repNonZero["maxMagnitudeAcrossSeg"].fillna(-1).astype("int")
   groups = sorted(repNonZero["maxMagnitudeAcrossSeg"].unique())
   groups = ["U" if g == -1 else g for g in groups]  # replace -1 with "U"
   colors = ["#DADADA", "#FAEDF1","#F4D6DF","#EEBFCC","#E7A9BA","#E192A7","#DB7B95"]

   # Count stacked bars per group
   stackedCounts = np.zeros((len(groups), numBins))
   for iGroup, group in enumerate(groups):
      mask = repNonZero["maxMagnitudeAcrossSeg"] == group
      groupBearings = bearingsRad[mask]
      stackedCounts[iGroup], _ = np.histogram(groupBearings, bins=bins)

   # Create single polar axes
   fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))

   bottom = np.zeros(numBins)
   for iGroup, group in enumerate(groups):
      hatchPattern = '//' if str(group).isdigit() and int(group) >= 2 else None
      ax.bar(
         bins[:-1],
         stackedCounts[iGroup],
         width=width,
         bottom=bottom,
         color=colors[iGroup],
         edgecolor='#595959',
         linewidth=0,
         alpha=0.85,
         label=str(group),
         hatch=hatchPattern
      )
      bottom += stackedCounts[iGroup]

   # Outline for total height
   totalHeight = stackedCounts.sum(axis=0)
   ax.bar(
      bins[:-1],
      totalHeight,
      width=width,
      bottom=0,
      fill=False,
      edgecolor='#595959',
      linewidth=0.4
   )

   # Polar plot formatting
   ax.set_theta_zero_location('N')
   ax.set_theta_direction(-1)
   ax.set_axisbelow(True)
   ax.set_title("Directions by (E)F-Scale ({} tornadoes)".format(len(repNonZero)))
   ax.set_xticks(np.radians(np.arange(0, 360, 45)))
   ax.set_xticklabels(compassLabels)
   ax.set_rlabel_position(235)

   # Legend
   ax.legend(title="Rating", bbox_to_anchor=(0.5, -0.07), loc='upper center', ncol=len(groups))

   # Set uniform radial limit
   rMax = stackedCounts.sum(axis=0).max() * 1.05
   ax.set_ylim(0, rMax)

   # Bottom-centered text for zero-length tornadoes
   fig.text(
      0.5, 0.09,
      f"Number of tornadoes recorded as points = {numZero}",
      ha='center',
      va='center',
      fontsize=10,
      color='#595959'
   )

   plt.tight_layout()
   plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_TornadoPathDirection.pdf".format(year), bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "pdf")

def extractReportTypes(rep):
   typreps = {}
   for typ in ["tornado", "hail", "wind"]:
      name = "allTornado" if typ == "tornado" else typ
      data = rep[rep["severeType"] == typ.capitalize()].copy()
      if not data.empty:
         typreps[name] = data
         typreps["first" + name[0].upper() + name[1:]] = typreps[name].groupby("convectiveDay").first()
         if typ == "tornado":
            typreps[typ]          = typreps[name][typreps[name]["spout"] == 0].copy()
            typreps["spout"]      = typreps[name][typreps[name]["spout"] == 1].copy()
            typreps["waterspout"] = typreps["spout"][typreps["spout"]["type"].str.lower().str.contains("water", na=False)]
            typreps["landspout"]  = typreps["spout"][typreps["spout"]["type"].str.lower().str.contains("land", na=False)]
            typreps["first" + typ.capitalize()] = typreps[typ].groupby("convectiveDay").first()
   return typreps

# -------------------------------
# Matching function
# -------------------------------
def matchTornado(row, otherDf, maxTimeDiff = 3600, maxDistanceKm = 10):
   candidates = otherDf[abs(otherDf['unixTime'] - row['unixTime']) <= maxTimeDiff]
   if candidates.empty:
      return pd.Series([np.nan]*len(otherDf.columns), index=otherDf.columns)

   candidates = candidates.copy()
   candidates['distanceKm'] = candidates.apply(
      lambda x: haversine(row['latitude'], row['longitude'], x['latitude'], x['longitude']),
      axis=1
   )

   candidates = candidates[candidates['distanceKm'] <= maxDistanceKm]
   if candidates.empty:
      return pd.Series([np.nan]*len(otherDf.columns), index=otherDf.columns)

   return candidates.loc[candidates['distanceKm'].idxmin()]

# -------------------------------
# Comparison + plotting function
# -------------------------------
def compareTornadoReports(tornado1, tornado2, row, plotting = False, prefix = "", title = "NCEI & SPC Tornado Report Comparison"):
   matches = tornado1.apply(lambda row: matchTornado(row, tornado2), axis=1)
   matches = matches.add_prefix('match_')

   matchedDf = pd.concat([tornado1, matches], axis=1)

   # Compute differences for matched reports
   matchedDf['timeDiffSec'] = abs(matchedDf['unixTime'] - matchedDf['match_unixTime'])
   matchedDf['distanceDiffKm'] = matchedDf.apply(
      lambda row: haversine(row['latitude'], row['longitude'], row['match_latitude'], row['match_longitude'])
                  if pd.notnull(row['match_latitude']) else np.nan,
      axis=1
   )
   matchedDf['timeDiffMin'] = matchedDf['timeDiffSec'] / 60
   matchedDf["timeBiasMin"] = (matchedDf["match_unixTime"]  - matchedDf["unixTime"]) / 60
   matchedDf["latBias"]     = matchedDf["match_latitude"]  - matchedDf["latitude"]
   matchedDf["lonBias"]     = matchedDf["match_longitude"] - matchedDf["longitude"]

   # Calculate exact matches (<1 km & <5 min)
   distanceThreshKm = 1.0
   timeThreshSec = 300
   exactMatches = matchedDf[
      (matchedDf['distanceDiffKm'] <= distanceThreshKm) &
      (matchedDf['timeDiffSec'] <= timeThreshSec)
   ]
   # print(exactMatches)
   # print(matchedDf)
   numExactMatches = len(exactMatches)
   nummatchedDf = len(matchedDf.dropna(subset=['timeDiffMin','distanceDiffKm']))
   row["numTornadoMatch1hr10km{}".format(prefix)] = nummatchedDf
   row["numTornadoMatch5min1km{}".format(prefix)] = numExactMatches
   print(f"Number of matches: {nummatchedDf}")
   print(f"Number of exact matches (<=1 km & <=5 min): {numExactMatches}")
   print(f"Number of NCEI tornadoes: {len(tornado1)}")
   print(f"Number of SPC tornadoes: {len(tornado2)}")

   print(list(matchedDf.columns))
   matchedDf["issuedTimeDiff"] = (matchedDf["match_issuedUnix"] - matchedDf["unixTime"]) / 60

   if plotting:
      # -------------------------------
      # Set up figure with 2x2 subplots
      # -------------------------------
      fig, axs = plt.subplots(2, 2, figsize=(14,10))
      fig.suptitle(title)
      axs[0,0].set_xlim(0, 60)
      axs[0,1].set_xlim(0, 10)
      axs[1,0].set_xlim(-0.5, 60.5)
      axs[1,0].set_ylim(-0.5, 10.5)

      # 1️⃣ Histogram of time differences
      counts, bins, patches = axs[0,0].hist(matchedDf['timeDiffMin'].dropna(), bins=12, color='#E391A7', alpha=0.7)
      for count, patch in zip(counts, patches):
         axs[0,0].text(patch.get_x() + patch.get_width()/2, count, int(count),
                        ha='center', va='bottom', fontsize=8)
      axs[0,0].set_xlabel("Time Difference (minutes)")
      axs[0,0].set_ylabel("Number of Matches")
      axs[0,0].set_title(f"Distribution of Time Differences (n = {len(matchedDf['timeDiffMin'].dropna())})")

      # 2️⃣ Histogram of distance differences
      counts, bins, patches = axs[0,1].hist(matchedDf['distanceDiffKm'].dropna(), bins=10, color='#91C9E3', alpha=0.7)
      for count, patch in zip(counts, patches):
         axs[0,1].text(patch.get_x() + patch.get_width()/2, count, int(count),
                        ha='center', va='bottom', fontsize=8)
      axs[0,1].set_xlabel("Distance Difference (km)")
      axs[0,1].set_ylabel("Number of Matches")
      axs[0,1].set_title(f"Distribution of Distance Differences (n = {len(matchedDf['distanceDiffKm'].dropna())})")

      # 3️⃣ Scatter plot: time vs distance differences
      sns.scatterplot(
         data=matchedDf.dropna(subset=['timeDiffMin','distanceDiffKm']),
         x='timeDiffMin',
         y='distanceDiffKm',
         ax=axs[1,0],
         alpha=0.6,
         color="#A891E3"
      )
      axs[1,0].set_xlabel("Time Difference (minutes)")
      axs[1,0].set_ylabel("Distance Difference (km)")
      axs[1,0].set_title(f"Time vs Distance Differences (n = {len(matchedDf.dropna(subset=['timeDiffMin','distanceDiffKm']))})")
      def count_outside(df):
         return len(df[~(df["latitude"].between(25, 49.5) & df["longitude"].between(-125, -67))])
      n1_out = count_outside(tornado1)
      # n2_out = count_outside(tornado2)
      # n_exact_out = count_outside(exactMatches)

      # --- Your original plotting code unchanged ---
      axs[1,1].scatter(tornado1['longitude'], tornado1['latitude'], c="#7BBDDB",
                     marker="^", label=f'NCEI (n={len(tornado1)})', alpha=0.5, s=4)

      axs[1,1].scatter(tornado2['longitude'], tornado2['latitude'], c="#DB7B95",
                     marker="v", label=f'SPC (n={len(tornado2)})', alpha=0.5, s=4)

      axs[1,1].scatter(exactMatches['longitude'], exactMatches['latitude'],
                     c="#967BDB", label=f'Exact Matches (n={len(exactMatches)})',
                     alpha=0.8, s=5)

      # --- Set the CONUS map bounds ---
      axs[1,1].set_xlim(-125, -66)
      axs[1,1].set_ylim(25, 50)

      # Title with number of points off-map
      axs[1,1].set_title(f"CONUS Tornado Locations (NCEI off-map: {n1_out})")

      axs[1,1].set_xlabel("Longitude (°)")
      axs[1,1].set_ylabel("Latitude (°)")
      axs[1,1].legend()
      plt.tight_layout()
      # plt.show()
      plt.savefig("Pictures/NWSclimo/{}_{}ReportDifferences.pdf".format(matchedDf["year"].values[0], prefix), bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "pdf")

      biasDf = matchedDf[["timeBiasMin", "latBias", "lonBias"]]

      # Melt into long format for seaborn
      biasLong = biasDf.reset_index().melt(
         value_vars=["timeBiasMin", "latBias", "lonBias"],
         var_name="biasType",
         value_name="value"
      )

      # Split the datasets for the two axes
      timeData = biasLong[biasLong["biasType"] == "timeBiasMin"]
      degData  = biasLong[biasLong["biasType"].isin(["latBias", "lonBias"])]

      # --- Plot ---
      fig, ax1 = plt.subplots(figsize=(10, 6))
      
      ax1.set_axisbelow(True)
      ax1.set_xticks(np.arange(3))
      ax1.set_xlabel("Bias Type")
      ax1.set_xticklabels(["Time Bias (min)", "Latitude Bias (°)", "Longitude Bias (°)"])

      # Left y-axis → time bias violin
      sns.violinplot(
         data=timeData,
         x="biasType",
         y="value",
         ax=ax1,
         color='#E391A7',
         linewidth=0.8, bw_method=0.2, cut=0, alpha=1, saturation=1
      )
      ax1.set_ylabel("Time Bias (min)", color = '#595959')
      
      # Draw all gridlines *behind* violins
      ax1.set_axisbelow(True)

      # 1) Gray zero-line
      ax1.axhline(0, color="#595959", linewidth=0.8, linestyle="--", zorder=0, alpha=0.4)

      # 2) Colored major gridlines for time axis (ax1)
      ax1.grid(
         True,
         which="major",
         axis="y",
         linestyle="--",
         linewidth=0.8,
         color="#E391A7",   # time axis color
         alpha=0.3
      )
      ax1.tick_params(axis="y", labelcolor="#9C6271")

      # Right y-axis → degree bias violin
      ax2 = ax1.twinx()
      ax2.set_axisbelow(True)

      sns.violinplot(
         data=degData,
         x="biasType",
         y="value",
         ax=ax2,
         color='#91C9E3',
         linewidth=0.8, bw_method=0.2, cut=0, alpha=1, saturation=1
      )
      ax2.set_ylabel("Location Bias (°)", color = '#595959')
      ax2.tick_params(axis="y", labelcolor="#638A9C")
      ax2.grid(
         True,
         which="major",
         axis="y",
         linestyle="--",
         linewidth=0.8,
         color="#91C9E3",   # time axis color
         alpha=0.3
      )

      tmax = biasDf["timeBiasMin"].abs().max()
      dmax = biasDf[["latBias", "lonBias"]].abs().max().max()

      ax1.set_ylim(-tmax, tmax)
      ax2.set_ylim(-dmax, dmax)

      plt.title("Bias Comparison: Time and Location (SPC - NCEI)")
      plt.tight_layout()
      plt.savefig("Pictures/NWSclimo/{}_{}Bias.pdf".format(matchedDf["year"].values[0], prefix), bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "pdf")
      plt.close()

      known = matchedDf.loc[matchedDf["issuedTimeDiff"].notna(), "issuedTimeDiff"]
      unknownCount = matchedDf["issuedTimeDiff"].isna().sum()
      totalCount = len(matchedDf)

      # Fine resolution: 1–10 minutes
      smallBins = np.arange(1, 11, 1)

      # Log bins above 10 minutes
      maxVal = known.max()
      largeBins = np.logspace(np.log10(10), np.log10(maxVal), 30)

      bins = np.unique(np.concatenate([smallBins, largeBins]))

      plt.figure(figsize=(9, 4))
      # Primary axis: histogram
      ax_hist = plt.gca()
      sns.histplot(known, kde=False, color="#E391A7", ax=ax_hist)
      ax_hist.set_ylabel("Count")
      ax_hist.set_xscale("log")

      # Secondary axis: ECDF
      ax_ecdf = ax_hist.twinx()  # shares x-axis
      sns.ecdfplot(known, color="#DB7B95", linewidth=2, ax=ax_ecdf)
      ax_ecdf.set_ylabel("Cumulative fraction")
      ax_ecdf.set_ylim(0, 1)  # fraction from 0 to 1

      plt.xscale("log")
      plt.ylabel("Count")
      plt.title("Tornado reporting delays")

      def time_formatter(x, pos):
         if x < 60:
            return f"{int(x)} min"
         elif x < 1440:
            return f"{x/60:.0f} h"
         else:
            return f"{x/1440:.0f} d"

      ax = plt.gca()
      ax.xaxis.set_major_formatter(FuncFormatter(time_formatter))
      ax.set_xticks([1, 5, 10, 30, 60, 120, 360, 720, 1440, 7200])

      plt.xlabel("Reporting delay")
      plt.text(0.98, 0.05,
               f"Unknown (post-event reports): {unknownCount} "
               f"({unknownCount/totalCount:.1%})",
               ha="right", va="top",
               transform=ax.transAxes,
               fontsize=10,
               bbox=dict(facecolor="white", alpha=0.7, edgecolor="none"))
      plt.tight_layout()
      plt.savefig("Pictures/NWSclimo/{}_{}ReportIssuanceTiming.pdf".format(matchedDf["year"].values[0], prefix),
                  bbox_inches="tight",
                  pad_inches=0.2,
                  dpi=700,
                  transparent=True,
                  format="pdf")

      plt.show()
      plt.close()
   return row

def haversine(lat1, lon1, lat2, lon2, direction = False):
   """
   Calculate the great-circle distance between two points on Earth (km),
   optionally calculating the initial bearing (direction in degrees).
   
   Parameters:
       lat1, lon1: Latitude and longitude of point 1
       lat2, lon2: Latitude and longitude of point 2
       calculate_bearing: If True, also compute initial bearing (default False)
   
   Returns:
       If calculate_bearing is True: (distance_km, bearing_degrees)
       If calculate_bearing is False: distance_km
   """
   # Convert to radians
   phi1 = np.radians(lat1)
   phi2 = np.radians(lat2)
   dphi = np.radians(lat2 - lat1)
   dlambda = np.radians(lon2 - lon1)
   
   # Haversine distance
   R = 6371  # Earth radius in km
   a = np.sin(dphi / 2.0)**2 + np.cos(phi1) * np.cos(phi2) * np.sin(dlambda / 2.0)**2
   c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
   distance = R * c
   
   if direction:
      y = np.sin(dlambda) * np.cos(phi2)
      x = np.cos(phi1) * np.sin(phi2) - np.sin(phi1) * np.cos(phi2) * np.cos(dlambda)
      bearingRad = np.arctan2(y, x)
      bearingRad = bearingRad % (2 * np.pi)  # normalize to 0–2*pi
      return distance, bearingRad
    
   return distance

def calculatePerformanceMetrics(tp, fn, fp, tn = -1):
   if tn != -1:
      pofd = fp/(fp+tn)
      accuracy = (tp+tn)/(tp+fp+fn+tn)
      hss = 2*((tp*tn)-(fp*fn))/(((tp+fn)*(fn+tn))+((tp+fp)*(fp+tn)))
      pss = ((tp*tn)-(fp*fn))/((tp+fn)*(fp+tn))
   else:
      pofd     = np.nan
      accuracy = np.nan
      hss      = np.nan
      pss      = np.nan
   pod = tp/(tp+fn)
   far = fp/(tp+fp)
   csi = tp/(tp+fn+fp)
   bias = (tp+fp)/(tp+fn)
   
   return {"pod" : pod, "far" : far, "pofd" : pofd, "csi" : csi,
           "bias" : bias, "accuracy" : accuracy, "hss" : hss, "pss" : pss}

def DATanalysis(df, row, typ):
   points  = df[df["DATpoint"] > 0]
   paths   = df[df["DATpath"] > 0]
   polys   = df[df["DATpoly"] > 0]
   row["{}esWithDATPoints".format(typ)] = points["oneTorID"].nunique()
   row["{}esWithDATPaths".format(typ)]  =  paths["oneTorID"].nunique()
   row["{}esDATPolygons".format(typ)] =  polys["oneTorID"].nunique()
   if not points.empty:
      numPoints = points.groupby(["oneTorID"])["DATpoint"].sum()
      row["{}DATpointsMean".format(typ)]   = int(round(numPoints.mean(),   0))
      row["{}DATpointsMedian".format(typ)] = int(round(numPoints.median(), 0))
      row["{}DATpointsMax".format(typ)]    = int(round(numPoints.max(),    0))
   return row

def pathLength(path):
   d = 0
   for i in range(1, len(path)):
      d += haversine(path[i-1,1], path[i-1,0], path[i,1], path[i,0])
   return d

def tortuosity(path):
   if len(path) < 2:
      return np.nan
   actualLength = pathLength(path)
   straightLength = haversine(path[0,1], path[0,0], path[-1,1], path[-1,0])
   if straightLength == 0:
      return np.nan
   return actualLength / straightLength

def pathToXY(path):
   x = haversine(path[0,1], path[0,0], path[:,1], path[0,0])
   y = haversine(path[0,1], path[0,0], path[0,1], path[:,0])
   return np.vstack([x, y]).T

def resamplePath(path, n_points=100):
   dists = np.cumsum(np.r_[0, np.linalg.norm(np.diff(path, axis=0), axis=1)])
   fx = interp1d(dists, path[:,0], kind='linear')
   fy = interp1d(dists, path[:,1], kind='linear')
   dNew = np.linspace(0, dists[-1], n_points)
   return np.vstack([fx(dNew), fy(dNew)]).T

def frechetDistance(path1, path2):
   p1 = pathToXY(path1)
   p2 = pathToXY(path2)
   p1r = resamplePath(p1)
   p2r = resamplePath(p2)
   return frdist(p1r.tolist(), p2r.tolist())

# def remove_near_ends(centroids, begin, end, frac=0.05, min_km=0.05):
   total_len=haversine(begin[1],begin[0],end[1],end[0])
   min_dist_km=max(frac*total_len,min_km)
   d_begin=haversine(centroids[:,1],centroids[:,0],begin[1],begin[0])
   d_end=haversine(centroids[:,1],centroids[:,0],end[1],end[0])
   mask=(d_begin>min_dist_km)&(d_end>min_dist_km)
   return centroids[mask]

# def smooth_path(path, angle_threshold=100, alpha=0.5, iterations=1):
   path_smoothed = path.copy()
   for _ in range(iterations):
      for i in range(1, len(path)-1):
         prev = path_smoothed[i-1]
         curr = path_smoothed[i]
         nxt = path_smoothed[i+1]
         v1 = prev - curr
         v2 = nxt - curr
         norm = np.linalg.norm(v1)*np.linalg.norm(v2)
         if norm == 0:
               continue
         cos_theta = np.dot(v1, v2)/norm
         cos_theta = np.clip(cos_theta, -1, 1)
         angle_deg = np.degrees(np.arccos(cos_theta))
         if angle_deg < angle_threshold:
               path_smoothed[i] = curr*(1-alpha) + 0.5*alpha*(prev + nxt)
   return path_smoothed

def prepPathGeometry(path):
   A = path[:-1]
   B = path[1:]
   AB = B - A
   AB2 = np.sum(AB*AB, axis=1)
   return A, AB, AB2

# -1 = right, 0 = on, 1 = left
def sideOfPathPrepped(points, A, AB, AB2, tol=0.0001):
   # Expand dimensions to compute all point-to-segment projections at once
   P = points[:, None, :]          # (N,1,2)
   AP = P - A[None, :, :]          # (N,M,2)
   # Projection parameter t for each point-segment pair
   t = np.sum(AP*AB[None, :, :], axis=2) / AB2  # (N,M)
   t = np.clip(t, 0, 1)
   # Closest points on each segment
   proj = A[None, :, :] + t[:, :, None]*AB[None, :, :]  # (N,M,2)
   d2 = np.sum((P - proj)**2, axis=2)                   # (N,M) squared distances
   # Closest segment for each point
   idx = np.argmin(d2, axis=1)                          # (N,)
   ABsel = AB[idx]                                     # segment vector for closest segment
   APsel = points - A[idx]                             # vector from segment start to point
   # Cross product to determine side
   cross = ABsel[:,0]*APsel[:,1] - ABsel[:,1]*APsel[:,0]
   out = np.sign(cross).astype(int)                     # -1 (right), 0 (exactly on cross)
   return out

def combineDATpaths(geoms):
   coords = []
   for g in geoms:
      line = wkt.loads(g)
      xy = np.array(line.coords)
      if len(coords) == 0:
         coords.append(xy)
      else:
         # avoid duplicating touching endpoints
         if np.allclose(coords[-1][-1], xy[0]):
            coords.append(xy[1:])
         else:
            coords.append(xy)
   return np.vstack(coords) if len(coords) > 0 else None

def removeConsecutiveDuplicates(coords):
   if coords is None or len(coords) < 2:
      return coords
   mask = np.any(np.diff(coords, axis=0) != 0, axis=1)
   return np.vstack([coords[0], coords[1:][mask]])

def parseEF(v):
   if pd.isna(v):
      return None
   if isinstance(v, (int, float)):
      return int(v)
   m = re.search(r"\d+", str(v))
   return int(m.group()) if m else None

def sideDamageStats(damage, side):
   # Accept lists or arrays
   if not isinstance(damage, (list, np.ndarray)) or not isinstance(side, (list, np.ndarray)):
      return pd.Series(dtype=float)
   # Pair damage and side safely, drop None/NaN
   pairs = [(d, s) for d, s in zip(damage, side) if d is not None and s is not None]
   if len(pairs) == 0:
      return pd.Series(dtype=float)
   df = pd.DataFrame(pairs, columns=["damage", "side"])
   # Make sure side is numeric
   df["side"] = pd.to_numeric(df["side"], errors="coerce")
   df = df.dropna(subset=["side"])
   out = {}
   for sVal, name in [(-1, "left"), (0, "on"), (1, "right")]:
      vals = df.loc[df["side"] == sVal, "damage"]
      out[f"{name}_count"]  = len(vals)
      out[f"{name}_mean"]   = vals.mean()   if len(vals) else np.nan
      out[f"{name}_min"]    = vals.min()    if len(vals) else np.nan
      out[f"{name}_median"] = vals.median() if len(vals) else np.nan
      out[f"{name}_p90"]    = np.percentile(vals, 90) if len(vals) else np.nan
      out[f"{name}_max"]    = vals.max()    if len(vals) else np.nan
   return pd.Series(out)

def DATpathComparison(dfDAT, dfRep, row, year, plotting=False, plottingSampleSize = 20):
   dfDAT = dfDAT.copy()
   dfRep = dfRep.copy()
   dfDAT = dfDAT[~dfDAT['efscale'].isin(['TSTM/Wind','N/A','UNKNOWN','Tropical','Other'])]
   dfDAT["windspeed"] = pd.to_numeric(dfDAT["windspeed"], errors="coerce")
   dfRep["pathLength"] = dfRep["totalTornadoLength"] * 0.621371
   dfRep["width"] = dfRep["maxTornadoWidth"] * 0.0009144
   bytor = dfDAT.groupby("tornadoID")
   dfRep["DATpathGeometry"] = dfRep["DATpathGeometry"].apply(lambda s: [p.strip() for p in s.split(";;")] if pd.notna(s) else s)
   # dfRep["DATpathGeometry"] = (dfRep["DATpathGeometry"].dropna().apply(lambda s: [p.strip() for p in s.split(";;")]))
   dfExploded = dfRep[['oneTorID', 'DATpathGeometry']].explode('DATpathGeometry')
   mask = dfExploded['DATpathGeometry'].notna()
   dfExploded = pd.concat([dfExploded[~mask], dfExploded[mask].drop_duplicates(subset=['oneTorID', 'DATpathGeometry'])], ignore_index=True)
   DATgrouped = dfExploded.groupby('oneTorID')['DATpathGeometry'].apply(list).reset_index()
   firstPaths = DATgrouped[['oneTorID']].copy()
   firstPaths['DAT Paths Coordinates'] = [combineDATpaths(geom) if pd.notnull(geom).all() else None for geom in DATgrouped['DATpathGeometry']]
   DATstats = [(pathLength(geom), tortuosity(geom), geom) if geom is not None else (np.nan, np.nan, None) for geom in firstPaths['DAT Paths Coordinates']]
   firstPaths['Path Length - DAT Paths'], firstPaths['Tortuosity - DAT Paths'], firstPaths['DAT Paths Coordinates'] = zip(*DATstats)
   pathGeom = [prepPathGeometry(removeConsecutiveDuplicates(p)) if p is not None and len(p) >= 2 else None for p in firstPaths['DAT Paths Coordinates']]
   firstPaths['dfRep_points'] = [dfRep[dfRep['oneTorID'] == id].sort_values(by=['unixTime', 'segmentNumber'])[["latitude", "longitude", "beginLatitude", "beginLongitude", "endLatitude", "endLongitude", "pathLength", "maxMagnitudeAcrossSeg", "width"]] for id in firstPaths["oneTorID"]]
   repCoords = [(lambda a: pd.DataFrame(a, columns=['lon', 'lat']).drop_duplicates(keep='first').to_numpy())
                  (r[['beginLongitude', 'beginLatitude', 'endLongitude', 'endLatitude']].dropna().to_numpy().reshape(-1, 2, 2).reshape(-1, 2))
                  for r in firstPaths['dfRep_points']]
   repStats = [(pathLength(geom), tortuosity(geom), geom) if geom is not None else (np.nan, np.nan, None) for geom in repCoords]
   
   print("Calculating Fréchet Distance - Reports & DAT Paths:")
   # firstPaths['Fréchet Distance - Reports & DAT Paths'] = [frechetDistance(p, l) if p is not None else np.nan for p, l in zip(tqdm(firstPaths['DAT Paths Coordinates']), firstPaths['Reports Coordinates'])]
   firstPaths['Fréchet Distance - Reports & DAT Paths'] = pd.NA
   firstPaths['Path Length - Reports'], firstPaths['Tortuosity - Reports'], firstPaths['Reports Coordinates'] = zip(*repStats)
   firstPaths['DAT points']          = [bytor.get_group(id)[['lon','lat']] if id in bytor.groups else [] for id in firstPaths["oneTorID"]]
   firstPaths['DAT point rating']    = [bytor.get_group(id)['efscale'].tolist() if id in bytor.groups else [] for id in firstPaths["oneTorID"]]
   firstPaths['DAT point windspeed'] = [bytor.get_group(id)['windspeed'].tolist() if id in bytor.groups else [] for id in firstPaths["oneTorID"]]
   firstPaths['side_results']        = [[] if pts is None or len(pts) == 0 or geom is None else sideOfPathPrepped(pts[['lon','lat']].to_numpy(), *geom) for geom, pts in zip(pathGeom, firstPaths['DAT points'])]
   firstPaths["pathLength"]          = [r["pathLength"].iloc[0] for r in firstPaths["dfRep_points"]]
   firstPaths["pathWidth"]           = [r["width"].iloc[0] for r in firstPaths["dfRep_points"]]
   firstPaths["DATpathLength"]         = [0.621371 * dfRep[dfRep["oneTorID"] == id]["DATpathMaxLength"].iloc[0] for id in firstPaths["oneTorID"]]
   # widthDATpath = [0.0009144 * dfRep[dfRep["oneTorID"] == id]["DATpathMaxWidth"].iloc[0] for id in firstPaths["oneTorID"]]
   firstPaths["DATpathWidth"] = [0.0009144 * dfRep[dfRep["oneTorID"] == id]["DATpathMaxWidth"].iloc[0] for id in firstPaths["oneTorID"]]
   firstPaths["maxMagnitudeAcrossSeg"] = [-1 if r["maxMagnitudeAcrossSeg"].iloc[0] == "U" else r["maxMagnitudeAcrossSeg"].iloc[0] for r in firstPaths["dfRep_points"]]
   firstPaths["tornadoAvgSpeedLinear"] = [dfRep[dfRep["oneTorID"] == id]["tornadoAvgSpeedLinear"].iloc[0] for id in firstPaths["oneTorID"]]
   firstPaths["CWA"] = [dfRep[dfRep["oneTorID"] == id]["CWA"].iloc[0] for id in firstPaths["oneTorID"]]

   dfPathStats = pd.DataFrame(firstPaths)
   dfPathStats["pathLenDiffLinearReport"]     = (dfPathStats["Path Length - Reports"]   - dfPathStats["pathLength"])
   dfPathStats["pathLenDiffDATpath"]          = (dfPathStats["Path Length - DAT Paths"] - dfPathStats["DATpathLength"])
   dfPathStats["pathLenDiffDATPathReport"]    = (dfPathStats["Path Length - DAT Paths"] - dfPathStats["pathLength"])
   dfPathStats["pathLenDiffLinearDATPath"]    = (dfPathStats["Path Length - Reports"]   - dfPathStats["Path Length - DAT Paths"])
   dfPathStats["widthDiffDATPathReport"]      = (dfPathStats["DATpathWidth"]            - dfPathStats["Tortuosity - DAT Paths"])
   dfPathStats["tortuosityDiffLinearDATPath"] = (dfPathStats["Tortuosity - Reports"]    - dfPathStats["Tortuosity - DAT Paths"])
   dfPathStats["DAT point rating"] = (dfPathStats["DAT point rating"].apply(lambda lst: [parseEF(v) for v in lst] if isinstance(lst, list) else lst))

   print("\n---------------\n")
   print(dfPathStats.describe())
   print(dfPathStats["widthDiffDATPathReport"].describe())
   gdfPaths = gpd.GeoSeries([LineString(coords) if coords is not None else None
               for coords in dfPathStats["DAT Paths Coordinates"]], crs="EPSG:4326").to_crs("EPSG:3857")

   pointsProj = [gpd.GeoSeries.from_xy(dpo["lon"], dpo["lat"], crs="EPSG:4326").to_crs("EPSG:3857")
                  if isinstance(dpo, pd.DataFrame) and not dpo.empty else None for dpo in dfPathStats["DAT points"]]

   dfPathStats["DAT point distance_km"] = [(np.round(pts.distance(path).to_numpy() * 0.001, 3)).tolist()
                                             if pts is not None and path is not None else []
                                             for pts, path in zip(pointsProj, gdfPaths)]

   dfDATpoints = pd.DataFrame(
      [(p, d, r, s, w, mag, id, spd, cwa, wdt) for plist, dlist, rlist, slist, wlist, mag, id, spd, cwa, wdt
       in zip(dfPathStats["DAT points"],
              dfPathStats["DAT point distance_km"],
              dfPathStats["DAT point rating"],
              dfPathStats["side_results"],
              dfPathStats["DAT point windspeed"],
              dfPathStats["maxMagnitudeAcrossSeg"],
              dfPathStats["oneTorID"],
              dfPathStats["tornadoAvgSpeedLinear"],
              dfPathStats["CWA"],
              dfPathStats["pathWidth"])
      if isinstance(plist, pd.DataFrame) and not plist.empty and isinstance(dlist, list) and isinstance(rlist, list) 
         and isinstance(slist, (list, np.ndarray)) and isinstance(wlist, (list, np.ndarray))
      for p, d, r, s, w in zip(plist, dlist, rlist, slist, wlist)],
      columns=["point", "distance_km", "ef_point", "side", "w_point", "rep_ef_max", "id", "speed", "cwa", "width"])
   # dfDATpoints = dfDATpoints[dfDATpoints["id"] == 1184164.0]
   # Keep only tornado IDs with at least 10 rows
   print(len(dfDATpoints))
   print("Removing fewer than 10:")
   # dfDATpoints = dfDATpoints.groupby("id").filter(lambda x: len(x) >= 10)
   print(len(dfDATpoints))
   print(dfDATpoints.describe())
   # dfDATpoints = dfDATpoints[dfDATpoints["rep_ef_max"] >= 2]
   # dfDATpoints = dfDATpoints[dfDATpoints["distance_km"] <= 4]
   # dfDATpoints = dfDATpoints[dfDATpoints["distance_km"] <= dfDATpoints["width"]]
   print("Removing outside of width:")
   print(len(dfDATpoints))
   max_dist = dfDATpoints["distance_km"].max()
   print(max_dist)
   print(dfDATpoints.loc[dfDATpoints["distance_km"] == max_dist])
   # dfDATpoints = dfDATpoints[dfDATpoints["cwa"] == "OUN"]
   # minEFperTor = dfDATpoints.groupby("id")["ef_point"].min()
   # dfDATpoints["min_ef"] = dfDATpoints["id"].map(minEFperTor)
   # maxEFperTor = dfDATpoints.groupby("id")["ef_point"].max()
   # dfDATpoints["max_ef"] = dfDATpoints["id"].map(maxEFperTor)
   minWperTor = dfDATpoints.groupby("id")["w_point"].min()
   dfDATpoints["min_w"] = dfDATpoints["id"].map(minWperTor)
   maxWperTor = dfDATpoints.groupby("id")["w_point"].max()
   dfDATpoints["max_w"] = dfDATpoints["id"].map(maxWperTor)
   minDperTor = dfDATpoints.groupby("id")["distance_km"].min()
   dfDATpoints["min_d"] = dfDATpoints["id"].map(minDperTor)
   maxDperTor = dfDATpoints.groupby("id")["distance_km"].max()
   dfDATpoints["max_d"] = dfDATpoints["id"].map(maxDperTor)  
   # dfDATpoints["normalized_ef"] = (dfDATpoints["ef_point"] - dfDATpoints["min_ef"]) / (dfDATpoints["max_ef"] - dfDATpoints["min_ef"])
   dfDATpoints["normalized_w"] = (dfDATpoints["w_point"]     - dfDATpoints["min_w"]) / (dfDATpoints["max_w"] - dfDATpoints["min_w"])
   dfDATpoints["normalized_d"] = (dfDATpoints["distance_km"] - dfDATpoints["min_d"]) / (dfDATpoints["max_d"] - dfDATpoints["min_d"])
   # for x in range(0,11):
   #    x *= 0.001
   #    x = round(x, 3)
   #    if x == 0:
   #       x = 0.0001
   #    # dfDATpoints.loc[dfDATpoints["distance_km"] < x, "side"] = 0
   #    # dfPlot = dfDATpoints.dropna(subset=["normalized_ef", "normalized_w", "normalized_d", "side"]).copy()
   #    dfPlot = dfDATpoints.dropna(subset=["normalized_w", "normalized_d", "side"]).copy()

   #    # Bin normalized EF (0–1) into, e.g., 6 bins
   #    # Logarithmic bins for distance
   #    # Signed distances
   #    dfPlot["distance_signed"] = dfPlot["normalized_d"] * -dfPlot["side"]
   #    print(dfPlot["distance_signed"].describe())
   #    # bins = [-np.inf, -500, -400, -300, -200, -100, -0.1, 0.1, 100, 200, 300, 400, 500, np.inf]
   #    step = 0.2
   #    bins = ([-np.inf] + list(np.round(np.arange(-1+step, -x, step), 3)) + [-x, x] + list(np.round(np.arange(step, 1.0, step), 3)) + [np.inf])
   #    print(bins)
   #    # Labels for the violins
   #    # labels = [">500 l", "400-500 l", "300-400 l", "200-300 l", "100-200 l", "<100 l", "On", "<100", "100-200", "200-300", "300-400", "400-500", ">500"]
   #    # labels = [">0.8\nLeft", "0.6-0.8\nLeft", "0.4-0.6\nLeft", "0.2-0.4\nLeft", "<0.2\nLeft", "\nOn", "<0.2\nRight", "0.2-0.4\nRight", "0.4-0.6\nRight", "0.6-0.8\nRight", ">0.8\nRight"]
   #    labels = ["\nOn" if bins[i] == -x and bins[i+1] == x else
   #              f">{-bins[i+1]:.1f}\nLeft" if bins[i] == -np.inf else
   #              f"<{-bins[i]}\nLeft" if bins[i+1] == -x else
   #              f"{-bins[i]:.1f}-{-bins[i+1]:.1f}\nLeft" if bins[i+1] <= 0 else
   #              f"<{bins[i+1]}\nRight" if bins[i] == x else
   #              f">{bins[i]:.1f}\nRight" if bins[i+1] == np.inf else
   #              f"{bins[i]:.1f}-{bins[i+1]:.1f}\nRight"
   #              for i in range(len(bins)-1)]
      
   #    dfPlot["distance_bin"] = pd.cut(dfPlot["distance_signed"],
   #                                    bins=bins,
   #                                    labels=labels,
   #                                    include_lowest=True,
   #                                    right=False,
   #                                    ordered=True)
   #    # Check counts per bin
   #    print(dfPlot["distance_bin"].value_counts().sort_index())

   #    # plt.figure(figsize=(15,6))
   #    # sns.violinplot(x="distance_bin", y="normalized_ef", data=dfPlot, color="#EBB7C5", linecolor="#DB7B95", bw_method=0.2, cut=0, alpha=1, saturation=1, inner="box")
   #    # ax = plt.gca()
   #    # ax.yaxis.grid(True, which="major", linestyle="--", linewidth=0.6, alpha=0.4, color="#DB7B95")
   #    # ax.xaxis.grid(False)
   #    # plt.xlabel("Distance from Tornado Path")
   #    # plt.ylabel("Normalized EF Rating")
   #    # plt.title("Distribution of Normalized EF Rating by Distance")
   #    # plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_normalizedefvsdist.pdf".format(year), bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "pdf")
   #    # plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_normalizedefvsdist.png".format(year), bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "png")
   #    # plt.show()
   #    # plt.close()
   #    facecolors = ["#B7DAEB", "#C6B7EB", "#EBB7C5"]
   #    linecolors = ["#7BBDDB", "#967BDB", "#DB7B95"]
   #    plt.figure(figsize=(15,6))
   #    sns.violinplot(x="distance_bin", y="normalized_w", data=dfPlot, color="#C6B7EB", linecolor="#967BDB", bw_method=0.2, cut=0, alpha=1, saturation=1, inner="box")
   #    ax = plt.gca()
   #    n = len(ax.get_xticks())
   #    violins = ax.collections[:n]

   #    for i, v in enumerate(violins):
   #       if i < 5:
   #          v.set_facecolor(facecolors[0])
   #          v.set_edgecolor(linecolors[0])
   #       elif i == 5:
   #          v.set_facecolor(facecolors[1])
   #          v.set_edgecolor(linecolors[1])
   #       else:
   #          v.set_facecolor(facecolors[2])
   #          v.set_edgecolor(linecolors[2])

   #    lines_per_violin = int(len(ax.lines) / n)

   #    for i in range(n):
   #       if i < 5:
   #          c = linecolors[0]
   #       elif i == 5:
   #          c = linecolors[1]
   #       else:
   #          c = linecolors[2]
   #       for line in ax.lines[i*lines_per_violin:(i+1)*lines_per_violin]:
   #          line.set_color(c)

   #    ticks = ax.get_xticks()
   #    ax.set_xticks(ticks)
   #    counts = dfPlot.groupby("distance_bin", observed=True).size()
   #    ax.set_xticklabels([f"{label.get_text()}\n{counts[label.get_text()]}" for label in ax.get_xticklabels()])
   #    ax.yaxis.grid(True, which="major", linestyle="--", linewidth=0.6, alpha=0.4, color="#8D8D8D")
   #    ax.xaxis.grid(False)
   #    plt.xlabel("Distance from Tornado Path")
   #    plt.ylabel("Normalized Windspeed")
   #    plt.title("Distribution of Normalized Windspeed by Distance")
   #    # counts = dfPlot.groupby("distance_bin").size()
   #    plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_normalizedwindvsdisttest2_{}.pdf".format(year, x), bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "pdf")
   #    plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_normalizedwindvsdisttest2_{}.png".format(year, x), bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "png")
   #    # plt.show()
   #    plt.close()
   # exit()
   if plotting:
      pad = 0.005
      sideMap = {-1: "R", 0: "O", 1: "L"}
      # baseColors = ["#F1EDFA", "#D8CEF2", "#C6B7EB", "#A891E3", "#4A2A8A"]
      baseColors = [
         "#8ACCFF",  # EF0
         "#A2F3A2",  # EF1
         "#F9FB91",  # EF2
         "#FBBC6B",  # EF3
         "#F59189",  # EF4
         "#DC68CD"   # EF5
      ]
      # Build continuous colormap
      EFcmap = LinearSegmentedColormap.from_list("efscale_cmap", baseColors)
      # EForder = ["EF0", "EF1", "EF2", "EF3", "EF4", "EF5"]
      # EFtoVal = {ef: i/(len(EForder)-1) for i, ef in enumerate(EForder)}
      # EFtoVal["EFU"]  = EFtoVal["EF0"]
      # EFtoVal["0"]    = EFtoVal["EF0"]
      # EFtoVal["EF3+"] = EFtoVal["EF3"]
      # print(EFtoVal)
      # ---- DAT Points sublegend ----
      DATheader = Line2D([], [], linestyle='none', label=r'$\bf{DAT\ Points}$')

      # EFlegendHandles = []

      # for ef in EForder:
      #    isEF2p = ef in ('EF2', 'EF3', 'EF4', 'EF5')
      #    EFlegendHandles.append(Line2D([0], [0],
      #                                  marker='o',
      #                                  linestyle='',
      #                                  markersize=7,
      #                                  markerfacecolor=(*EFcmap(EFtoVal[ef])[:3], 0.4),
      #                                  markeredgecolor=('#595959', 0.4) if isEF2p else EFcmap(EFtoVal[ef])[:3],
      #                                  markeredgewidth=0.5 if isEF2p else 0,
      #                                  label=f'  {ef}'))

      errLinear  = dfPathStats["pathLenDiffLinearReport"]         
      errDATpath = dfPathStats["pathLenDiffDATPathReport"]        

      # Drop NaNs

      # errLinear  = errLinear.dropna()
      # errDATpath = errDATpath.dropna()

      low, high    = errLinear.quantile([0.01, 0.99])
      errLinear   = errLinear[errLinear.between(low, high)].dropna()
      low, high    = errDATpath.quantile([0.01, 0.99])
      errDATpath  = errDATpath[errDATpath.between(low, high)].dropna()
      ecdfLinear  = ECDF(errLinear)
      ecdfDATpath = ECDF(errDATpath)

      plt.figure(figsize=(8,6))
      plt.plot(ecdfDATpath.x, ecdfDATpath.y, label="DAT Paths (n = {})".format(len(errDATpath)),                lw=1.5, alpha=0.8, color="#A891E3")
      plt.plot(ecdfLinear.x,  ecdfLinear.y,  label="Report Interpolated Paths (n = {})".format(len(errLinear)), lw=1.5, alpha=0.8, color="#E391A7")

      plt.xlabel("Path Length Difference (km)")
      plt.ylabel("Fraction of Tornadoes ≤ x")
      plt.title("Cumulative Distribution of Path Length Difference from Reported Length")
      plt.legend()
      plt.grid(alpha=0.3)
      plt.tight_layout()
      plt.savefig("pathLengthDifference.pdf", bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "pdf")
      # plt.show()
      plt.close()

      errLinear = dfPathStats["pathLenDiffLinearDATPath"]         

      # Drop NaNs
      # errLinear = errLinear.dropna()

      low, high   = errLinear.quantile([0.01, 0.99])
      errLinear  = errLinear[errLinear.between(low, high)].dropna()
      ecdfLinear = ECDF(errLinear)

      plt.figure(figsize=(8,6))
      plt.plot(ecdfLinear.x, ecdfLinear.y, label="Report Interpolated Paths (n = {})".format(len(errLinear)),                  lw=1.5, alpha=0.8, color="#E391A7")

      plt.xlabel("Path Length Difference (km)")
      plt.ylabel("Fraction of Tornadoes ≤ x")
      plt.title("Cumulative Distribution of Path Length Difference from DAT Path")
      plt.legend()
      plt.grid(alpha=0.3)
      plt.tight_layout()
      plt.savefig("pathLengthDifference.pdf", bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "pdf")
      # plt.show()
      plt.close()

      # --- Top 10 largest path length errors ---
      # top10_path_idx = errLinear.abs().nlargest(10).index
      # top10_path_torIDs = dfPathStats.loc[top10_path_idx, "oneTorID"].tolist()

      errLinear = dfPathStats["tortuosityDiffLinearDATPath"]

      # Drop NaNs
      # errLinear = errLinear.dropna()
      low, high   = errLinear.quantile([0.01, 0.99])
      errLinear  = errLinear[errLinear.between(low, high)].dropna()
      ecdfLinear = ECDF(errLinear)

      plt.figure(figsize=(8,6))
      plt.plot(ecdfLinear.x,    ecdfLinear.y,    label="Report Interpolated Paths", lw=1.5, alpha=0.8, color="#E391A7")

      plt.xlabel("Path Tortuosity Difference (km)")
      plt.ylabel("Fraction of Tornadoes ≤ x")
      plt.title("Cumulative Distribution of Path Tortuosity Difference")
      plt.legend()
      plt.grid(alpha=0.3)
      plt.tight_layout()
      plt.savefig("pathTortuosityDifference.pdf", bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "pdf")
      # plt.show()
      plt.close()

      # --- Top 10 largest tortuosity errors ---
      # top10_tort_idx = errLinear.abs().nlargest(10).index
      # top10_tort_torIDs = dfPathStats.loc[top10_tort_idx, "oneTorID"].tolist()

      # errLinear = dfPathStats["Fréchet Distance - Reports & DAT Paths"]

      # # Drop NaNs
      # # errLinear = errLinear.dropna()

      # low, high   = errLinear.quantile([0.01, 0.99])
      # errLinear  = errLinear[errLinear.between(low, high)].dropna()
      # ecdfLinear = ECDF(errLinear)

      # plt.figure(figsize=(8,6))
      # plt.plot(ecdfLinear.x, ecdfLinear.y, label="Report Interpolated Paths", lw=1.5, alpha=0.8, color="#E391A7")

      # plt.xlabel("Fréchet Distance (km)")
      # plt.ylabel("Fraction of Tornadoes ≤ x")
      # plt.title("Cumulative Distribution of Fréchet Distance")
      # plt.legend()
      # plt.grid(alpha=0.3)
      # plt.tight_layout()
      # plt.savefig("pathFrechetDistance.pdf", bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "pdf")
      # # plt.show()
      # plt.close()

      # top10_frechet_idx = err_clustered.nlargest(10).index
      # top10_frechet_torIDs = dfPathStats.loc[top10_frechet_idx, "oneTorID"].tolist()

      plt.figure(figsize=(8,6))
      EFcolors = [
         "#C5C5C5",  # EFU
         "#8ACCFF",  # EF0
         "#A2F3A2",  # EF1
         "#F9FB91",  # EF2
         "#FBBC6B",  # EF3
         "#F59189",  # EF4
         "#DC68CD"   # EF5
      ]
      cmap = ListedColormap(EFcolors)

      # EF values assumed to be integers: -1, 0, 1, ..., 5 OR 0–6
      bounds = np.arange(-0.5, 7.5, 1)
      norm = BoundaryNorm(bounds, cmap.N)

      sc = plt.scatter(dfPathStats["Path Length - Reports"], dfPathStats["pathLength"], c=dfPathStats["maxMagnitudeAcrossSeg"], cmap=cmap, norm=norm, alpha=0.7)

      cbar = plt.colorbar(sc, ticks=range(7))
      cbar.ax.set_yticklabels(["EFU", "EF0", "EF1", "EF2", "EF3", "EF4", "EF5"])
      cbar.set_label("EF Scale")

      plt.xlabel("Calculated Path Length")
      plt.ylabel("Reported Path Length")
      plt.title("Reported vs Computed Tornado Path Length")

      plt.grid(True, alpha=0.3)
      plt.axis("equal")   # very helpful for interpretation

      plt.savefig("pathLengthLinearvsReported.pdf", bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "pdf")
      # plt.show()
      plt.close()
      # --- Combine tornado IDs to plot ---
      tornadoIDs_plot = dfDATpoints[dfDATpoints["width"] == 0]["id"]
      # top10_path_torIDs + top10_tort_torIDs + top10_frechet_torIDs

      for tornadoID in tornadoIDs_plot:
         n = "/Users/thea.sandmael/Pictures/NWSclimo/pathPlots_{}".format(int(tornadoID))
         stats = dfPathStats[dfPathStats["oneTorID"] == tornadoID]
         points = dfDATpoints[dfDATpoints["id"] == tornadoID]
         plt.figure(figsize=(12,8))

         print("\n---------------\n")
         print(int(tornadoID))
         print("Tortuosity Report               - DAT Path         = {}".format((stats["tortuosityDiffLinearDATPath"]).values[0]))
         print("Path Length Report              - Path             = {}".format((stats["pathLenDiffLinearReport"]).values[0]))
         print("Path Length DAT Path            - Path             = {}".format((stats["pathLenDiffDATPathReport"]).values[0]))
         print("Path Length Report              - DAT Path         = {}".format((stats["pathLenDiffLinearDATPath"]).values[0]))
         print("Fréchet Distance - Reports & DAT Paths             = {}".format((stats["Fréchet Distance - Reports & DAT Paths"]).values[0]))
         print("Report Path Length = {}".format(stats["pathLength"].values[0]))
         print("Report Path Length calculated = {}".format(stats["Path Length - Reports"].values[0]))
         print("Reports Coordinates = {}".format(stats["Reports Coordinates"].values[0]))
         
         # DAT damage points
         # pts = stats['DAT points'].iloc[0]
         pts = points['point']
         print(points)
         # sides = stats['side_results'].iloc[0]
         sides = points['side']
         paths = list(pts.values)

         # Linear path
         dfRepPoints = stats["Reports Coordinates"].iloc[0]
         print(dfRepPoints)
         plt.plot(dfRepPoints[:,0], dfRepPoints[:,1],
                  '--', color='#E391A7', lw=1, label='Linearly-Interpolated Tornado Path')
         paths.append(dfRepPoints)
         # DAT path
         DATpathCoords = stats['DAT Paths Coordinates'].iloc[0]
         if DATpathCoords is not None:
            paths.append(DATpathCoords)
            plt.plot(DATpathCoords[:,0], DATpathCoords[:,1], '-', color="#A891E3", lw=1, label='DAT Tornado Path')

         # Begin / end points
         plt.scatter(dfRepPoints[0][0],  dfRepPoints[0][1],  color='#E391A7', s=90, label='Tornado Begin/End Point')
         plt.scatter(dfRepPoints[-1][0], dfRepPoints[-1][1], color='#E391A7', s=90)

         coords = np.vstack(paths)

         minLon, minLat = coords.min(axis=0)
         maxLon, maxLat = coords.max(axis=0)
         plt.xlim(minLon - pad, maxLon + pad)
         plt.ylim(minLat - pad, maxLat + pad)

         if pts is not None and len(pts) > 0:
            valid = pts["normalized_w"].notna()

            sc = plt.scatter(
               pts.loc[valid, "lon"],
               pts.loc[valid, "lat"],
               c=pts.loc[valid, "normalized_w"],
               cmap="viridis",
               alpha=0.5,
               linewidth=0.4,
               edgecolor="#595959",
               zorder=2,
               label="DAT Damage Points"
            )

            cbar = plt.colorbar(sc, pad=0.02)
            cbar.set_label("Normalized W", fontsize=12)
            
            wvals = pd.to_numeric(pts["normalized_w"], errors="coerce")
            valid = wvals.notna()

            sc = plt.scatter(
               pts.loc[valid, 'lon'],
               pts.loc[valid, 'lat'],
               c=wvals.loc[valid],
               cmap="viridis",          # change if you like
               alpha=0.5,
               linewidth=0.4,
               edgecolor="#595959",
               zorder=2,
               label="DAT Damage Points"
            )

            # Colorbar instead of EF legend
            cbar = plt.colorbar(sc, pad=0.02)
            cbar.set_label("Normalized W", fontsize=12)
            cbar.ax.tick_params(labelsize=10)

            # Annotate points with side_results mapped to letters
            if sides is not None and len(sides) == len(pts):
               for i, (x, y) in enumerate(zip(pts.loc[valid, 'lon'], pts.loc[valid, 'lat'])):
                     plt.text(
                        x, y,
                        sideMap.get(sides[i], "?"),
                        fontsize=6,
                        color='#595959',
                        ha='center',
                        va='center'
                     )

         plt.title(f'Tornado ID {int(tornadoID)}', fontsize=16)
         plt.xlabel('Longitude (°)', fontsize=14)
         plt.ylabel('Latitude (°)', fontsize=14)
         # plt.legend(handles=plt.gca().get_legend_handles_labels()[0] + EFlegendHandles,
         #            labels=plt.gca().get_legend_handles_labels()[1] + EForder,
         #            loc='lower right')
         # plt.legend(
         #          handles=otherHandles_filtered,
         #          labels=otherLabels_filtered,
         #          loc='lower right',  # or wherever you like
         #          frameon=True,
         #          handlelength=1.4)
         ax = plt.gca()
         ax.set_aspect('auto')
         ax.ticklabel_format(style='plain', axis='both', useOffset=False)
         ax.tick_params(axis='both', labelsize=10)
         plt.savefig(n + ".png", bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "png")
         plt.savefig(n + ".pdf", bbox_inches='tight', pad_inches=0.2, dpi=700, transparent=True, format = "pdf")
         # plt.show()
         plt.close()
   return row

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='....')
   parser.add_argument("-d",   metavar="DATFolder",       type=str,  nargs="?", default='/Users/thea.sandmael/data/DATdata', help='...')    
   parser.add_argument("-e",   metavar="endYear",         type=int,  nargs="?", default=-1, help="Specify end year for year range. Start year will be waht you specify in the required input.")    
   parser.add_argument('-m',   metavar='mdFolder',        type=str,  nargs='?', default='/Users/thea.sandmael/data/SPC_mds', help='...')  
   parser.add_argument('-otl', metavar='outlookFolder',   type=str,  nargs='?', default='/Users/thea.sandmael/data/SPC_outlooks', help='...')  
   parser.add_argument('-out', metavar='outputFolder',    type=str,  nargs='?', default='/Users/thea.sandmael/data', help='...')  
   parser.add_argument('-r',   metavar='reportFolder',    type=str,  nargs='?', default='/Users/thea.sandmael/data/StormReports/expanded', help='...')  
   parser.add_argument('-s',   metavar='spcReportFolder', type=str,  nargs='?', default='/Users/thea.sandmael/data/SPC_preliminary_reports', help='...')  
   parser.add_argument('-wrn', metavar='warningFolder',   type=str,  nargs='?', default='/Users/thea.sandmael/data/NWS_warnings', help='...')  
   parser.add_argument('-ww',  metavar='watchFolder',     type=str,  nargs='?', default='/Users/thea.sandmael/data/SPC_watches', help='...')  
   parser.add_argument("years", type=int, nargs="+", help="Years to include in analysis.")
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not args.e == -1 and len(args.years) == 1:
      years = list(range(args.years[0], args.e + 1))
   else:
      years = args.years

   # Check if the directory exists
   if not path.exists(args.out):
      # Ask the user if they want to create the directory
      createDir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.out)).strip().lower()

      if createDir == 'y':
         try:
            makedirs(args.out)
            print("Directory {} created successfully.".format(args.out))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()
       
   main(years,
        DATFolder       = args.d,
        mdFolder        = args.m,
        outlookFolder   = args.otl,
        outputFolder    = args.out,
        reportFolder    = args.r,
        spcReportFolder = args.s,
        warningFolder   = args.wrn,
        watchFolder     = args.ww)