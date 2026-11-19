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
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns
from calendar import timegm
from frechetdist import frdist
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, BoundaryNorm
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, FancyBboxPatch
from matplotlib.ticker import FuncFormatter
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from os import makedirs, path
from scipy.interpolate import interp1d
from scipy.spatial.distance import cdist
from scipy.stats import gaussian_kde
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
         outputFolder    = "/Users/thea.sandmael/Pictures/NWSclimo",
         reportFolder    = "/Users/thea.sandmael/data/StormReports/base",
         #reportFolder    = "/Users/thea.sandmael/data/StormReports/expanded",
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
   # reportfiles = sorted(f for y in years for f in glob.glob(f"{reportFolder}/{y}_*Expanded.csv"))
   reportfiles = sorted(f for y in years for f in glob.glob(f"{reportFolder}/{y}*Reports.csv"))
   nospc = False
   if len(reportfiles) == 0:
      reportfiles = sorted(f for y in years for f in glob.glob(f"{reportFolder}/{y}*Time.csv"))
      reportfiles = sorted(f for y in years for f in glob.glob(f"{reportFolder}/{y}*.csv"))
      nospc = True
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

   plt.rcParams["text.usetex"] = False  # MathText (default)
   plt.rcParams.update({
   'font.family': 'Montserrat',
   'mathtext.fontset': 'custom',
   'mathtext.rm': 'Montserrat',
   'mathtext.it': 'Montserrat:italic',
   'mathtext.bf': 'Montserrat:bold',})
   plt.rcParams["font.weight"] = "regular"
   # plt.rcParams["font.size"] = 16
   plt.rcParams["axes.edgecolor"] = '#595959'       # axes spines
   plt.rcParams["axes.labelcolor"] = '#595959'      # axis labels
   plt.rcParams["xtick.color"] = '#595959'          # tick lines on x-axis
   plt.rcParams["ytick.color"] = '#595959'          # tick lines on y-axis
   plt.rcParams["xtick.labelcolor"] = '#595959'     # tick labels on x-axis
   plt.rcParams["ytick.labelcolor"] = '#595959'     # tick labels on y-axis
   plt.rcParams["axes.titlecolor"] = '#595959'      # title text color
   plt.rcParams["text.color"] = '#595959'           # default text color
   plt.rcParams["hatch.linewidth"] = 0.5
   plt.rcParams["legend.fontsize"] = 10

   def _auto_comma_format(event):
      for ax in event.canvas.figure.axes:
         formatter = mticker.StrMethodFormatter('{x:,.10g}')
         ax.xaxis.set_major_formatter(formatter)
         ax.yaxis.set_major_formatter(formatter)

   plt.rcParams["axes.formatter.useoffset"] = False
   plt.connect('draw_event', _auto_comma_format)
   plt.close()

   reports = {}
   reports[yearsstr] = yearlyrep
   if spcfreports:
      spcfreports[yearsstr] = yearlyspcfrep
   if spcureports:
      spcureports[yearsstr] = yearlyspcurep
   if dats:
      dats[yearsstr] = yearlydat
   outname = "{}/{}_yearlyStats.csv".format(outputFolder, yearsstr)
   dfo = pd.DataFrame()
   for iRep, rep in reports.items():
      if iRep == yearsstr:
         singleyear = False
      else:
         singleyear = True
      yearcol = "beginYear" if "year" not in rep.columns else "year"
      year = int(rep[yearcol].values[0]) if rep[yearcol].nunique() == 1 else yearsstr
      row = {'year' : year}
      print("\n\n---------------------------------\n\n")
      print("Year = {}".format(year))
      print("\n---------------\n")
      wcols = [c for c in rep.columns if "warning" in c.lower()]
      unixStr = "beginUnix" if "unixTime" not in rep.columns else "unixTime"
      rep["beginHour"] = [int(t[-4:-2]) for t in rep["beginTimestampLocal"]]
      rep["beginMonth"] = [int(t[4:6]) for t in rep["beginTimestampLocal"]]
      rep["convectiveDay"] = (pd.to_datetime(rep[unixStr], unit="s", utc=True).sub(pd.Timedelta(hours=12)).dt.date)
      rep["magnitude"] = pd.to_numeric(rep["magnitude"].astype(str).str.replace(r'[<>]=?', '', regex=True).str.strip().replace('U', None), errors='coerce')
      rep["maxMagnitudeAcrossSeg"] = pd.to_numeric(rep["maxMagnitudeAcrossSeg"].astype(str).str.replace(r'[<>]=?', '', regex=True).str.strip().replace('U', None), errors='coerce')
      rep["subSevereHail"] = rep["hail"] & (rep["magnitude"] < 1)  & ((rep["magnitude"].notna()) & (rep["magnitude"] != 0))
      rep["subSevereWind"] = rep["wind"] & (rep["magnitude"] < 50) & ((rep["magnitude"].notna()) & (rep["magnitude"] != 0))
      rep["subSevere"] = rep["subSevereHail"] | rep["subSevereWind"]
      rep["unknownHail"] = rep["hail"] & ((rep["magnitude"].isna()) | (rep["magnitude"] == 0))
      rep["unknownWind"] = rep["wind"] & ((rep["magnitude"].isna()) | (rep["magnitude"] == 0))
      rep["tornadoWidth"]    = 0.9144 * rep["tornadoWidth"]
      rep["maxTornadoWidth"] = 0.9144 * rep["maxTornadoWidth"]
      rep["tornadoLength"]      = 1609.344 * rep["tornadoLength"]
      rep["totalTornadoLength"] = 1609.344 * rep["totalTornadoLength"]
      rep["tornadoAvgSpeed"]  = np.where(rep["durationMin"] == 0, np.nan, rep["tornadoLength"] / (60 * rep["durationMin"]))
      rep["tornadoLengthLinear"], rep["tornadoDirectionLinear"] = haversine(rep["beginLatitude"], rep["beginLongitude"], rep["endLatitude"], rep["endLongitude"], direction=True)
      rep["tornadoAvgSpeedLinear"]  = np.where(rep["durationMin"] == 0, np.nan, (1000 * rep["tornadoLengthLinear"]) / (60 * rep["durationMin"]))
############## FIXME
      rep["tornadoAvgSpeed"]        = rep.groupby("oneTorID")["tornadoAvgSpeed"].transform(lambda x:        round(x.mean(), 2) if not x.isnull().all() else pd.NA)
      rep["tornadoAvgSpeedLinear"]  = rep.groupby("oneTorID")["tornadoAvgSpeedLinear"].transform(lambda x:  round(x.mean(), 2) if not x.isnull().all() else pd.NA)
##############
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
      typreps = extractReportTypes(rep)
      baseColors = ["#8ACCFF", "#A2F3A2", "#F9FB91", "#FBBC6B", "#F59189", "#DC68CD"]
      # Build continuous colormap
      EFcmap = LinearSegmentedColormap.from_list("efscale_cmap", baseColors)
      subplots = {}
      for typ, df in typreps.items():
         lowertyp = typ.lower()
         capitaltyp = "{}{}".format(typ.upper()[0], typ[1:])
         ends = "{}es".format(capitaltyp) if "tornado" in lowertyp else \
                "{}Reports".format(capitaltyp) if "hail" in lowertyp or "wind" in lowertyp else \
                "{}s".format(capitaltyp)
         sigs = df[df["type"].str.contains("sig", case=False, na=False)].copy()
         nonsigs = df[~df["type"].str.contains("sig", case=False, na=False) & ~df["subSevere"]].copy()
         firstall = df.groupby("convectiveDay").first()
         firstsig = sigs.groupby("convectiveDay").first()
         row["num{}Days".format(capitaltyp)] = len(firstall)
         row["numSig{}Days".format(capitaltyp)] = len(firstsig)

         if "stormEventsReportID" in df.columns:
            row["numAll{}Reports".format(capitaltyp)]    = df["stormEventsReportID"].nunique()
            row["numSevere{}Reports".format(capitaltyp)] = nonsigs["stormEventsReportID"].nunique()
            row["numSig{}Reports".format(capitaltyp)]    = sigs["stormEventsReportID"].nunique()
            if "tornado" not in lowertyp and "spout" not in lowertyp:
               sub = "stormEventsReportID"
               row["numAll{}Injuring".format(ends)]    = len(df[(df["injuriesDirect"]           > 0) | (df["injuriesIndirect"]      > 0)])
               row["numSevere{}Injuring".format(ends)] = len(nonsigs[(nonsigs["injuriesDirect"] > 0) | (nonsigs["injuriesIndirect"] > 0)])
               row["numSig{}Injuring".format(ends)]    = len(sigs[(sigs["injuriesDirect"]       > 0) | (sigs["injuriesIndirect"]    > 0)])
               row["numAll{}Fatal".format(ends)]       = len(df[(df["deathsDirect"]             > 0) | (df["deathsIndirect"]        > 0)])
               row["numSevere{}Fatal".format(ends)]    = len(nonsigs[(nonsigs["deathsDirect"]   > 0) | (nonsigs["deathsIndirect"]   > 0)])
               row["numSig{}Fatal".format(ends)]       = len(sigs[(sigs["deathsDirect"]         > 0) | (sigs["deathsIndirect"]      > 0)])
         else:
            row["num{}Reports".format(capitaltyp)] = len(df)
            if "hail" in lowertyp or "wind" in lowertyp:
               row["numSig{}".format(ends)] = len(sigs)
         if "tornado" in lowertyp and "spc" not in lowertyp or "spout" in lowertyp:
            if "spout" not in lowertyp: sub = "oneTorID"
            row["num{}".format(ends)] = df["oneTorID"].nunique()
            row["numNonSig{}".format(ends)] = nonsigs["oneTorID"].nunique()
            row["numSig{}".format(ends)] = sigs["oneTorID"].nunique()
            counts = df.fillna('U').groupby("maxMagnitudeAcrossSeg")["oneTorID"].nunique()
            totalUnique = df["oneTorID"].nunique()
            fractions = counts / totalUnique
            for mag, count in counts.items():
               row["num{}{}".format(mag, ends)] = count
               row["percent{}{}".format(mag, ends)] = round(100*fractions[mag],2)
            row["num{}AntiCyclonic".format(ends)] = df[df["anticyclonic"] == 1]["oneTorID"].nunique()
            row["numNonSig{}AntiCyclonic".format(ends)] = nonsigs[nonsigs["anticyclonic"] == 1]["oneTorID"].nunique()
            row["numSig{}AntiCyclonic".format(ends)] = sigs[sigs["anticyclonic"] == 1]["oneTorID"].nunique()
            row["num{}Surveyed".format(ends)]  = df[df["source"] == "NWS Storm Survey"]["oneTorID"].nunique()
            row["numNonSig{}Surveyed".format(ends)]  = nonsigs[nonsigs["source"] == "NWS Storm Survey"]["oneTorID"].nunique()
            row["numSig{}Surveyed".format(ends)]  = sigs[sigs["source"] == "NWS Storm Survey"]["oneTorID"].nunique()
            row["num{}Injuring".format(ends)]    = df[(df["injuriesDirect"] > 0) | (df["injuriesIndirect"] > 0)]["oneTorID"].nunique()
            row["numNonSig{}Injuring".format(ends)] = nonsigs[(nonsigs["injuriesDirect"] > 0) | (nonsigs["injuriesIndirect"] > 0)]["oneTorID"].nunique()
            row["numSig{}Injuring".format(ends)] = sigs[(sigs["injuriesDirect"] > 0) | (sigs["injuriesIndirect"] > 0)]["oneTorID"].nunique()
            row["num{}Fatal".format(ends)]    = df[(df["deathsDirect"] > 0) | (df["deathsIndirect"] > 0)]["oneTorID"].nunique()
            row["numNonSig{}Fatal".format(ends)] = nonsigs[(nonsigs["deathsDirect"] > 0) | (nonsigs["deathsIndirect"] > 0)]["oneTorID"].nunique()
            row["numSig{}Fatal".format(ends)]    = sigs[(sigs["deathsDirect"] > 0) | (sigs["deathsIndirect"] > 0)]["oneTorID"].nunique()
            if not singleyear:
               directionAnalysis(df.groupby("oneTorID").first(), typ, year)
         row["numAll{}Injuries".format(ends)]    = df["injuriesDirect"].sum()      + df["injuriesIndirect"].sum()
         row["numSevere{}Injuries".format(ends)] = nonsigs["injuriesDirect"].sum() + nonsigs["injuriesIndirect"].sum()
         row["numSig{}Injuries".format(ends)]    = sigs["injuriesDirect"].sum()    + sigs["injuriesIndirect"].sum()
         row["numAll{}Deaths".format(ends)]      = df["deathsDirect"].sum()        + df["deathsIndirect"].sum()
         row["numSevere{}Deaths".format(ends)]   = nonsigs["deathsDirect"].sum()   + nonsigs["deathsIndirect"].sum()
         row["numSig{}Deaths".format(ends)]      = sigs["deathsDirect"].sum()      + sigs["deathsIndirect"].sum()

         if not singleyear:
            for x in ["beginHour", "beginMonth"]:
               splittyp = " ".join(re.findall(r'[A-Z][a-z]*', ends))
               counts = (df.drop_duplicates(subset=[sub], keep="first").groupby(["beginYear", x]).size().reset_index(name="count"))
               if "spout" in lowertyp:
                  subplots["{}{}".format(x, capitaltyp)] = (counts, splittyp, x)
               else:
                  countsigs = (sigs.drop_duplicates(subset=[sub], keep="first").groupby(["beginYear", x]).size().reset_index(name="count"))
                  subplots["{}Sig{}".format(x, capitaltyp)] = (countsigs, "Significant " + splittyp, x)
                  if len(countsigs) != 0:
                     countnonsigs = (nonsigs.drop_duplicates(subset=[sub], keep="first").groupby(["beginYear", x]).size().reset_index(name="count"))
                     subplots["{}Non-Sig{}".format(x, capitaltyp)] = (countnonsigs, "Non-Significant " + splittyp, x)
      if not singleyear and rep["subSevere"].sum() > 0:
         sub = "stormEventsReportID"   
         for x in ["beginHour", "beginMonth"]:
            subhail = (rep[rep["subSevereHail"]].drop_duplicates(subset=[sub], keep="first").groupby(["beginYear", x]).size().reset_index(name="count"))
            subwind = (rep[rep["subSevereWind"]].drop_duplicates(subset=[sub], keep="first").groupby(["beginYear", x]).size().reset_index(name="count"))
            subplots["{}Sub-SevereHail".format(x)] = (subhail, "Sub-Severe Hail", x)
            subplots["{}Sub-SevereWind".format(x)] = (subwind, "Sub-Severe Wind", x)
      # if subplots:
      #    keys = ["SigTornado", "SigHail", "SigWind", "Non-SigTornado", "Non-SigHail", "Non-SigWind"]
      #    for x in ["beginHour", "beginMonth"]:
      #       fig, axes = plt.subplots(2, 3, figsize=(15, 12), subplot_kw={"projection": "polar"})
      #       for key in keys:
      #          if "{}{}".format(x, key) in subplots.keys():
      #             ax = axes[keys.index(key) // 3, keys.index(key) % 3]
      #             data, typ, hourormonth = subplots["{}{}".format(x, key)]
      #             circlePlot(data, EFcmap, typ, hourormonth, ax=ax)
      #          else:
      #             axes[keys.index(key) // 3, keys.index(key) % 3].set_visible(False)

      #       fig.tight_layout(pad=1.0)
      #       fig.subplots_adjust(hspace=0.3, wspace=0.2)
      #       timestr = "Hourly" if "Hour" in hourormonth else "Monthly"
      #       fig.suptitle("{} Normalized {} Distribution of Reports per Year".format(yearsstr, timestr), fontsize=16, y=1.02)
      #       fig.savefig("{}/{}_Normalized{}CountsCirclePlots.pdf".format(outputFolder, yearsstr, timestr))
      #       fig.savefig("{}/{}_Normalized{}CountsCirclePlots.png".format(outputFolder, yearsstr, timestr), transparent=True, dpi=1200)
      # row["numUnknownHailReports"] = int(rep["unknownHail"].sum())
      row["numUnknownWindReports"] = int(rep["unknownWind"].sum())
      row["numSubSevereHailReports"] = int(rep["subSevereHail"].sum())
      row["numSubSevereWindReports"] = int(rep["subSevereWind"].sum())
      # if not singleyear:
      #    plotMagnitudeDistributions(rep)
            # if "DATpoint" in df.columns:
            #    row = DATanalysis(df, row, typ)
            #    row = DATpathComparison(dats[iRep], df, row, year, plotting=True)
      noSPC = True
      if iRep in spcfreports.keys():
         repf = spcfreports[iRep]
         repf["unixTime"] = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in repf["timestamp"]]
         repf["convectiveDay"] = (pd.to_datetime(repf["unixTime"], unit="s", utc=True).sub(pd.Timedelta(hours=12)).dt.date)
         typreps = {**typreps, **{k + "SPCf": v for k, v in extractReportTypes(repf).items()}}
         row = compareNCEISPCReports(typreps["tornado"].groupby("oneTorID").first(),         typreps["tornadoSPCf"], row, "Tornado", plotting = True, prefix = "SPCprelimReportsFiltered", title="NCEI & SPC Filtered Tornado Report Comparison")
         row = compareNCEISPCReports(typreps["hail"].groupby("stormEventsReportID").first(), typreps["hailSPCf"],    row, "Hail",    plotting = True, prefix = "SPCprelimReportsFiltered", title="NCEI & SPC Filtered Hail Report Comparison")
         row = compareNCEISPCReports(typreps["wind"].groupby("stormEventsReportID").first(), typreps["windSPCf"],    row, "Wind",    plotting = True, prefix = "SPCprelimReportsFiltered", title="NCEI & SPC Filtered Wind Report Comparison")
         noSPC = False
      if iRep in spcureports.keys():
         repu = spcureports[iRep]
         repu["unixTime"] = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in repu["timestamp"]]
         repu["convectiveDay"] = (pd.to_datetime(repu["unixTime"], unit="s", utc=True).sub(pd.Timedelta(hours=12)).dt.date)
         typreps = {**typreps, **{k + "SPCu": v for k, v in extractReportTypes(repu).items()}}
         row = compareNCEISPCReports(typreps["tornado"].groupby("oneTorID").first(),         typreps["tornadoSPCu"], row, "Tornado", plotting = True, prefix = "SPCprelimReportsUnfiltered", title="NCEI & SPC Unfiltered Tornado Report Comparison")
         row = compareNCEISPCReports(typreps["hail"].groupby("stormEventsReportID").first(), typreps["hailSPCu"],    row, "Hail",    plotting = True, prefix = "SPCprelimReportsUnfiltered", title="NCEI & SPC Unfiltered Hail Report Comparison")
         row = compareNCEISPCReports(typreps["wind"].groupby("stormEventsReportID").first(), typreps["windSPCu"],    row, "Wind",    plotting = True, prefix = "SPCprelimReportsUnfiltered", title="NCEI & SPC Unfiltered Wind Report Comparison")
         noSPC = False
      if noSPC and "issuedTimeDiff" in rep.columns:
         plotLSRtiming(rep[rep["tornado"] == 1], "Tornado")
         plotLSRtiming(rep[rep["hail"] == 1], "Hail")
         plotLSRtiming(rep[rep["wind"] == 1], "Wind")
      print(row)
      # exit()
      # if iRep in warnings.keys():
      #    warn = warnings[iRep]
      #    if "DATpoint" not in rep.columns:
      #       warn["hailMagnitudeWarningMax"] = pd.to_numeric(warn["hailMagnitudeWarningMax"].replace('U', pd.NA), errors="coerce")
      #       warn["windMagnitudeWarningMax"] = pd.to_numeric(warn["windMagnitudeWarningMax"].replace('U', pd.NA), errors="coerce")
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
         for col in row.keys():
            if col not in dfo.columns:
               dfo[col] = pd.NA
         dfo.loc[len(dfo)] = row
   if iRep in dats.keys():
      dat = dats[iRep]
   # if iRep in mds.keys():
   #    md = mds[iRep]
   # if iRep in watches.keys():
   #    wtch = watches[iRep]
   # if iRep in outlooks.keys():
   #    otlk = outlooks[iRep]
   cols_zero_or_nan = df.columns[df.apply(lambda col: col.isna().all() or col.dropna().eq(0).all())]
   print(cols_zero_or_nan.tolist())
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

   # plt.rcParams["text.usetex"] = False  # MathText (default)
   # plt.rcParams.update({
   #  'font.family': 'Montserrat',
   #  'mathtext.fontset': 'custom',
   #  'mathtext.rm': 'Montserrat',
   #  'mathtext.it': 'Montserrat:italic',
   #  'mathtext.bf': 'Montserrat:bold',})
   # plt.rcParams["font.weight"] = "regular"
   # plt.rcParams["font.size"] = 20
   # plt.rcParams["axes.edgecolor"] = '#595959'       # axes spines
   # plt.rcParams["axes.labelcolor"] = '#595959'      # axis labels
   # plt.rcParams["xtick.color"] = '#595959'          # tick lines on x-axis
   # plt.rcParams["ytick.color"] = '#595959'          # tick lines on y-axis
   # plt.rcParams["xtick.labelcolor"] = '#595959'     # tick labels on x-axis
   # plt.rcParams["ytick.labelcolor"] = '#595959'     # tick labels on y-axis
   # plt.rcParams["axes.titlecolor"] = '#595959'      # title text color
   # plt.rcParams["text.color"] = '#595959'            # default text color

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

def numberformatting(x, pos):
    if x == int(x):
        return f"{x:,.0f}"     # no decimals if whole number
    else:
        return f"{x:,.2f}"     # show up to 2 decimals if needed

def plotMagnitudeDistributions(df):
   data = [df[df["tornado"] == 1].copy(), df[df["hail"] == 1].copy(), df[df["wind"] == 1].copy()]
   yearsRange = "{}-{}".format(df["beginYear"].min(), df["beginYear"].max())
   
   # Setup colors for ridges and highlights
   gc = ["#EBB7C5", "#B5EBC3", "#B7DAEB"]
   ec = ["#DB7B95", "#7BDB95", "#7BBDDB"]
   dark = ["#C24463", "#44C063", "#3C95C3"]
   xLabs = ["(E)F Rating", "Hail Size (in)", "Wind Speed (kts)"]
   titl = ["A) Tornado", "B) Hail", "C) Wind"]

   ridgeOffset, ridgeHeight = 0.60, 0.9
   # globalYears = sorted(df["beginYear"].dropna().unique())
   # posMap = {y: i for i, y in enumerate(globalYears)}
   # Group years into 5-year blocks
   minYear, maxYear = int(df["beginYear"].min()), int(df["beginYear"].max())
   yearBins = np.arange(minYear, maxYear + 5, 5)
   binLabels = ["{}–\n{}".format(y, y+4) for y in yearBins[:-1]]
   posMap = {label: i for i, label in enumerate(binLabels)}

   # Extra tall figure to prevent year labels from overlapping
   fig, axs = plt.subplots(1, 3, figsize=(20, 12))
   fig.suptitle("Magnitude Distributions", y=1.0001)
   
   for idx, ax in enumerate(axs):
      ax.set_axisbelow(True)
      
      # Shared y-limit logic for all panels
      # yMax = (len(globalYears) - 1) * ridgeOffset + ridgeHeight
      yMax = (len(binLabels) - 1) * ridgeOffset + ridgeHeight
      ax.set_ylim(-0.05 * ridgeOffset, yMax + 0.20 * ridgeOffset)

      # Dual y-axis for year labels on both sides of every plot
      # yTickPos = [i * ridgeOffset for i in range(len(globalYears))]
      yTickPos = [i * ridgeOffset for i in range(len(binLabels))]
      ax.set_yticks(yTickPos)
      # ax.set_yticklabels(globalYears, fontsize=9, color="#595959")
      ax.set_yticklabels(binLabels, fontsize=11, color="#595959", ha='left')#, ha='center', linespacing=0.8)
      ax.tick_params(axis='y', which='both', left=True, right=False, pad=30)

      if "Tornado" not in titl[idx]:
         subData = data[idx][["beginYear", "magnitude"]].replace(0, np.nan).dropna()
         xMin = float(subData["magnitude"].min()) if not subData.empty else 0.0
         xMax = float(subData["magnitude"].max()) if not subData.empty else 1.0
         ax.set_xlim(-0.01 * xMax, xMax + (0.01 * xMax))
         xVals = np.linspace(xMin, xMax, 500)
         setLabel = False

         for i, label in enumerate(binLabels[::-1]):
            startYear = yearBins[-(i+2)]
            endYear = startYear + 4
            y0 = posMap[label] * ridgeOffset
            
            # Aggregate data for the 5-year window
            s = subData.loc[(subData["beginYear"] >= startYear) & (subData["beginYear"] <= endYear), "magnitude"].to_numpy()
         # for year in globalYears[::-1]:
            # y0 = posMap[year] * ridgeOffset
            # s = subData.loc[subData["beginYear"] == year, "magnitude"].to_numpy()
            s = s[np.isfinite(s)]
            if s.size < 2:
               if s.size == 1: ax.plot([s[0]], [y0], marker="o", color=ec[idx], ms=3, zorder=3)
               continue

            # Plot markers once per hazard for the legend
            lMax = "{} - Maximum".format(titl[idx].split()[-1]) if not setLabel else None
            lMed = "{} - Median".format(titl[idx].split()[-1]) if not setLabel else None
            
            ax.plot(np.max(s), y0, marker='.', ms=4, ls='None', mfc=ec[idx], mec=ec[idx], zorder=250, label=lMax)
            ax.plot(np.median(s), y0, marker='|', ms=4, ls='None', mec=ec[idx], zorder=250, label=lMed)
            setLabel = True

            kde = gaussian_kde(s, bw_method=0.2)
            kOut = kde(xVals)
            density = (kOut / kOut.max()) * ridgeHeight if kOut.max() > 0 else kOut
            ax.fill_between(xVals, y0, y0 + density, color=gc[idx], alpha=0.75, lw=0, zorder=10)
            ax.plot(xVals, y0 + density, color=ec[idx], lw=0.9, zorder=20)

         if "Wind" in titl[idx]:
            # for year in globalYears:
            #    yearData = data[idx][data[idx]["beginYear"] == year]
            #    if yearData.empty or "magnitudeType" not in yearData.columns: continue
            #    mCounts = yearData["magnitudeType"].astype(str).str.upper().value_counts()
            for i, label in enumerate(binLabels):
               startYear = yearBins[i]
               endYear = startYear + 4
               yearSubset = data[idx][(data[idx]["beginYear"] >= startYear) & (data[idx]["beginYear"] <= endYear)]
               if yearSubset.empty or "magnitudeType" not in yearSubset.columns: continue
               
               mCounts = yearSubset["magnitudeType"].astype(str).str.upper().value_counts()
               est, msr = mCounts[mCounts.index.str.contains('E')].sum(), mCounts[mCounts.index.str.contains('M')].sum()
               
               # Check to prevent NaN ValueError if year has data but no E/M types
               if (est + msr) <= 0: continue

               # axIns = inset_axes(ax, width=0.11, height=0.11, loc="center", bbox_to_anchor=(xMax - 0.02 * (xMax - xMin), posMap[year] * ridgeOffset + 0.30), bbox_transform=ax.transData, borderpad=0)
               axIns = inset_axes(ax, width=0.5, height=0.5, loc="center", bbox_to_anchor=(xMax - 0.1 * (xMax - xMin), posMap[label] * ridgeOffset + 0.30), bbox_transform=ax.transData, borderpad=0)
               axIns.pie([est, msr], colors=[gc[idx], ec[idx]], startangle=90, wedgeprops=dict(edgecolor=dark[idx], lw=0.5))
               axIns.axis("off")
            
            # Add proxy dots for the legend
            ax.plot([], [], marker='o', ms=3, mfc=gc[idx], mec=dark[idx], ls='None', label='Wind - Estimated')
            ax.plot([], [], marker='o', ms=3, mfc=ec[idx], mec=dark[idx], ls='None', label='Wind - Measured')
      else:
         torData = data[idx].drop_duplicates(subset='oneTorID', keep='first')
         torData["maxMagnitudeAcrossSeg"] = torData["maxMagnitudeAcrossSeg"].fillna(-1)
         magColors = {'U': "#DADADA", 0: "#FAEDF1", 1: "#F4D6DF", 2: "#EEBFCC", 3: "#E7A9BA", 4: "#E192A7", 5: "#DB7B95"}
         order = 0
         setLabel = False

         # for year in globalYears[::-1]:
         #    y0 = posMap[year] * ridgeOffset
         #    vals = torData.loc[torData["beginYear"] == year, "maxMagnitudeAcrossSeg"].to_numpy()
         for i, label in enumerate(binLabels[::-1]):
            startYear = yearBins[-(i+2)]
            endYear = startYear + 4
            y0 = posMap[label] * ridgeOffset
            
            vals = torData.loc[(torData["beginYear"] >= startYear) & (torData["beginYear"] <= endYear), "maxMagnitudeAcrossSeg"].to_numpy()
            if vals.size == 0: continue
            counts, edges = np.histogram(vals, bins=np.array([-1.5, -0.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5]))
            
            maxC = counts.max() if counts.max() > 0 else 1
            heights = (counts / maxC) * ridgeHeight

            for left, width, h, efBin in zip(edges[:-1], np.diff(edges), heights, range(-1, 6)):
               if h <= 0: continue
               faceCol = magColors['U'] if efBin == -1 else magColors.get(efBin, "#CCCCCC")

               # Edge color logic
               if efBin == -1:
                  edgeCol = "#A1A1A1"                     # EF-U gray edge
               elif efBin == 5:
                  edgeCol = dark[0]                         # EF5 dark edge
               else:
                  edgeCol = magColors.get(efBin + 1, magColors['U'])  # EF0–EF4 next EF face

               xTri, yTri = [left, left + width/2, left + width], [y0, y0 + h, y0]
               ax.fill(xTri, yTri, facecolor=faceCol, alpha=0.75, zorder= 5 + order)
               ax.plot(xTri, yTri, color=edgeCol, lw=0.8, zorder= 5 + order + 0.1)
               
               # Actual mode marker placement (Tallest Triangle Peak)
               if h == heights.max() and counts.max() > 0:
                  lFreq = "Tornado - Most Frequent Rating" if not setLabel else None
                  ax.plot(left + width/2, y0 + h, marker='|', ms=4, mec=magColors[5], mew=0.8, ls='None', zorder=300, label=lFreq)
            lMax = "Tornado - Maximum Rating" if not setLabel else None            
            ax.plot(np.max(vals), y0, marker='.', ms=4, mfc=magColors[5], mec=magColors[5], ls='None', zorder=300, label=lMax)

            if not setLabel and vals.size > 0:
               setLabel = True
            order += 1
         ax.set_xlim(-1.5, 5.5)
         ax.set_xticks([-1, 0, 1, 2, 3, 4, 5])
         ax.set_xticklabels(['U', '0', '1', '2', '3', '4', '5'])
      ax.set_xlabel(xLabs[idx])
      ax.set_title(titl[idx])
      ax.grid(True, axis='x', ls="--", lw=0.8, alpha=0.2, color=gc[idx])

   # Consolidate legend from all subplots
   desiredOrder = ["Tornado - Maximum Rating",
                   "Tornado - Most Frequent Rating",
                   "Hail - Maximum",
                   "Hail - Median",
                   "Wind - Maximum",
                   "Wind - Median",
                   "Wind - Estimated",
                   "Wind - Measured"]

   # Build the unique handles/labels dictionary first
   hMap = {}
   for a in axs:
      for h, l in zip(*a.get_legend_handles_labels()):
         if l not in hMap:
            hMap[l] = h

   # Reconstruct hnd and lbl lists based on the desiredOrder
   hnd, lbl = [], []
   for labelName in desiredOrder:
      if labelName in hMap:
         hnd.append(hMap[labelName])
         lbl.append(labelName)

   fig.legend(hnd, lbl, loc='center left', bbox_to_anchor=(1.0, 0.5), fontsize=12, markerscale=4, borderpad=1.5, labelspacing=1.2)
   plt.tight_layout()
   # plt.show()
   plt.savefig("Pictures/NWSclimo/{}MagnitudeDistributions5year.pdf".format(yearsRange), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "pdf")
   plt.savefig("Pictures/NWSclimo/{}MagnitudeDistributions5year.png".format(yearsRange), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "png")
   plt.close()


def plotLSRtiming(dfncei, typ, prefix = "", dfspc = []):
   known = dfncei[dfncei["issuedTimeDiff"].notna()].copy()
   if len(dfspc) > 0:
      dfspc["issuedTimeDiff"] = (dfspc["match_issuedUnix"] - dfspc["beginUnix"]) / 60
      knownSPC = dfspc[dfspc["issuedTimeDiff"].notna()].copy()
      known = pd.concat([known, knownSPC], ignore_index=False)
   known = known[~known.index.duplicated(keep='first')]
   if known.empty:
      print("No LSR timing data available for {}.".format(typ.lower()))
      return
   yearcol = "beginYear" if "year" not in known.columns else "year"
   knownyears = range(known[yearcol].astype("int").min(), known[yearcol].astype("int").max() + 1)
   totalCount = dfncei[dfncei[yearcol].astype("int").isin(knownyears)].index.nunique()

   # known[~known.index.duplicated(keep='first')]
   unknownCount = totalCount - len(known)
   # colors = \
   # [
   #    "#C9E5F2", "#B7DAEB", "#91C9E3", "#7BBDDB", #blues
   #    "#D5F2DD", "#B5EBC3", "#91E3A7", "#7BDB95", #greens
   #    "#F2D5DD", "#EBB7C5", "#E391A7"  "#DB7B95"  #pinks
   # ]
   if typ == "Tornado":
      titl = "Time elapsed since tornadogenesis".title()
      c = "#E391A7"
      ec = "#DB7B95"
   else:
      titl = "Time elapsed since report".title()
      if typ == "Hail":
         c = "#91E3A7"
         ec = "#7BDB95"
      else:
         c = "#91C9E3"
         ec = "#7BBDDB"
   
   bins = np.array([0, 5, 10, 15, 30,
                    60, 120, 180, 360,
                    720,          # 12h
                    1440,         # 1d
                    2880,         # 2d
                    4320,         # 3d
                    10080])       # 7d
   # Keep only bins below max
   bins = bins[bins < known["issuedTimeDiff"].max()]
   bins = np.append(bins, known["issuedTimeDiff"].max())
   plt.figure(figsize=(9, 4))
   # Primary axis: histogram
   ax_hist = plt.gca()
   ax_hist.grid(True,
               which="major",
               axis='y',
               linestyle="--",
               linewidth=0.8,
               color=ec,
               alpha=0.1,
               zorder=0)
   sns.histplot(known["issuedTimeDiff"], bins=bins, kde=False, color=c, edgecolor=ec, ax=ax_hist)
   ax_hist.set_xlabel(titl)

   ax_hist.set_ylabel("Count")
   ax_hist.yaxis.set_major_formatter(FuncFormatter(numberformatting))
   ax_hist.set_xscale("log")

   # Secondary axis: ECDF
   ax_ecdf = ax_hist.twinx()  # shares x-axis
   sns.ecdfplot(known["issuedTimeDiff"], color=ec, linewidth=1, ax=ax_ecdf)
   ax_ecdf.set_ylabel("Cumulative Fraction")
   ax_ecdf.set_ylim(0, 1)  # fraction from 0 to 1
   # ax_ecdf.set_xscale("log")
   ax_hist.minorticks_off()

   plt.title("{} Reporting Timeline\nn = {:,}".format(typ, len(known["issuedTimeDiff"])))

   def time_formatter(x, pos):
      if x < 60:
         return f"{int(x)} min"
      elif x < 1440:
         return f"{x/60:.0f} h"
      else:
         return f"{x/1440:.0f} d"

   ax_hist.xaxis.set_major_formatter(FuncFormatter(time_formatter))
   # ax_hist.set_xticks([1, 2, 5, 10, 30, 60, 180, 360, 720, 1440, 2880, 4320, 10080, 20160])
   # ax_hist.set_xlim(0, known["issuedTimeDiff"].max())

   plt.text(0.01, 0.98,
            "Unknown (No LSR): {:,} ({:.1%})".format(unknownCount, unknownCount/totalCount),
            ha="left", va="top",
            transform=ax_hist.transAxes,
            fontsize=10,
            bbox=dict(facecolor="white", alpha=0.7, edgecolor="none"))
   plt.tight_layout()
   yearstr = "{}".format(knownyears[0])
   if len(knownyears) > 1:
      yearstr += "-{}".format(knownyears[-1])
   
   plt.savefig("Pictures/NWSclimo/{}_{}{}ReportIssuanceTiming.pdf".format(yearstr, prefix, typ), bbox_inches="tight", pad_inches=0.2, dpi=1200, transparent=True, format="pdf")
   plt.savefig("Pictures/NWSclimo/{}_{}{}ReportIssuanceTiming.png".format(yearstr, prefix, typ), bbox_inches="tight", pad_inches=0.2, dpi=1200, transparent=True, format="png")

   # plt.show()
   plt.close()
   return

def circlePlot(counts, cmap, typ, hourormonth, ax=None):
   if counts.empty:
      return
   
   if ax is None:
      fig, ax = plt.subplots(figsize=(8, 8), subplot_kw={"projection": "polar"})

   ran = range(24) if "Hour" in hourormonth else range(1, 13)
   years = counts["beginYear"].unique()
   full = pd.DataFrame([(y, h) for y in years for h in ran], columns=["beginYear", hourormonth])
   counts = full.merge(counts, on=["beginYear", hourormonth], how="left")
   counts["count"] = counts["count"].fillna(0)
   counts["year_total"] = (counts.groupby("beginYear")["count"].transform("sum"))
   counts = counts[counts["year_total"] > 3].copy()
   counts["count_norm"] = counts["count"] / counts["year_total"]
   # extremes = counts[counts["count_norm"] >= 0.3].copy()
   # if not extremes.empty:
   #    print("\n--- {} extreme fractions (>= {}) in {} ---".format(typ, 0.3, hourormonth))
   #    print(extremes[["beginYear", hourormonth, "count", "year_total", "count_norm"]].sort_values("count_norm", ascending=False).to_string(index=False))

   theta = 2 * np.pi * counts[hourormonth] / 24 if "Hour" in hourormonth else 2 * np.pi * (counts[hourormonth] - 1) / 12
   yearmin = counts["beginYear"].min()
   r = counts["beginYear"] - yearmin + 1

   sc = ax.scatter(
      theta,
      r,
      c=counts["count_norm"],
      cmap=cmap,
      s=counts["count_norm"] * 1000,
      alpha=0.75)

   ax.set_theta_zero_location("N")
   ax.set_theta_direction(-1) 
   
   cbar = ax.figure.colorbar(sc, ax=ax, pad=0.16, orientation="horizontal")

   years = np.sort(counts["beginYear"].unique())
   if len(years) > 0:
      years_5 = years[years % 5 == 0]
      if len(years_5) > 0:
         r_vals = years_5 - yearmin + 1
         ax.set_rticks(r_vals)
         ax.set_yticklabels([str(int(y)) for y in years_5])
   ax.set_title("{}".format(typ), pad=20)
   if "Hour" in hourormonth:
      ax.set_thetagrids(np.arange(0, 360, 15), labels=range(24))
      ax.set_xlabel("Hour (local)", labelpad=10)
      cbar.set_label("{} fraction per local hour".format(typ.capitalize()))
   else:
      ax.set_xticks(np.linspace(0, 2*np.pi, 12, endpoint=False))
      ax.set_xticklabels(["Jan","Feb","Mar","Apr","May","Jun",
                        "Jul","Aug","Sep","Oct","Nov","Dec"])
      ax.set_xlabel("Month", labelpad=10)
      cbar.set_label("{} fraction per month".format(typ.capitalize()))

   ax.set_rlabel_position(0)
   ax.tick_params(axis='y', labelsize=8)

   return ax

# def circlePlot(counts, cmap, typ, hourormonth):
#    if counts.empty:
#       return
#    # create full 24-hour index
#    ran = range(24) if "Hour" in hourormonth else range(1, 13)
#    full = pd.DataFrame({hourormonth: ran})

#    # merge with your counts
#    counts = full.merge(counts, on=hourormonth, how="left")

#    # fill missing hours with zero
#    counts["count"] = counts["count"].fillna(0)
   
#    counts["year_total"] = (counts.groupby("beginYear")["count"].transform("sum"))
#    counts["count_norm"] = counts["count"] / counts["year_total"]
#    # angle: mapped to 0–2π
#    theta = 2 * np.pi * counts[hourormonth] / 24 if "Hour" in hourormonth else 2 * np.pi * (counts[hourormonth] - 1) / 12

#    # radius: make years continuous for a spiral
#    yearmin = counts["beginYear"].min()
#    yearsstr = "{}-{}".format(int(yearmin), int(counts["beginYear"].max()))
#    r = counts["beginYear"] - yearmin + 1
#    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw={"projection": "polar"})

#    sc = ax.scatter(
#       theta,
#       r,
#       c=counts["count_norm"],
#       cmap=cmap,
#       s=counts["count_norm"] * 1000,   # size reflects count
#       alpha=0.75)

#    ax.set_theta_zero_location("N")
#    ax.set_theta_direction(-1)        # clockwise like a clock
#    years = np.sort(counts["beginYear"].unique())
#    cbar = plt.colorbar(sc, ax=ax, pad=0.1, orientation="horizontal")

#    if len(years) > 0:
#       years_5 = years[years % 5 == 0]
#       if len(years_5) > 0:
#          r_vals = years_5 - yearmin + 1
#          ax.set_rticks(r_vals)
#          ax.set_yticklabels([str(int(y)) for y in years_5])
#    if "Hour" in hourormonth:
#       ax.set_thetagrids(np.arange(0, 360, 15),labels=range(24))
#       ax.set_xlabel("Hour (local)", labelpad=10)
#       ax.set_title("{} Normalized Hourly Distribution of {} per Year".format(yearsstr, typ), pad=20)
#       cbar.set_label("{} fraction per local hour".format(typ.capitalize()))
#       typ = "HourlyCount" + typ
#    else:
#       ax.set_xticks(np.linspace(0, 2*np.pi, 12, endpoint=False))
#       ax.set_xticklabels(["Jan","Feb","Mar","Apr","May","Jun",
#                         "Jul","Aug","Sep","Oct","Nov","Dec"])
#       ax.set_xlabel("Month", labelpad=10)
#       ax.set_title("{} Normalized Monthly Distribution of {} per Year".format(yearsstr, typ), pad=20)
#       cbar.set_label("{} fraction per month".format(typ.capitalize()))
#       typ = "MonthlyCount" + typ

#    ax.set_rlabel_position(0)
#    ax.tick_params(axis='y', labelsize=8)

#    plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_Normalized{}.pdf".format(yearsstr, typ.replace(' ', '')), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "pdf")
#    plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_Normalized{}.png".format(yearsstr, typ.replace(' ', '')), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "png")
#    # plt.show()

#    plt.close()

def directionAnalysis(rep, typ, year):
   print("Plotting direction and stats for {}".format(typ))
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
   groups = ['U' if g == -1 else g for g in groups]  # replace -1 with 'U'
   colors = {-1 : "#DADADA", 'U' : "#DADADA", 0 : "#FAEDF1", 1 : "#F4D6DF", 2 : "#EEBFCC", 3 : "#E7A9BA", 4 : "#E192A7", 5 : "#DB7B95"}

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
         color=colors[group],
         edgecolor='#595959',
         linewidth=0,
         alpha=0.85,
         label=str(group),
         hatch=hatchPattern
      )
      bottom += stackedCounts[iGroup]

   # Outline for total height
   totalHeight = stackedCounts.sum(axis=0)
   ax.bar(bins[:-1],
          totalHeight,
          width=width,
          bottom=0,
          fill=False,
          edgecolor='#595959',
          linewidth=0.4)

   # Polar plot formatting
   ax.set_theta_zero_location('N')
   ax.set_theta_direction(-1)
   ax.set_axisbelow(True)
   ax.set_title("Directions by (E)F-Scale ({:,} tornadoes)".format(len(repNonZero)))
   ax.set_xticks(np.radians(np.arange(0, 360, 45)))
   ax.set_xticklabels(compassLabels)
   ax.set_rlabel_position(235)

   # Legend
   ax.legend(title="Rating", bbox_to_anchor=(0.5, -0.07), loc='upper center', ncol=len(groups))

   # Set uniform radial limit
   rMax = stackedCounts.sum(axis=0).max() * 1.05
   ax.set_ylim(0, rMax)

   # Bottom-centered text for zero-length tornadoes
   fig.text(0.5, 0.09,
            "Number of tornadoes recorded as points = {:,}".format(numZero),
            ha='center',
            va='center',
            fontsize=10,
            color='#595959')

   plt.tight_layout()
   plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_{}PathDirection.pdf".format(year, typ), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "pdf")
   plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_{}PathDirection.png".format(year, typ), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "png")
   plt.close()

   EForder = ['U', '0', '1', '2', '3', '4', '5']
   EFcolors = ["#DADADA", "#FAEDF1","#F4D6DF","#EEBFCC","#E7A9BA","#E192A7","#DB7B95"]
   EFedgeColors = ["#B9B9B9","#F4D6DF","#EEBFCC","#E7A9BA","#E192A7","#DB7B95", "#D4607F"]
   EFedgeColors2 = ["#7E7E7E", "#CC456A"]
   EFpalette = dict(zip(EForder, EFcolors))

   repNonZero["maxMagnitudeAcrossSeg"] = repNonZero["maxMagnitudeAcrossSeg"].replace(-1, 'U').astype(str)
   # print(repNonZero.groupby("maxMagnitudeAcrossSeg", observed=True).size().reindex(EForder, fill_value=0))
   repNonZero["maxTornadoWidth"] = 0.001 * repNonZero["maxTornadoWidth"]
   repNonZero["totalTornadoLength"] = 0.001 * repNonZero["totalTornadoLength"]
   # repNonZero = repNonZero[(repNonZero["totalDurationMin"] != 0) & (repNonZero["totalDurationMin"] < 300)]
   # repNonZero = repNonZero[abs(repNonZero["totalTornadoLength"] - repNonZero["tornadoLengthLinear"]) < 100]
   # repNonZero = repNonZero[repNonZero["tornadoAvgSpeed"] < 150]
   minyear = repNonZero["beginYear"].min()
   fig, axes = plt.subplots(2, 2, figsize=(10,10))
   
   axes = axes.flatten()
   lenlimit = ((repNonZero["totalTornadoLength"] < 300) & (abs(repNonZero["totalTornadoLength"] - repNonZero["tornadoLengthLinear"]) < 30))
   durlimit = (repNonZero["totalDurationMin"] < 240 if minyear > 2005 else ((repNonZero["totalDurationMin"] < 240) & (repNonZero["totalDurationMin"] != 0)))
   filteredData = [repNonZero[durlimit],
                   repNonZero[((repNonZero["tornadoAvgSpeed"] - repNonZero["tornadoAvgSpeedLinear"]) < 15) & (repNonZero["tornadoAvgSpeed"] < 70) & lenlimit & durlimit],
                   repNonZero[lenlimit],
                   repNonZero[repNonZero["maxTornadoWidth"].notna()]]
   # test = repNonZero[((repNonZero["tornadoAvgSpeed"] - repNonZero["tornadoAvgSpeedLinear"]) < 15) & lenlimit & durlimit].copy()
   # with pd.option_context('display.max_rows', None):
   # print(len(repNonZero[(repNonZero["tornadoAvgSpeed"] > 70)]))#[["beginTimestamp", "tornadoAvgSpeedLinear", "tornadoAvgSpeed"]])
   ydata = ["totalDurationMin", "tornadoAvgSpeed", "totalTornadoLength", "maxTornadoWidth"]
   titles = ["i) Tornado Duration", "ii) Tornado Average Speed", "iii) Tornado Path Length", "iv) Tornado Maximum Width"]
   twoax = [-1, 2.23694, 0.621371, 0.621371]
   ylabels = ["Time (min)", "Speed (m/s)", "Length (km)", "Width (km)"]
   twoaxlabels = ["", "Speed (mph)", "Length (mi)", "Width (mi)"]

   # counts = repNonZero.groupby("maxMagnitudeAcrossSeg", observed=True).size().reindex(EForder, fill_value=0)
   counts = repNonZero.groupby("maxMagnitudeAcrossSeg", observed=True).size().reindex(EForder, fill_value=0)
   for idx, ax in enumerate(axes):
      dataToUse = filteredData[idx].copy()
      # datatouse = datatouse.groupby("maxMagnitudeAcrossSeg", group_keys=False).apply(lambda x: x[(x[ydata[idx]] >= x[ydata[idx]].mean() - 3*x[ydata[idx]].std()) & (x[ydata[idx]] <= x[ydata[idx]].mean() + 3*x[ydata[idx]].std())])
      counts = dataToUse.groupby("maxMagnitudeAcrossSeg", observed=True).size().reindex(EForder, fill_value=0)
      if counts['U'] < 10:
         EFedgeColors = EFedgeColors[1:]
      # print(pd.to_numeric((dataToUse[ydata[idx]]), errors="coerce").describe())
      # datatouse = repNonZero.mask(np.abs((repNonZero[ydata[idx]] - repNonZero[ydata[idx]].mean())/repNonZero[ydata[idx]].std(ddof=0)) > 0.002).copy()

      small_groups = counts[counts < 10].index
      large_groups = counts[counts >= 10].index

      # Plot violins only for large groups
      sns.violinplot(
         data=dataToUse[dataToUse["maxMagnitudeAcrossSeg"].isin(large_groups)],
         x="maxMagnitudeAcrossSeg",
         y=ydata[idx],
         order=EForder,
         ax=ax,
         palette=EFpalette,
         hue="maxMagnitudeAcrossSeg",
         linecolor="#CC456A",
         bw_method=0.2,
         cut=0,
         alpha=1,
         saturation=1,
         legend=False
      )

      # Plot individual points for small groups
      sns.stripplot(data=dataToUse[dataToUse["maxMagnitudeAcrossSeg"].isin(small_groups)],
                    x="maxMagnitudeAcrossSeg",
                    y=ydata[idx],
                    order=EForder,
                    ax=ax,
                    color="#DB7B95",
                    size=3,
                    jitter = False)
      # sns.violinplot(data=dataToUse, x="maxMagnitudeAcrossSeg", y=ydata[idx], order=EForder, ax=ax, palette=EFpalette, linecolor="#CC456A", bw_method=0.2, cut=0, alpha=1, saturation=1, legend=False)
      ax.set_title(titles[idx])
      ax.set_ylabel(ylabels[idx])
      ax.set_xlabel("")
      ax.set_axisbelow(True)
      ax.grid(True,
              which="major",
              axis='y',
              linestyle="--",
              linewidth=0.8,
              color="#CC456A",
              alpha=0.1,
              zorder=0)
      if twoax[idx] != -1:
         ax2 = ax.twinx()
         ymin, ymax = ax.get_ylim()
         ax2.set_ylim(ymin * twoax[idx], ymax * twoax[idx])
         ax2.set_ylabel(twoaxlabels[idx])
      ticks = ax.get_xticks()
      ax.set_xticks(ticks)
      xlabels = ax.get_xticklabels()
      for i, label in enumerate(xlabels):
         group = label.get_text()
         count = counts[group]
         ax.text(i,
                 0.03,
                 "{:,}".format(count),
                 transform=ax.get_xaxis_transform(),
                 ha="center",
                 va="top",
                 fontsize=8)
      n_violins = len(large_groups)
      for i in range(n_violins):
         ax.collections[i].set_edgecolor(EFedgeColors[i])
      # for i, v in enumerate(ax.collections):
      #    v.set_edgecolor(EFedgeColors[i])
      if counts['U'] > 0:
         for line in ax.lines:
            # Get the x-coordinate of the line. 
            # Since these are vertical lines, xdata is usually an array like [0, 0]
            x_coords = line.get_xdata()
            if len(x_coords) > 0:
               # Round the x-coordinate to the nearest integer to get the bin index
               bin_idx = int(round(x_coords[0]))
               # Apply the color if the index exists in our map
               if bin_idx > 0:
                  line.set_color(EFedgeColors2[1])
               else:
                  line.set_color(EFedgeColors2[0])
      else:
         EFedgeColors = ["#B9B9B9","#F4D6DF","#EEBFCC","#E7A9BA","#E192A7","#DB7B95", "#D4607F"]
      if idx == 3:
         ax.set_yticks([1, 2, 3, 4])
   fig.suptitle("B) {}".format(year))
   fig.supxlabel("(E)F Rating")

   plt.tight_layout()
   plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_{}PathStats.pdf".format(year, typ), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "pdf")
   plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_{}PathStats.png".format(year, typ), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "png")
   # plt.show()
   plt.close()

def extractReportTypes(rep):
   typreps = {}
   for typ in ["tornado", "hail", "wind"]:
      name = "allTornado" if typ == "tornado" else typ
      data = rep[rep["severeType"] == typ.capitalize()].copy()
      if not data.empty:
         typreps[name] = data
         if typ == "tornado":
            typreps[typ]          = typreps[name][typreps[name]["spout"] == 0].copy()
            typreps["spout"]      = typreps[name][typreps[name]["spout"] == 1].copy()
            typreps["waterspout"] = typreps["spout"][typreps["spout"]["type"].str.lower().str.contains("water", na=False)]
            typreps["landspout"]  = typreps["spout"][typreps["spout"]["type"].str.lower().str.contains("land", na=False)]
   return typreps

# -------------------------------
# Matching function
# -------------------------------
def matchReports(row, otherDf, maxTimeDiff = 3600, maxDistanceKm = 10):
   candidates = otherDf[abs(otherDf["unixTime"] - row["beginUnix"]) <= maxTimeDiff]
   if candidates.empty:
      return pd.Series([np.nan]*len(otherDf.columns), index=otherDf.columns)

   candidates = candidates.copy()
   candidates["distanceKm"] = candidates.apply(
      lambda x: haversine(row["beginLatitude"], row["beginLongitude"], x["latitude"], x["longitude"]),
      axis=1
   )

   candidates = candidates[candidates["distanceKm"] <= maxDistanceKm]
   if candidates.empty:
      return pd.Series([np.nan]*len(otherDf.columns), index=otherDf.columns)

   return candidates.loc[candidates["distanceKm"].idxmin()]

# -------------------------------
# Comparison + plotting function
# -------------------------------
def compareNCEISPCReports(dfncei, dfspc, inputrow, typ, plotting = False, prefix = "", title = "NCEI & SPC Tornado Report Comparison"):
   minyear = dfspc["year"].min()
   maxyear = dfspc["year"].max()
   if maxyear != minyear:   
      spcyears = "{}-{}_".format(minyear, maxyear)
   else:
      spcyears = "{}_".format(maxyear)
   yearcol = "beginYear" if "year" not in dfncei.columns else "year"
   dfncei = dfncei[dfncei[yearcol].isin(range(minyear, maxyear + 1))].copy()
   dfspc["indexID"] = dfspc.index
   matches = dfncei.apply(lambda row: matchReports(row, dfspc), axis=1)
   matches = matches.add_prefix('match_')

   matchedDf = pd.concat([dfncei, matches], axis=1)
   title = spcyears[:-1] + ' ' + title + "\nn$_{{\\text{{NCEI}}}}$ = {:,}   –   n$_{{\\text{{SPC}}}}$ = {:,}".format(len(dfncei), len(dfspc))

   # Compute differences for matched reports
   matchedDf["timeDiffSec"] = abs(matchedDf["beginUnix"] - matchedDf["match_unixTime"])
   matchedDf["distanceDiffKm"] = matchedDf.apply(lambda row: haversine(row["beginLatitude"], row["beginLongitude"], row["match_latitude"], row["match_longitude"])
                                 if pd.notnull(row["match_latitude"]) else np.nan, axis=1)
   matchedDf["timeDiffMin"] = matchedDf["timeDiffSec"] / 60
   matchedDf["timeBiasMin"] = (matchedDf["beginUnix"] - matchedDf["match_unixTime"]) / 60
   matchedDf["latBias"]     = matchedDf["beginLatitude"]  - matchedDf["match_latitude"]
   matchedDf["lonBias"]     = matchedDf["beginLongitude"] - matchedDf["match_longitude"]

   # Calculate exact matches (<1 km & <5 min)
   distanceThreshKm = 1.0
   timeThreshSec = 300
   exactMatches = matchedDf[(matchedDf["distanceDiffKm"] <= distanceThreshKm) & (matchedDf["timeDiffSec"] <= timeThreshSec)]
   # print(exactMatches)
   # print(matchedDf)
   numExactMatches = len(exactMatches)
   nummatchedDf = len(matchedDf.dropna(subset=["timeDiffMin", "distanceDiffKm"]))
   inputrow["num{}Match1hr10km{}".format(typ, prefix)] = nummatchedDf
   inputrow["num{}Match5min1km{}".format(typ, prefix)] = numExactMatches
   print(f"Number of matches: {nummatchedDf}")
   print(f"Number of exact matches (<=1 km & <=5 min): {numExactMatches}")
   print("Number of NCEI {}: {}".format(typ, len(dfncei)))
   print("Number of SPC {}: {}".format(typ, len(dfspc)))
   dfspcnonmatch  = dfspc[~dfspc["indexID"].isin(exactMatches["match_indexID"])]
   dfnceinonmatch = dfncei[~dfncei.index.isin(exactMatches.index)]
   print("Number of unmatched NCEI {} reports: {}".format(typ, len(dfnceinonmatch)))
   print("Number of unmatched SPC {} reports: {}".format(typ, len(dfspcnonmatch)))

   if plotting:
      plotNCEISPCdiff(title, matchedDf, dfnceinonmatch, dfspcnonmatch, exactMatches, typ, prefix, spcyears)
      plotLSRtiming(dfncei, typ.capitalize(), prefix, dfspc = matchedDf)
   return inputrow

def plotNCEISPCdiff(title, matchedDf, dfnceinonmatch, dfspcnonmatch, exactMatches, typ, prefix, spcyears):
   # -------------------------------
   # Set up figure with 1x3 subplots
   # -------------------------------
   fig, axs = plt.subplots(1, 3, figsize=(18, 5.5))
   fig.suptitle(title)
   axs[0].set_xlim(0, 60)
   axs[1].set_xlim(0, 10)

   ax = axs[0]
   tplot = matchedDf["timeDiffMin"].dropna().copy()
   sns.histplot(tplot[tplot != 0],
                  bins=np.arange(0, 61, 5),
                  stat="count",
                  color='#E391A7',
                  edgecolor='#DB7B95',
                  alpha=0.7,
                  ax=ax)
   ax.yaxis.set_major_formatter(FuncFormatter(numberformatting))

   ax.set_xlim(0, 60)
   for patch in ax.patches:
      height = patch.get_height()
      if height > 0:
         ax.text(patch.get_x() + patch.get_width() / 2,
                  height,
                  "{:,}".format(int(height)),
                  ha='center',
                  va='bottom',
                  fontsize=8)
   ax.text(0.98, 0.98, "No time difference: {:,} ({:.1%})".format((tplot == 0).sum(), (tplot == 0).sum()/len(tplot)),
            ha="right", va="top",
            transform=ax.transAxes,
            fontsize=10,
            bbox=dict(facecolor="white", alpha=0.7, edgecolor="none"))
   ax.set_xlabel("Time Difference (min)")
   ax.set_ylabel("Number of Matches")
   ax.set_title("A) Distribution of Time Differences (n = {:,})".format(matchedDf["timeDiffMin"].dropna().shape[0]))
   ax = axs[1]
   dplot = matchedDf["distanceDiffKm"].dropna().copy()
   sns.histplot(dplot[dplot != 0],
                  bins=np.arange(0, 11, 1),
                  stat="count",
                  color='#91C9E3',
                  edgecolor='#7BBDDB',
                  alpha=0.7,
                  ax=ax)
   ax.yaxis.set_major_formatter(FuncFormatter(numberformatting))
   ax.set_xlim(0, 10)
   for patch in ax.patches:
      height = patch.get_height()
      if height > 0:
         ax.text(patch.get_x() + patch.get_width() / 2,
                  height,
                  "{:,}".format(int(height)),
                  ha='center',
                  va='bottom',
                  fontsize=8)
   ax.text(0.98, 0.98, "No distance difference: {:,} ({:.1%})".format((dplot == 0).sum(), (dplot == 0).sum()/len(dplot)),
            ha="right", va="top",
            transform=ax.transAxes,
            fontsize=10,
            bbox=dict(facecolor="white", alpha=0.7, edgecolor="none"))
   ax.set_xlabel("Distance Difference (km)")
   ax.set_ylabel("Number of Matches")
   ax.set_title("B) Distribution of Distance Differences (n = {:,})".format(matchedDf["distanceDiffKm"].dropna().shape[0]))

   # biasDf = matchedDf[["timeBiasMin", "latBias", "lonBias"]]

   # # Melt into long format for seaborn
   # biasLong = biasDf.reset_index().melt(value_vars=["timeBiasMin", "latBias", "lonBias"],
   #                                        var_name="biasType",
   #                                        value_name="value")
   # 
   # # Split the datasets for the two axes
   # timeData = biasLong[(biasLong["biasType"] == "timeBiasMin")]
   # timeData = timeData[timeData["value"] != 0]
   # degData  = biasLong[biasLong["biasType"].isin(["latBias", "lonBias"])]
   # degData  = degData[degData["value"] != 0]
   # latData = biasLong[(biasLong["biasType"] == "latBias")]
   # latData = latData[latData["value"] != 0]
   # lonData = biasLong[(biasLong["biasType"] == "lonBias")]
   # lonData = lonData[lonData["value"] != 0]

   # # --- Plot ---
   # ax = axs[2]
   # ax2 = ax.twinx()
   # ax.set_axisbelow(True)
   # ax2.set_axisbelow(True)
   # tc = "#EBB7C5"
   # tec = "#DB7B95"
   # dc = "#B7DAEB"
   # dec = "#7BBDDB"
   # ax.axhline(0, color="#595959", linewidth=0.8, linestyle="--", zorder=1, alpha=0.4)
   # ax.grid(True,
   #          which="major",
   #          axis='y',
   #          linestyle="--",
   #          linewidth=0.8,
   #          color=tc,
   #          alpha=0.2,
   #          zorder=0)

   # ax.set_xticks(np.arange(3))
   # ax.set_xlabel("Bias Type")
   # ax.set_xticklabels(["Time Bias (min)", "Latitude Bias (°)", "Longitude Bias (°)"])

   # # Left y-axis → time bias violin
   # sns.violinplot(
   #    data=timeData,
   #    x="biasType",
   #    y="value",
   #    ax=ax,
   #    color=tc,
   #    linecolor=tec,
   #    linewidth=0.8, bw_method=0.2, cut=0, alpha=1, saturation=1, zorder=2)
   # ax.set_ylabel("Time Bias (min)", color = '#595959')

   # ax.tick_params(axis='y', labelcolor="#9C6271")

   # ax2.set_ylabel("Location Bias (°)", color = '#595959')
   # ax2.tick_params(axis='y', labelcolor="#638A9C")
   # 
   # sns.violinplot(data=latData,
   #                x="biasType",
   #                y="value",
   #                ax=ax2,
   #                color=dc,
   #                linecolor=dec,
   #                linewidth=0.8, bw_method=0.2, cut=0, alpha=1, saturation=1, zorder=2)
   # sns.violinplot(data=lonData,
   #                x="biasType",
   #                y="value",
   #                ax=ax2,
   #                color=dc,
   #                linecolor=dec,
   #                linewidth=0.8, bw_method=0.2, cut=0, alpha=1, saturation=1, zorder=2)
   # ax2.set_ylabel("Location Bias (°)", color = '#595959')
   # ax2.tick_params(axis='y', labelcolor="#638A9C")

   # tmax = biasDf["timeBiasMin"].abs().max()
   # dmax = biasDf[["latBias", "lonBias"]].abs().max().max()

   # ax.set_ylim(-tmax-5, tmax+5)
   # ax2.set_ylim(-dmax-0.01, dmax+0.01)

   # ax.set_title("C) Bias Comparison: Time and Location (NCEI - SPC)")
   # allCounts = biasLong[biasLong["value"] != 0].groupby("biasType")["value"].count()

   # for i, label in enumerate(["timeBiasMin", "latBias", "lonBias"]):
   #    ax.text(i,
   #             0.03,
   #             "{:,}".format(allCounts.get(label, 0)),
   #             transform=ax.get_xaxis_transform(),
   #             ha="center",
   #             va="top",
   #             fontsize=8)
   # 
   # # Draw blue grid manually on base axis at twin y-ticks
   # ax2_yticks = ax2.get_yticks()
   # ax_ylim = ax.get_ylim()
   # ax2_ylim = ax2.get_ylim()

   # for y in ax2_yticks:
   #    # Map twin y-axis tick to base axis coordinate
   #    y_on_ax = ax_ylim[0] + (y - ax2_ylim[0]) / (ax2_ylim[1] - ax2_ylim[0]) * (ax_ylim[1] - ax_ylim[0])
   #    ax.axhline(y=y_on_ax, color=dc, linestyle="--", linewidth=0.8, alpha=0.2, zorder=0)

   def count_outside(df):
      return len(df[~(df["beginLatitude"].between(25, 49.5) & df["beginLongitude"].between(-125, -67))])
   n1_out = count_outside(dfnceinonmatch)
   ax = axs[2]
   ax.scatter(exactMatches["beginLongitude"], exactMatches["beginLatitude"],
                  c="#967BDB", label="Exact Matches (n = {:,})".format(len(exactMatches)),
                  alpha=0.5, s=3)
   ax.scatter(dfspcnonmatch["longitude"], dfspcnonmatch["latitude"], c="#DB7B95",
                  marker='v', label="SPC Non-Matches (n = {:,})".format(len(dfspcnonmatch)), alpha=0.5, s=2)
   ax.scatter(dfnceinonmatch["beginLongitude"], dfnceinonmatch["beginLatitude"], c="#7BBDDB",
                  marker='^', label="NCEI Non-Matches (n = {:,})".format(len(dfnceinonmatch)), alpha=0.5, s=2)
   # --- Set the CONUS map bounds ---
   ax.set_xlim(-126, -66)
   ax.set_ylim(25, 50)

   # Title with number of points off-map
   ax.set_title("C) CONUS {} Locations (NCEI off-map: {})".format(typ, n1_out))

   ax.set_xlabel("Longitude (°)")
   ax.set_ylabel("Latitude (°)")
   handles, labels = ax.get_legend_handles_labels()
   ax.legend(handles[::-1], labels[::-1], loc="lower left", markerscale=2)
   plt.tight_layout()
   # plt.show()
   plt.savefig("Pictures/NWSclimo/{}{}{}ReportDifferences.pdf".format(spcyears, prefix, typ), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "pdf")
   plt.savefig("Pictures/NWSclimo/{}{}{}ReportDifferences.png".format(spcyears, prefix, typ), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "png")
   plt.close()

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
   dfDAT = dfDAT[~dfDAT["efscale"].isin(["TSTM/Wind','N/A','UNKNOWN','Tropical','Other"])]
   dfDAT["windspeed"] = pd.to_numeric(dfDAT["windspeed"], errors="coerce")
   dfRep["pathLength"] = dfRep["totalTornadoLength"] * 0.621371
   dfRep["width"] = dfRep["maxTornadoWidth"] * 0.0009144
   bytor = dfDAT.groupby("tornadoID")
   dfRep["DATpathGeometry"] = dfRep["DATpathGeometry"].apply(lambda s: [p.strip() for p in s.split(";;")] if pd.notna(s) else s)
   # dfRep["DATpathGeometry"] = (dfRep["DATpathGeometry"].dropna().apply(lambda s: [p.strip() for p in s.split(";;")]))
   dfExploded = dfRep[["oneTorID', 'DATpathGeometry"]].explode('DATpathGeometry')
   mask = dfExploded["DATpathGeometry"].notna()
   dfExploded = pd.concat([dfExploded[~mask], dfExploded[mask].drop_duplicates(subset=["oneTorID', 'DATpathGeometry"])], ignore_index=True)
   DATgrouped = dfExploded.groupby('oneTorID')["DATpathGeometry"].apply(list).reset_index()
   firstPaths = DATgrouped[["oneTorID"]].copy()
   firstPaths["DAT Paths Coordinates"] = [combineDATpaths(geom) if pd.notnull(geom).all() else None for geom in DATgrouped["DATpathGeometry"]]
   DATstats = [(pathLength(geom), tortuosity(geom), geom) if geom is not None else (np.nan, np.nan, None) for geom in firstPaths["DAT Paths Coordinates"]]
   firstPaths["Path Length - DAT Paths"], firstPaths["Tortuosity - DAT Paths"], firstPaths["DAT Paths Coordinates"] = zip(*DATstats)
   pathGeom = [prepPathGeometry(removeConsecutiveDuplicates(p)) if p is not None and len(p) >= 2 else None for p in firstPaths["DAT Paths Coordinates"]]
   firstPaths["dfRep_points"] = [dfRep[dfRep["oneTorID"] == id].sort_values(by=["unixTime', 'segmentNumber"])[["latitude", "longitude", "beginLatitude", "beginLongitude", "endLatitude", "endLongitude", "pathLength", "maxMagnitudeAcrossSeg", "width"]] for id in firstPaths["oneTorID"]]
   repCoords = [(lambda a: pd.DataFrame(a, columns=["lon', 'lat"]).drop_duplicates(keep='first').to_numpy())
                  (r[["beginLongitude', 'beginLatitude', 'endLongitude', 'endLatitude"]].dropna().to_numpy().reshape(-1, 2, 2).reshape(-1, 2))
                  for r in firstPaths["dfRep_points"]]
   repStats = [(pathLength(geom), tortuosity(geom), geom) if geom is not None else (np.nan, np.nan, None) for geom in repCoords]
   
   print("Calculating Fréchet Distance - Reports & DAT Paths:")
   # firstPaths["Fréchet Distance - Reports & DAT Paths"] = [frechetDistance(p, l) if p is not None else np.nan for p, l in zip(tqdm(firstPaths["DAT Paths Coordinates"]), firstPaths["Reports Coordinates"])]
   firstPaths["Fréchet Distance - Reports & DAT Paths"] = pd.NA
   firstPaths["Path Length - Reports"], firstPaths["Tortuosity - Reports"], firstPaths["Reports Coordinates"] = zip(*repStats)
   firstPaths["DAT points"]          = [bytor.get_group(id)[["lon','lat"]] if id in bytor.groups else [] for id in firstPaths["oneTorID"]]
   firstPaths["DAT point rating"]    = [bytor.get_group(id)["efscale"].tolist() if id in bytor.groups else [] for id in firstPaths["oneTorID"]]
   firstPaths["DAT point windspeed"] = [bytor.get_group(id)["windspeed"].tolist() if id in bytor.groups else [] for id in firstPaths["oneTorID"]]
   firstPaths["side_results"]        = [[] if pts is None or len(pts) == 0 or geom is None else sideOfPathPrepped(pts[["lon','lat"]].to_numpy(), *geom) for geom, pts in zip(pathGeom, firstPaths["DAT points"])]
   firstPaths["pathLength"]          = [r["pathLength"].iloc[0] for r in firstPaths["dfRep_points"]]
   firstPaths["pathWidth"]           = [r["width"].iloc[0] for r in firstPaths["dfRep_points"]]
   firstPaths["DATpathLength"]         = [0.621371 * dfRep[dfRep["oneTorID"] == id]["DATpathMaxLength"].iloc[0] for id in firstPaths["oneTorID"]]
   widthDATpath = [0.0009144 * dfRep[dfRep["oneTorID"] == id]["DATpathMaxWidth"].iloc[0] for id in firstPaths["oneTorID"]]
   firstPaths["DATpathWidth"] = widthDATpath
   firstPaths["maxPathWidth"] = [d if d != 0 else p for d, p in zip(widthDATpath, firstPaths["pathWidth"])]
   firstPaths["maxMagnitudeAcrossSeg"] = [-1 if r["maxMagnitudeAcrossSeg"].iloc[0] == 'U' else r["maxMagnitudeAcrossSeg"].iloc[0] for r in firstPaths["dfRep_points"]]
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
   lats = [dfp["lat"].tolist() if isinstance(dfp, pd.DataFrame) else [] for dfp in dfPathStats["DAT points"]]
   lons = [dfp["lon"].tolist() if isinstance(dfp, pd.DataFrame) else [] for dfp in dfPathStats["DAT points"]]
   dfDATpoints = pd.DataFrame(
      [(la, lo, d, r, s, w, mag, id, spd, cwa, wdt) for lalist, lolist, dlist, rlist, slist, wlist, mag, id, spd, cwa, wdt
       in zip(lats,
              lons,
              dfPathStats["DAT point distance_km"],
              dfPathStats["DAT point rating"],
              dfPathStats["side_results"],
              dfPathStats["DAT point windspeed"],
              dfPathStats["maxMagnitudeAcrossSeg"],
              dfPathStats["oneTorID"],
              dfPathStats["tornadoAvgSpeedLinear"],
              dfPathStats["CWA"],
              dfPathStats["maxPathWidth"])
      if isinstance(lalist, list) and isinstance(lolist, list) and isinstance(dlist, list) and isinstance(rlist, list) 
         and isinstance(slist, (list, np.ndarray)) and isinstance(wlist, (list, np.ndarray))
      for la, lo, d, r, s, w in zip(lalist, lolist, dlist, rlist, slist, wlist)],
      columns=["lat", "lon", "distance_km", "ef_point", "side", "w_point", "rep_ef_max", "id", "speed", "cwa", "width"])
   # dfDATpoints = dfDATpoints[dfDATpoints["id"] == 1184164.0]
   dfDATpoints = dfDATpoints[dfDATpoints["ef_point"].notna() & dfDATpoints["w_point"].notna()]
   print(len(dfDATpoints))
   print("Removing fewer than 2:")
   dfDATpoints = dfDATpoints.groupby("id").filter(lambda x: len(x) > 2)
   print(len(dfDATpoints))
   print(dfDATpoints.describe())
   # dfDATpoints = dfDATpoints[dfDATpoints["rep_ef_max"] >= 2]
   # dfDATpoints = dfDATpoints[dfDATpoints["distance_km"] <= 4]
   dfDATpoints = dfDATpoints[dfDATpoints["distance_km"] <= 1.5 * dfDATpoints["width"]]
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

   if plotting:
      pad = 0.005
      sideMap = {-1: 'R', 0: 'O', 1: 'L'}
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
      # EFtoVal['0']    = EFtoVal["EF0"]
      # EFtoVal["EF3+"] = EFtoVal["EF3"]
      # print(EFtoVal)
      # ---- DAT Points sublegend ----
      # DATheader = Line2D([], [], linestyle='none', label=r'$\bf{DAT\ Points}$')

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

      low, high   = errLinear.quantile([0.01, 0.99])
      errLinear   = errLinear[errLinear.between(low, high)].dropna()
      low, high   = errDATpath.quantile([0.01, 0.99])
      errDATpath  = errDATpath[errDATpath.between(low, high)].dropna()
      ecdfLinear  = ECDF(errLinear)
      ecdfDATpath = ECDF(errDATpath)

      plt.figure(figsize=(8,6))
      plt.plot(ecdfDATpath.x, ecdfDATpath.y, label="DAT Paths (n = {:,})".format(len(errDATpath)),                lw=1.5, alpha=0.8, color="#A891E3")
      plt.plot(ecdfLinear.x,  ecdfLinear.y,  label="Report Interpolated Paths (n = {:,})".format(len(errLinear)), lw=1.5, alpha=0.8, color="#E391A7")

      plt.xlabel("Path Length Difference (km)")
      plt.ylabel("Fraction of Tornadoes ≤ x")
      plt.title("Cumulative Distribution of Path Length Difference from Reported Length")
      plt.legend()
      plt.grid(alpha=0.3)
      plt.tight_layout()
      plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_pathLengthDifferenceReports.pdf".format(year), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "pdf")
      # plt.show()
      plt.close()

      errLinear = dfPathStats["pathLenDiffLinearDATPath"]         

      # Drop NaNs
      # errLinear = errLinear.dropna()

      low, high   = errLinear.quantile([0.01, 0.99])
      errLinear  = errLinear[errLinear.between(low, high)].dropna()
      ecdfLinear = ECDF(errLinear)

      plt.figure(figsize=(8,6))
      plt.plot(ecdfLinear.x, ecdfLinear.y, label="Report Interpolated Paths (n = {:,})".format(len(errLinear)),                  lw=1.5, alpha=0.8, color="#E391A7")

      plt.xlabel("Path Length Difference (km)")
      plt.ylabel("Fraction of Tornadoes ≤ x")
      plt.title("Cumulative Distribution of Path Length Difference from DAT Path")
      plt.legend()
      plt.grid(alpha=0.3)
      plt.tight_layout()
      plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_pathLengthDifferenceDAT.pdf".format(year), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "pdf")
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
      plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_pathTortuosityDifference.pdf".format(year), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "pdf")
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
      # plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_pathFrechetDistance.pdf".format(year), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "pdf")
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

      plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_pathLengthLinearvsReported.pdf".format(year), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "pdf")
      # plt.show()
      plt.close()
      # --- Combine tornado IDs to plot ---
      # top10_path_torIDs + top10_tort_torIDs + top10_frechet_torIDs

   tornadoIDs_plot = dfDATpoints.groupby("id").filter(lambda x: len(x) > 100)["id"].unique()
   print(len(tornadoIDs_plot))

   for x in range(0,11):
      x *= 0.001
      x = round(x, 3)
      if x == 0:
         x = 0.0001
      # dfDATpoints.loc[dfDATpoints["distance_km"] < x, "side"] = 0
      # dfPlot = dfDATpoints.dropna(subset=["normalized_ef", "normalized_w", "normalized_d", "side"]).copy()
      dfPlot = dfDATpoints.dropna(subset=["normalized_w", "normalized_d", "side"]).copy()

      # Bin normalized EF (0–1) into, e.g., 6 bins
      # Logarithmic bins for distance
      # Signed distances
      dfPlot["distance_signed"] = dfPlot["normalized_d"] * -dfPlot["side"]
      print(dfPlot["distance_signed"].describe())
      # bins = [-np.inf, -500, -400, -300, -200, -100, -0.1, 0.1, 100, 200, 300, 400, 500, np.inf]
      step = 0.2
      bins = ([-np.inf] + list(np.round(np.arange(-1+step, -x, step), 3)) + [-x, x] + list(np.round(np.arange(step, 1.0, step), 3)) + [np.inf])
      print(bins)
      # Labels for the violins
      # labels = [">500 l", "400-500 l", "300-400 l", "200-300 l", "100-200 l", "<100 l", "On", "<100", "100-200", "200-300", "300-400", "400-500", ">500"]
      # labels = [">0.8\nLeft", "0.6-0.8\nLeft", "0.4-0.6\nLeft", "0.2-0.4\nLeft", "<0.2\nLeft", "\nOn", "<0.2\nRight", "0.2-0.4\nRight", "0.4-0.6\nRight", "0.6-0.8\nRight", ">0.8\nRight"]
      labels = ["\nOn" if bins[i] == -x and bins[i+1] == x else
                f">{-bins[i+1]:.1f}\nLeft" if bins[i] == -np.inf else
                f"<{-bins[i]}\nLeft" if bins[i+1] == -x else
                f"{-bins[i]:.1f}-{-bins[i+1]:.1f}\nLeft" if bins[i+1] <= 0 else
                f"<{bins[i+1]}\nRight" if bins[i] == x else
                f">{bins[i]:.1f}\nRight" if bins[i+1] == np.inf else
                f"{bins[i]:.1f}-{bins[i+1]:.1f}\nRight"
                for i in range(len(bins)-1)]
      
      dfPlot["distance_bin"] = pd.cut(dfPlot["distance_signed"],
                                      bins=bins,
                                      labels=labels,
                                      include_lowest=True,
                                      right=False,
                                      ordered=True)
      # Check counts per bin
      print(dfPlot["distance_bin"].value_counts().sort_index())
      facecolors = ["#B7DAEB", "#C6B7EB", "#EBB7C5"]
      linecolors = ["#7BBDDB", "#967BDB", "#DB7B95"]
      plt.figure(figsize=(15,6))
      sns.violinplot(x="distance_bin", y="normalized_w", data=dfPlot, color="#C6B7EB", linecolor="#967BDB", bw_method=0.2, cut=0, alpha=1, saturation=1, inner="box")
      ax = plt.gca()
      xticklabels = [t.get_text() for t in ax.get_xticklabels()]
      n = len(xticklabels)

      violins = ax.collections
      lblsViolin = [lbl for lbl, grp in dfPlot.groupby("distance_bin", observed=False)["normalized_w"] if len(grp) >= 2 and grp.std() > 0]
      for i, v in enumerate(violins):
         lbl = lblsViolin[i]
         if "Left" in lbl:
            fc, lc = facecolors[0], linecolors[0]
         elif "Right" in lbl:
            fc, lc = facecolors[2], linecolors[2]
         else:
            fc, lc = facecolors[1], linecolors[1]
         v.set_facecolor(fc)
         v.set_edgecolor(lc)
      # inner box / median / whiskers
      index_to_color = {}
      for i, lbl in enumerate(xticklabels):
         if "Left" in lbl:
            index_to_color[i] = linecolors[0]
         elif "Right" in lbl:
            index_to_color[i] = linecolors[2]
         else:
            index_to_color[i] = linecolors[1]
      # Iterate through all lines in the plot
      for line in ax.lines:
         # Get the x-coordinate of the line. 
         # Since these are vertical lines, xdata is usually an array like [0, 0]
         x_coords = line.get_xdata()
         if len(x_coords) > 0:
            # Round the x-coordinate to the nearest integer to get the bin index
            bin_idx = int(round(x_coords[0]))
            # Apply the color if the index exists in our map
            if bin_idx in index_to_color:
               line.set_color(index_to_color[bin_idx])

      ticks = ax.get_xticks()
      ax.set_xticks(ticks)
      counts = dfPlot.groupby("distance_bin", observed=True).size()
      ax.set_xticklabels([f"{label.get_text()}\n{counts[label.get_text()]}" for label in ax.get_xticklabels()])
      ax.yaxis.grid(True, which="major", linestyle="--", linewidth=0.6, alpha=0.4, color="#8D8D8D", zorder=0)
      ax.xaxis.grid(False)
      plt.xlabel("Distance from Tornado Path")
      plt.ylabel("Normalized Windspeed")
      plt.title("Distribution of Normalized Windspeed by Distance")
      plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_normalizedwindvsdisttest2_{}.pdf".format(year, x), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "pdf")
      plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_normalizedwindvsdisttest2_{}.png".format(year, x), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "png")
      # plt.show()
      plt.close()
      for tornadoID in tornadoIDs_plot:
         n = "/Users/thea.sandmael/Pictures/NWSclimo/pathPlots_{}".format(int(tornadoID))
         stats = dfPathStats[dfPathStats["oneTorID"] == tornadoID]
         points = dfDATpoints[dfDATpoints["id"] == tornadoID]
         plt.figure(figsize=(12,8))

         print("\n---------------\n")
         print(int(tornadoID))
         print("Tortuosity Report    - DAT Path            = {}".format((stats["tortuosityDiffLinearDATPath"]).values[0]))
         print("Path Length Report   - Path                = {}".format((stats["pathLenDiffLinearReport"]).values[0]))
         print("Path Length DAT Path - Path                = {}".format((stats["pathLenDiffDATPathReport"]).values[0]))
         print("Path Length Report   - DAT Path            = {}".format((stats["pathLenDiffLinearDATPath"]).values[0]))
         print("Fréchet Distance     - Reports & DAT Paths = {}".format((stats["Fréchet Distance - Reports & DAT Paths"]).values[0]))
         print("Report Path Length            = {}".format(stats["pathLength"].values[0]))
         print("Report Path Length calculated = {}".format(stats["Path Length - Reports"].values[0]))
         print("Reports Coordinates           = {}".format(stats["Reports Coordinates"].values[0]))
         
         # DAT damage points
         # pts = stats["DAT points"].iloc[0]
         # sides = stats["side_results"].iloc[0]
         sides = points["side"].values
         paths = [(lo, la) for la, lo in zip(points["lat"], points["lon"])]

         # Linear path
         dfRepPoints = stats["Reports Coordinates"].iloc[0]
         print(dfRepPoints)
         plt.plot(dfRepPoints[:,0], dfRepPoints[:,1],
                  '--', color='#E391A7', lw=1, label='Linearly-Interpolated Tornado Path')
         paths.append(dfRepPoints)
         # DAT path
         DATpathCoords = stats["DAT Paths Coordinates"].iloc[0]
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

         if points is not None and len(points) > 0:
            sc = plt.scatter(
               points["lon"],
               points["lat"],
               c=points["normalized_w"],
               cmap=EFcmap,
               alpha=0.5,
               linewidth=0.2,
               edgecolor=None,
               zorder=2,
               label="DAT Damage Points",
               s=20)

            # Colorbar instead of EF legend
            cbar = plt.colorbar(sc, pad=0.02)
            cbar.set_label("Normalized Wind Speeds", fontsize=12)
            cbar.ax.tick_params(labelsize=10)

            # Annotate points with side_results mapped to letters
            if sides is not None and len(sides) == len(points):
               for i, (x, y) in enumerate(zip(points["lon"], points["lat"])):
                     plt.text(
                        x, y,
                        sideMap.get(sides[i], '?'),
                        fontsize=4,
                        color='#595959',
                        ha='center',
                        va='center')

         plt.title(f'Tornado ID {int(tornadoID)}', fontsize=16)
         plt.xlabel('Longitude (°)', fontsize=14)
         plt.ylabel('Latitude (°)', fontsize=14)
         plt.legend(handles=plt.gca().get_legend_handles_labels()[0],
                    labels=plt.gca().get_legend_handles_labels()[1],
                    loc='lower right')
         ax = plt.gca()
         ax.set_aspect('auto')
         ax.ticklabel_format(style='plain', axis='both', useOffset=False)
         ax.tick_params(axis='both', labelsize=10)
         plt.savefig(n + ".png", bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "png")
         plt.savefig(n + ".pdf", bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "pdf")
         # plt.show()
         plt.close()
         
         x = 0.0001
         dfPlot = points.dropna(subset=["normalized_w", "normalized_d", "side"]).copy()

         dfPlot["distance_signed"] = dfPlot["normalized_d"] * -dfPlot["side"]

         step = 0.2
         bins = (
            [-np.inf]
            + list(np.round(np.arange(-1 + step, -x, step), 3))
            + [-x, x]
            + list(np.round(np.arange(step, 1.0, step), 3))
            + [np.inf]
         )

         labels = [
            "\nOn" if bins[i] == -x and bins[i+1] == x else
            f">{-bins[i+1]:.1f}\nLeft" if bins[i] == -np.inf else
            f"<{-bins[i]:.1f}\nLeft" if bins[i+1] == -x else
            f"{-bins[i]:.1f}-{-bins[i+1]:.1f}\nLeft" if bins[i+1] <= 0 else
            f"<{bins[i+1]:.1f}\nRight" if bins[i] == x else
            f">{bins[i]:.1f}\nRight" if bins[i+1] == np.inf else
            f"{bins[i]:.1f}-{bins[i+1]:.1f}\nRight"
            for i in range(len(bins) - 1)
         ]

         # --- IMPORTANT: force categorical with full order ---
         dfPlot["distance_bin"] = pd.cut(
            dfPlot["distance_signed"],
            bins=bins,
            labels=labels,
            include_lowest=True,
            right=False,
            ordered=True
         )

         dfPlot["distance_bin"] = dfPlot["distance_bin"].cat.set_categories(
            labels, ordered=True
         )

         print(dfPlot["distance_bin"].value_counts(dropna=False).sort_index())

         # ------------------ Plot ------------------
         facecolors = ["#B7DAEB", "#C6B7EB", "#EBB7C5"]
         linecolors = ["#7BBDDB", "#967BDB", "#DB7B95"]

         plt.figure(figsize=(15, 6))
         sns.violinplot(
            x="distance_bin",
            y="normalized_w",
            data=dfPlot,
            order=labels,
            cut=0,
            bw_method=0.2,
            inner="box",
            saturation=1)

         ax = plt.gca()

         xticklabels = [t.get_text() for t in ax.get_xticklabels()]
         n = len(xticklabels)

         violins = ax.collections
         lblsViolin = [lbl for lbl, grp in dfPlot.groupby("distance_bin", observed=False)["normalized_w"] if len(grp) >= 2 and grp.std() > 0]
         for i, v in enumerate(violins):
            lbl = lblsViolin[i]
            if "Left" in lbl:
               fc, lc = facecolors[0], linecolors[0]
            elif "Right" in lbl:
               fc, lc = facecolors[2], linecolors[2]
            else:
               fc, lc = facecolors[1], linecolors[1]
            v.set_facecolor(fc)
            v.set_edgecolor(lc)
         # inner box / median / whiskers
         index_to_color = {}
         for i, lbl in enumerate(xticklabels):
            if "Left" in lbl:
               index_to_color[i] = linecolors[0]
            elif "Right" in lbl:
               index_to_color[i] = linecolors[2]
            else:
               index_to_color[i] = linecolors[1]
         # Iterate through all lines in the plot
         for line in ax.lines:
            # Get the x-coordinate of the line. 
            # Since these are vertical lines, xdata is usually an array like [0, 0]
            x_coords = line.get_xdata()
            if len(x_coords) > 0:
               # Round the x-coordinate to the nearest integer to get the bin index
               bin_idx = int(round(x_coords[0]))
               # Apply the color if the index exists in our map
               if bin_idx in index_to_color:
                     line.set_color(index_to_color[bin_idx])

         # ----- Counts INCLUDING EMPTY BINS -----
         counts = (
            dfPlot
            .groupby("distance_bin", observed=False)
            .size()
            .reindex(labels, fill_value=0)
         )

         ax.set_xticks(range(n))
         ax.set_xticklabels([f"{lbl}\n{counts[lbl]}" for lbl in labels])

         ax.yaxis.grid(
            True, which="major",
            linestyle="--", linewidth=0.6,
            alpha=0.4, color="#8D8D8D", zorder=0)
         ax.xaxis.grid(False)
         plt.xlabel("Distance from Tornado Path")
         plt.ylabel("Normalized Windspeed")
         plt.title("Distribution of Normalized Windspeed by Distance")
         plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_normalizedwindvsdist_{}.pdf".format(int(tornadoID), x), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "pdf")
         plt.savefig("/Users/thea.sandmael/Pictures/NWSclimo/{}_normalizedwindvsdist_{}.png".format(int(tornadoID), x), bbox_inches='tight', pad_inches=0.2, dpi=1200, transparent=True, format = "png")
         # plt.show()
         plt.close()
      exit()
   return row

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="....")
   parser.add_argument("-d",   metavar="DATFolder",       type=str,  nargs='?', default="/Users/thea.sandmael/data/DATdata", help="...")    
   parser.add_argument("-e",   metavar="endYear",         type=int,  nargs='?', default=-1, help="Specify end year for year range. Start year will be waht you specify in the required input.")    
   parser.add_argument("-m",   metavar="mdFolder",        type=str,  nargs='?', default="/Users/thea.sandmael/data/SPC_mds", help="...")  
   parser.add_argument("-otl", metavar="outlookFolder",   type=str,  nargs='?', default="/Users/thea.sandmael/data/SPC_outlooks", help="...")  
   parser.add_argument("-out", metavar="outputFolder",    type=str,  nargs='?', default="/Users/thea.sandmael/Pictures/NWSclimo", help="...")  
   parser.add_argument("-r",   metavar="reportFolder",    type=str,  nargs='?', default="/Users/thea.sandmael/data/StormReports/base", help="...")  
   # parser.add_argument("-r",   metavar="reportFolder",    type=str,  nargs='?', default="/Users/thea.sandmael/data/StormReports/expanded", help="...")  
   parser.add_argument("-s",   metavar="spcReportFolder", type=str,  nargs='?', default="/Users/thea.sandmael/data/SPC_preliminary_reports", help="...")  
   parser.add_argument("-wrn", metavar="warningFolder",   type=str,  nargs='?', default="/Users/thea.sandmael/data/NWS_warnings", help="...")  
   parser.add_argument("-ww",  metavar="watchFolder",     type=str,  nargs='?', default="/Users/thea.sandmael/data/SPC_watches", help="...")  
   parser.add_argument("years", type=int, nargs='+', help="Years to include in analysis.")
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