#############################################################################
#
# Description: Linearly interpolates storm reports to 1-min resolution.
#
# Example command: python expandReports.py /Users/theasandmael/2011_Severe_Storm_Reports_Dual-pol_Only.csv /Users/theasandmael/Documents/nexrad-stations.csv /Users/theasandmael
#
# Author:    Thea Sandmael - 20190514
# Last edit: Thea Sandmael - 20250804
#
#############################################################################

import argparse, datetime, glob, re, shapely, sys, time
import pandas as pd
import numpy as np
import rioxarray as rxr
import xarray as xr
from calendar import timegm
from os import listdir, makedirs, path
from math import sin, cos, sqrt, atan2, radians
from shapely.geometry import Point
from shapely.wkt import loads
from sys import argv
from tqdm import tqdm
from scipy.spatial import cKDTree

def getCaseInsensitiveColumn(df, columnName):
   for col in df.columns:
      if str(col).lower() == columnName.lower():
         return col
   return None

def formatDatObjectId(value):
   try:
      numericValue = float(value)
      if numericValue.is_integer():
         return str(int(numericValue))
   except (TypeError, ValueError):
      pass
   return str(value)

def joinDatColumnValues(df, columnName, missingValue="-99900", formatter=None):
   if len(df) == 0:
      return np.nan

   sourceCol = getCaseInsensitiveColumn(df, columnName)
   if sourceCol is None:
      return np.nan

   values = []
   for value in df[sourceCol].values:
      if pd.isnull(value) or str(value) == "nan":
         values.append(missingValue)
      elif formatter is not None:
         values.append(formatter(value))
      else:
         values.append(str(value))
   return ";;".join(values)

def getDatPointTime(datPointRow, tornadoTrackDf):
   rowCols = {str(col).lower(): col for col in datPointRow.index}
   trackTimes = tornadoTrackDf["unixTime"].values.astype(float)
   torStart = float(trackTimes.min())
   torEnd   = float(trackTimes.max())

   approxTimeCol = rowCols.get("approxtime")
   if approxTimeCol is not None:
      approxTime = datPointRow[approxTimeCol]
      if not pd.isnull(approxTime) and str(approxTime) not in ["nan", "-99900"]:
         try:
            return int(float(approxTime))
         except (TypeError, ValueError):
            pass

   # Use the DAT point's own unixTime only if it falls strictly inside the tornado window.
   unixTimeCol = rowCols.get("unixtime")
   if unixTimeCol is not None:
      unixVal = datPointRow[unixTimeCol]
      if not pd.isnull(unixVal) and str(unixVal) not in ["nan", "-99900"]:
         try:
            t = float(unixVal)
            if torStart < t < torEnd:
               return int(t)
         except (TypeError, ValueError):
            pass

   pointGeom = Point(datPointRow["lon"], datPointRow["lat"])
   return min(calculateDistVec(pointGeom.y, pointGeom.x, tornadoTrackDf["latitude"], tornadoTrackDf["longitude"], labels=tornadoTrackDf["unixTime"]), key=lambda x: x[0])[1]

def main(inFile, radarFilePath, outputDir, DATbuffer = 0, DATfolder = '',
         extraradarsKm = 0, outputFile = '', popfiles = [], wtimeThreshold = 5,
         warningsFolder = '', watchFolder = '', mdFolder = '', outlookFolder = '',
         SPCmodeFile = ''):
   if outputFile == '':
      outputFile = inFile[inFile.rfind('/')+1:-4] + "_Expanded"

   print("This is the output file name: " + outputFile)

   if "Dual-pol" in inFile: dualpolInfo = True
   else: dualpolInfo = False
   
   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inFile, encoding="utf8", low_memory=False, na_values=[-99900, "-99900"])
   except OSError as err:
      print("Error reading file {}:\n{}\nExiting.".format(inFile, err))
      exit()
   # Read in CSV and store as a dataframe
   dfr, latName, lonName, radName, dualpolInfo = readRadarCSV(radarFilePath)

   if "last_date" in dfr.columns and "first_date" in dfr.columns:
      dfr.fillna({"last_date" : int(datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d"))}, inplace=True)
      checkValidRadar = True
   dfi = dfi.dropna(subset=['beginLatitude', 'beginLongitude']).reset_index(drop=True)

   print("Size of data before expansion:")
   print(len(dfi))
   if "beginUnix" not in dfi.columns:
      dfi["beginUnix"] = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in dfi["beginTimestamp"]]
      dfi["endUnix"]   = [timegm(time.strptime(bt, "%Y%m%d-%H%M")) if pd.isnull(t) or t == "nan" else timegm(time.strptime(t, "%Y%m%d-%H%M"))for t, bt in zip(dfi["endTimestamp"], dfi["beginTimestamp"])]
   if SPCmodeFile:
      try:
         dfspc = pd.read_csv(SPCmodeFile, encoding="utf8", low_memory=False, na_values=[-99900, "-99900", ''])
         dfspc["beginUnix"] = [timegm(time.strptime("{}{}{}-{}".format(y, m, d, t), "%Y%m%d-%H%M")) for y, m, d, t in zip(dfspc["year"], dfspc["month"], dfspc["day"], dfspc["time"])]
         dfspc["supercell"] = (dfspc["discrete"] or dfspc["cell in line"] or dfspc["cell in cluster"]) and not dfspc["mrgl supercell"]
         maxunix = dfi["beginUnix"].max()
         minunix = dfi["endUnix"].min()
         dfspc = dfspc[(dfspc["beginUnix"] <= maxunix) & (dfspc["beginUnix"] >= minunix)]
         timespc = [dfspc[t - 300 <= dfspc["beginUnix"] <= t + 300] for t in dfi["beginUnix"]]
         idspc = [dfspc[dfspc["report_id"] == min(dist, key=lambda x: x[0])[1]] if (len(spc) > 0) and (len(dist := calculateDistVec(lat, lon, spc["slat"], spc["slon"], labels = spc["report_id"].values, limit = 10)) > 0) else pd.NA for lat, lon, spc in zip(dfi["beginLatitude"], dfi["beginLongitude"], timespc)]
         dfi["SPCmode"] = ["Linear" if spc.iloc[0, "qlcs"] == 1 else "TC" if spc.iloc[0, "TC"] == 1 else "Marginal" if spc.iloc[0, "mrgl supercell"] else "Supercell" if spc.iloc[0, "supercell"] else pd.NA for spc in tqdm(idspc)]
         dfi["SPCmodeDetailed"] = []
      except OSError as err:
         print("Error reading file/something went wrong with SPC mode file calculations for {}:\n{}\n".format(SPCmodeFile, err))
   #timeDiff = dfi["endUnix"] - dfi["beginUnix"]

   # Removing reports with duration above 2 hours.
   #print("Size of data after time filter:")
   #dfi = dfi.reindex(np.where(np.array(timeDiff) < 7200)[0])
   #print(len(dfi))

   endlats = [el if not pd.isnull(el) else sl for el, sl in zip(dfi["endLatitude"], dfi["beginLatitude"])]
   endlons = [el if not pd.isnull(el) else sl for el, sl in zip(dfi["endLongitude"], dfi["beginLongitude"])]
   endtims = [eu if not pd.isnull(el) else bu for eu, bu, el in zip(dfi["endUnix"], dfi["beginUnix"], dfi["endLatitude"])]

   timesarr = [np.arange(btime, etime + 60, 60) for btime, etime in zip(dfi["beginUnix"], endtims)]
   lminr = np.concatenate([np.minimum(np.arange(len(timesarr[i])), np.arange(len(timesarr[i]))[::-1]) for i in range(len(dfi))])

   times = np.concatenate([np.arange(btime, etime + 60, 60) for btime, etime in zip(dfi["beginUnix"], endtims)])
   lats  = np.concatenate([np.round(np.linspace(dfi["beginLatitude"].iloc[i], endlats[i], len(np.arange(dfi["beginUnix"].iloc[i], endtims[i] + 60, 60))), 4) for i in range(len(dfi))])
   lons  = np.concatenate([np.round(np.linspace(dfi["beginLongitude"].iloc[i], endlons[i], len(np.arange(dfi["beginUnix"].iloc[i], endtims[i] + 60, 60))), 4) for i in range(len(dfi))])

   finalcols = ["timestamp","year","month","day","time","unixTime","latitude","longitude","beginTimestamp","beginUnix",
                "beginTimestampLocal","beginLongitude","beginLatitude","endTimestamp","endUnix","endTimestampLocal",
                "endLongitude","endLatitude","durationMin","tornado","spout","anticyclonic","hail","wind","severeType",
                "magnitude","magnitudeType","type","tornadoLength","tornadoWidth","injuriesDirect",
                "injuriesIndirect","deathsDirect","deathsIndirect","damageProperty","damageCrops","source","overview",
                "details","stormEventsEpisodeID","stormEventsReportID","oneTorID","multiSegment","previousSegment",
                "segmentNumber","tornadoBeginTime","tornadoEndTime","totalDurationMin","maxMagnitudeAcrossSeg",
                "totalTornadoLength","maxTornadoWidth","totalInjuriesDirect","totalInjuriesIndirect","totalDeathsDirect",
                "totalDeathsIndirect","totalDamageProperty","totalDamageCrops","preTornadoTracked","stormID",
                "stormModeReportID","stormType","stormMode","stormModeCode","RMLM","stormModeSummary","TCname",
                "county","state","CWA","NWSRegion","QCd","corrected","QCnotes","autoQCnotes"]

   dfo = pd.DataFrame()
   dfo["timestamp"] = [time.strftime("%Y%m%d-%H%M", time.gmtime(reptime)) for reptime in times]
   dfo["year"]      = [stamp[0:4]  for stamp in dfo["timestamp"]]
   dfo["month"]     = [stamp[4:6]  for stamp in dfo["timestamp"]]
   dfo["day"]       = [stamp[6:8]  for stamp in dfo["timestamp"]]
   dfo["time"]      = [stamp[9:13] for stamp in dfo["timestamp"]]
   dfo["unixTime"]  = times
   dfo["latitude"]  = lats
   dfo["longitude"] = lons
   
   for col in dfi.columns:
      if col not in finalcols: continue
      nparr = np.array(dfi[col].values)
      dfo[col] = [nparr[i] for i in range(len(nparr)) for _ in range(len(timesarr[i]))]
   del dfi
         
   radlats   = dfr[latName].values
   radlons   = dfr[lonName].values
   radlabels = dfr[radName].values
   
   print("Calculating radar distances:")
   radDist = [calculateDistVec(lat, lon, radlats, radlons, radlabels, 500)
              if not pd.isnull(lat) else np.nan for lat, lon in zip(tqdm(lats), lons)]

   if checkValidRadar:
      print("Filtering out invalid radars (2):")
      radValid = [np.array(dfr.loc[(dfr["first_date"] <= int(btime[:8])) & (dfr["last_date"] >= int(btime[:8])), "icao"].values) for btime in tqdm(dfo["timestamp"])]
      radDist = [radarArray[np.isin(radarArray[:, 1], validRads)] if isinstance(radarArray, np.ndarray) else np.nan
                    for radarArray, validRads in zip(tqdm(radDist), radValid)]
   
   isdualpol = np.array([np.nan for x in lats])
   
   if dualpolInfo:
      print("Checking for dual-pol data (0-1)...")
      years = np.unique(np.array([int(t) for t in dfo["year"]]))
      if all(year < 2011 for year in years):
         isdualpol = np.array([False for x in lats])
         dualpolInfo = False
      elif all(year > 2014 for year in years):
         isdualpol = np.array([True for x in lats])
         dualpolInfo = False
      else:
         radValid = [np.array(dfr.loc[(dfr["dualpol_date"] <= int(btime[:8])), "icao"].values) for btime in tqdm(dfo["timestamp"])]
         isdualpol = np.array([(radarArray.shape[0] > 0 and radarArray[0, 1] in validRads)
                               if isinstance(radarArray, np.ndarray) else False
                               for radarArray, validRads in zip(radDist, radValid)])
      isdualpol  = [1 if d else 0 for d in isdualpol]
   dfo["radar"] = [rads[0][1] if isinstance(rads, np.ndarray) and len(rads) > 0 else np.nan for rads in radDist]
   dfo["rangeKm"] = [round(rads[0][0], 3) if isinstance(rads, np.ndarray) and len(rads) > 0 else np.nan for rads in radDist]
   dfo["dualpol"]   = isdualpol
   
   if dualpolInfo:
      radDisteg = [radarArray[np.isin(radarArray[:, 1], validRads)][0] if not d and isinstance(radarArray, np.ndarray) and len(radarArray) > 0 and any(np.isin(radarArray[:, 1], validRads)) else np.nan
                      for radarArray, validRads, d in zip(radDist, radValid, isdualpol)]
      dfo["dualpolRadar"] = [rads[1] if isinstance(rads, np.ndarray) and len(rads) > 0 and rads[0] <= 300 else np.nan for rads in radDisteg]
      dfo["dualpolRange"] = [round(rads[0], 3) if isinstance(rads, np.ndarray) and len(rads) > 0 and rads[0] <= 300 else np.nan for rads in radDisteg]
      dfo["dualpolNotNearest"] =  [1 if not pd.isnull(r) else 0 for r in dfo["dualpolRadar"]]
   else:
      dfo["dualpolRadar"] = np.nan
      dfo["dualpolRange"] = np.nan
      dfo["dualpolNotNearest"] = 0
   
   # dfo["season"]             = ["MAM" if int(month) in range(3,6) else "JJA" if int(month) in range(6,9) else "SON" if int(month) in range(9,12) else "DJF" for month in dfo["month"]]
   dfo["minutesFromReport"]  = lminr
   
   if "tornado" in dfo.columns:
      dfnontor = dfo[dfo["tornado"] == 0].copy()
      dftor    = dfo[dfo["tornado"] == 1].copy()
      if len(dfnontor) != 0:
         print("Calculating distance from tornadoes:")

         # Sort dftor by time for fast range filtering
         dftor_sorted = dftor.sort_values("unixTime").reset_index(drop=True).copy()
         tor_times = dftor_sorted["unixTime"].values

         # Prepare output arrays
         tornadoesWithin100kmAnd2hr = []
         closedist = []
         closediff = []

         for lat, lon, nt in tqdm(zip(dfnontor["latitude"], dfnontor["longitude"], dfnontor["unixTime"]), total=len(dfnontor)):
            if pd.isnull(lat) or pd.isnull(lon) or pd.isnull(nt):
               tornadoesWithin100kmAnd2hr.append(np.nan)
               closedist.append(np.nan)
               closediff.append(np.nan)
               continue
            
            # Time filtering using searchsorted
            idx_start = np.searchsorted(tor_times, nt - 7200, side='left')
            idx_end = np.searchsorted(tor_times, nt + 7200, side='right')
            sub_tor = dftor_sorted.iloc[idx_start:idx_end].copy()

            if sub_tor.empty:
               tornadoesWithin100kmAnd2hr.append(np.nan)
               closedist.append(np.nan)
               closediff.append(np.nan)
               continue
            
            dists = calculateDistVec(lat, lon, sub_tor["latitude"].values, sub_tor["longitude"].values)
            tdiffs = np.abs(sub_tor["unixTime"].values - nt)

            mask = dists <= 100
            if not np.any(mask):
               tornadoesWithin100kmAnd2hr.append(np.nan)
               closedist.append(np.nan)
               closediff.append(np.nan)
               continue
            
            matches = sub_tor.loc[mask].copy()
            matches["dists"] = dists[mask]
            matches["tdiff"] = tdiffs[mask]

            tornadoesWithin100kmAnd2hr.append(";;".join(set(matches["oneTorID"].astype(int).astype(str))))
            top_spatial = matches.nsmallest(10, "dists")
            closedist.append(";;".join(f"{d:.3f}:{int(t)//60}" for d, t in zip(top_spatial["dists"], top_spatial["tdiff"])))
            top_temporal = matches.nsmallest(10, "tdiff")
            closediff.append(";;".join(f"{d:.3f}:{int(t)//60}" for d, t in zip(top_temporal["dists"], top_temporal["tdiff"])))

         dfo.loc[dfo["tornado"] == 0, "tornadoesWithin100kmAnd2hr"] = tornadoesWithin100kmAnd2hr
         dfo.loc[dfo["tornado"] == 0, "closestTorPointsInSpace"]    = closedist
         dfo.loc[dfo["tornado"] == 0, "closestTorPointsInTime"]     = closediff
         dfo.loc[dfo["tornado"] == 1, "tornadoesWithin100kmAnd2hr"] = np.nan
         dfo.loc[dfo["tornado"] == 1, "closestTorPointsInSpace"]    = np.nan
         dfo.loc[dfo["tornado"] == 1, "closestTorPointsInTime"]     = np.nan
   if DATfolder:
      DATcols = ["DATpath", "DATpathGeometry", "DATpathObjectID", "DATpathRating", "DATpathMaxRating", "DATpathWind",
                 "DATpathMaxWind", "DATpathLength", "DATpathMaxLength", "DATpathWidth", "DATpathMaxWidth",
                 "DATpathComments", "DATpoly", "DATpolyGeometry", "DATpolyObjectID", "DATpolyRating",
                 "DATpolyMaxRating", "DATpolyComments", "DATpoint", "DATpointPoints",
                 "DATpointObjectID", "DATpointRatings", "DATpointMaxRating", "DATpointWinds", "DATpointMaxWind", "DATpointPictures",
                 "DATpointDamageDirection", "DATpointInjuries", "DATpointDeaths", "DATpointDamageIndicators",
                 "DATpointDegreeOfDamage", "DATpointDegreeOfDamageRating", "DATpointComments"]
      new_cols = {col: pd.Series([np.nan] * len(dfo), dtype=object) for col in DATcols}
      dfo = pd.concat([dfo, pd.DataFrame(new_cols)], axis=1)
   
   if popfiles:
      popfilesList = sorted([f for f in listdir(popfiles) if f.endswith(".tif")])
      years = [int((re.match(r".*([1-2][0-9]{3})", popfile[popfile.rfind('/')+1:])).group(1)) for popfile in popfilesList]
      
      if not years:
         print("No year found in population density file path name: {}\n{}\n".format(popfile, err))
         try:
            years = [int(input("Enter a valid year to continue: "))]
         except ValueError as err:
            print("Not a valid input year.\n{}\nExiting.\n".format(err))
            exit()
            
      closestYear = [min(years, key=lambda x:np.abs(x-int(y))) for y in dfo["year"]]
      years=list(set(closestYear))
      popfilesList = [popfile for year in years for popfile in popfilesList if str(year) in popfile]
      if not popfilesList:
         print("Population file names do not include year valid.")
         exit()
      #print(popfilesList)
      popden = {}
      print("Reading population density file(s):")
      for popfile in tqdm(popfilesList):
         year = [year for year in years if str(year) in popfile]       
         if len(year) != 1:
            print("Multiple or no years found in name of population file ({}). Please include one year in file.".format(popfile))
            exit()
         year = year[0]
         res  = popfile[popfile.rfind('_', 0, popfile.rfind('_')):popfile.rfind('.')]
         
         if not res in popden.keys():
            popden[res] = {}
            
         popgrid = rxr.open_rasterio(popfiles + '/' + popfile)
         popden[res][year] = popgrid.where(popgrid != popgrid._FillValue)
      
      #print(popden.keys())
      lons = xr.DataArray(dfo["longitude"], dims="points")
      lats = xr.DataArray(dfo["latitude"],  dims="points")
      
      print("Calculating population density:")
      for key in tqdm(popden.keys()):
         colname = "populationDensity" + key
         years = list(popden[key].keys())
         closestYear = [min(years, key=lambda x:np.abs(x-int(y))) for y in dfo["year"]]
         popinterp = {}
         for year in years:
            popyearinterp = np.nan_to_num(popden[key][year].interp(x=lons, y=lats, method="linear").values[0], nan=-99900)
            popinterp[year] = {(la, lo) : val for la, lo, val in zip(dfo["latitude"], dfo["longitude"], popyearinterp)}
            
         dfo[colname] = [round(popinterp[year][(lat, lon)], 4) for lat, lon, year in zip(dfo["latitude"], dfo["longitude"], closestYear)]
   if DATfolder:
      if len(dftor) != 0:
         try:
            paths = [glob.glob(DATfolder + "/*/" + str(year) + "*_tornadoIDs.csv", recursive=True) for year in sorted(set(dfo["year"].values))]
            paths = [f for p in paths for f in p]
            if len(paths) == 0:
               print("No DAT data found in {}".format(paths))
            print("Reading DAT csvs...")
            DATs = {}
            if len([p for p in paths if "point" in p]) > 0:
               dpoints = pd.concat([pd.read_csv(p, encoding="utf8", na_values = ["N/A", -99900, "-99900", "nan", "UNKNOWN", -99, "-99",'TSTM/Wind','Tropical']).copy() for p in paths if "point"   in p], ignore_index=True)
               dpoints.replace(to_replace=r'^[\r\n]+$', value=' ', regex=True, inplace=True)
               DATs["Point"] = dpoints[dpoints["efscale"].notna()]
            if len([p for p in paths if "polygon" in p]) > 0:
               dpolys = pd.concat([pd.read_csv(p, encoding="utf8", na_values = ["N/A", -99900, "-99900", "nan", "UNKNOWN", -99, "-99",'TSTM/Wind','Tropical']).copy() for p in paths if "polygon" in p], ignore_index=True)
               dpolys.replace(to_replace=r'^[\r\n]+$', value=' ', regex=True, inplace=True)
               DATs["Polygon"] = dpolys[dpolys["efscale"].notna()]
            if len([p for p in paths if "path" in p]) > 0:
               dpaths = pd.concat([pd.read_csv(p, encoding="utf8", na_values = ["N/A", -99900, "-99900", "nan", "UNKNOWN", -99, "-99", 'TSTM/Wind','Tropical']).copy() for p in paths if "path"    in p], ignore_index=True)
               dpaths.replace(to_replace=r'^[\r\n]+$', value=' ', regex=True, inplace=True)
               DATs["LineString"] = dpaths[dpaths["efscale"].notna()]
            dftor.reset_index(inplace=True)
            print("Linking DAT paths/polygons/points to tornado reports:")
            if "LineString" in DATs.keys():
               DATPaths = [DATs["LineString"][DATs["LineString"]["tornadoID"]==id]
                           if id in DATs["LineString"]["tornadoID"].values else []
                           for id in tqdm(dftor["oneTorID"])]
               maxRatingPath  = [[] if len(p) == 0 else [int(r) if not pd.isnull(r) else -99900 for r in p["efnum"].values] for p in DATPaths]
               temppathMaxRating  = [np.nan if len(p) == 0 else max(p) for p in maxRatingPath]
               dfo.loc[dfo["tornado"] == 1, "DATpath"]          = [len(p) for p in DATPaths]
               dfo.loc[dfo["tornado"] == 1, "DATpathGeometry"]  = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in p["geometry"].values]) for p in DATPaths]
               dfo.loc[dfo["tornado"] == 1, "DATpathObjectID"]  = [joinDatColumnValues(p, "objectid", formatter=formatDatObjectId) for p in DATPaths]
               dfo.loc[dfo["tornado"] == 1, "DATpathRating"]    = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in p["efscale"].values])  for p in DATPaths]
               dfo.loc[dfo["tornado"] == 1, "DATpathMaxRating"] = [p if p != -99 else 'U' for p in temppathMaxRating]
               dfo.loc[dfo["tornado"] == 1, "DATpathWind"]      = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" and str(r) != "-99" else "-99900" for r in p["maxwind"].values])  for p in DATPaths]
               dfo.loc[dfo["tornado"] == 1, "DATpathMaxWind"]   = [np.nan if len(p) == 0 or len([int(r) for r in p["maxwind"].values if not pd.isnull(r)]) == 0 or max([r for r in p["maxwind"].values]) == -99 else max([int(r) for r in p["maxwind"].values if not pd.isnull(r)]) for p in DATPaths]
               dfo.loc[dfo["tornado"] == 1, "DATpathLength"]    = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" and str(r) != "-99" else "-99900" for r in p["length"].values])  for p in DATPaths]
               dfo.loc[dfo["tornado"] == 1, "DATpathMaxLength"] = [np.nan if len(p) == 0 or len([int(r) for r in p["length"].values if not pd.isnull(r)]) == 0 or max([r for r in p["length"].values]) == -99 else max([r for r in p["length"].values if not pd.isnull(r)]) for p in DATPaths]
               dfo.loc[dfo["tornado"] == 1, "DATpathWidth"]     = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" and str(r) != "-99" else "-99900" for r in p["width"].values])  for p in DATPaths]
               dfo.loc[dfo["tornado"] == 1, "DATpathMaxWidth"]  = [np.nan if len(p) == 0 or len([int(r) for r in p["width"].values if not pd.isnull(r)]) == 0 or max([r for r in p["width"].values]) == -99 else max([r for r in p["width"].values if not pd.isnull(r)]) for p in DATPaths]
               dfo.loc[dfo["tornado"] == 1, "DATpathComments"]  = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in p["comments"].values]) for p in DATPaths]

            if "Polygon" in DATs.keys():
               DATPolys = [DATs["Polygon"][DATs["Polygon"]["tornadoID"]==id]
                           if id in DATs["Polygon"]["tornadoID"].values else []
                           for id in tqdm(dftor["oneTorID"])]
               maxRatingPoly  = [[] if len(p) == 0 else np.array([int(str(r)[-1]) if len(str(r)) == 3 and "EF" in str(r) and "U" not in str(r)
                                         else int(str(r)[-2]) if len(str(r)) == 4 and "EF" in str(r) and str(r)[-1] == "+"
                                         else -1 if str(p).lower() == "unknown" or str(p) == "EFU"
                                         else -99900 for r in p["efscale"].values]) for p in DATPolys]
               temppolyMaxRating  = [np.nan if len(p) == 0 else max(p) for p in maxRatingPoly]
               dfo.loc[dfo["tornado"] == 1, "DATpoly"]          = [len(p) for p in DATPolys]
               dfo.loc[dfo["tornado"] == 1, "DATpolyGeometry"]  = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in p["geometry"].values]) for p in DATPolys]
               dfo.loc[dfo["tornado"] == 1, "DATpolyObjectID"]  = [joinDatColumnValues(p, "objectid", formatter=formatDatObjectId) for p in DATPolys]
               dfo.loc[dfo["tornado"] == 1, "DATpolyRating"]    = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in p["efscale"].values])  for p in DATPolys]
               dfo.loc[dfo["tornado"] == 1, "DATpolyMaxRating"] = [p if p != -1 else 'U' for p in temppolyMaxRating]
               dfo.loc[dfo["tornado"] == 1, "DATpolyComments"]  = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in p["comments"].values]) for p in DATPolys]

            if "Point" in DATs.keys():
               print("Calculating if tornado points are near DAT points:")
               idList = list(set(dftor["oneTorID"].values))
               DATPoints = DATs["Point"][DATs["Point"]['tornadoID'].isin(idList)].copy()
               tornadoTracksById = {id: dftor[dftor["oneTorID"] == id].sort_values("unixTime").copy() for id in idList}
               torcomb = np.column_stack((dftor["oneTorID"], dftor["unixTime"]))

               DATPoints["tortime"] = [getDatPointTime(row, tornadoTracksById[row["tornadoID"]]) for _, row in tqdm(DATPoints.iterrows(), total=len(DATPoints))]
               DATPoints   = [[] if len(DATPoints[(DATPoints["tortime"] == t) & (DATPoints["tornadoID"] == id)]) == 0 else DATPoints[(DATPoints["tortime"] == t) & (DATPoints["tornadoID"] == id)] for id, t in torcomb]
               maxRatingPoint = [[] if len(p) == 0 else np.array([int(str(r)[-1]) if len(str(r)) == 3 and "EF" in str(r) and "U" not in str(r)
                                                   else int(str(r)[-2]) if len(str(r)) == 4 and "EF" in str(r) and str(r)[-1] == "+"
                                                   else -1 if str(p) == "EFU"
                                                   else -99900 for r in p["efscale"].values]) for p in tqdm(DATPoints)]
               temppointMaxRating = [np.nan if len(p) == 0 else max(p) for p in maxRatingPoint]
               dfo.loc[dfo["tornado"] == 1, "DATpoint"]         = [len(p) for p in DATPoints]
               dfo.loc[dfo["tornado"] == 1, "DATpointPoints"]    = [np.nan if len(p) == 0 else ";;".join(["POINT ({} {})".format(round(lon, 4), round(lat, 4)) for lat, lon in zip(p["lat"], p["lon"])]) for p in DATPoints]
               dfo.loc[dfo["tornado"] == 1, "DATpointObjectID"]  = [joinDatColumnValues(p, "objectid", formatter=formatDatObjectId) for p in DATPoints]
               dfo.loc[dfo["tornado"] == 1, "DATpointRatings"]   = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in p["efscale"].values]) for p in DATPoints]
               dfo.loc[dfo["tornado"] == 1, "DATpointMaxRating"] = [p if p != -1 else 'U' for p in temppointMaxRating]
               dfo.loc[dfo["tornado"] == 1, "DATpointWinds"]     = [np.nan if len(p) == 0 else ";;".join([str(int(r)) if str(r) != "nan" else "-99900" for r in p["windspeed"].values]) for p in DATPoints]
               dfo.loc[dfo["tornado"] == 1, "DATpointMaxWind"]   = [np.nan if len(p) == 0 or len([int(r) for r in p["windspeed"].values if not pd.isnull(r)]) == 0 else max([int(r) for r in p["windspeed"].values if not pd.isnull(r)]) for p in DATPoints]
               dfo.loc[dfo["tornado"] == 1, "DATpointPictures"]  = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900"for r in p["image_full"].values]) for p in DATPoints]
               dfo.loc[dfo["tornado"] == 1, "DATpointDamageDirection"]      = [joinDatColumnValues(p, "damage_direction") for p in DATPoints]
               dfo.loc[dfo["tornado"] == 1, "DATpointInjuries"]             = [joinDatColumnValues(p, "injuries") for p in DATPoints]
               dfo.loc[dfo["tornado"] == 1, "DATpointDeaths"]               = [joinDatColumnValues(p, "deaths") for p in DATPoints]
               dfo.loc[dfo["tornado"] == 1, "DATpointDamageIndicators"]     = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in p["damage_txt"].values]) for p in DATPoints]
               dfo.loc[dfo["tornado"] == 1, "DATpointDegreeOfDamage"]       = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in p["dod_txt"].values])    for p in DATPoints]
               dfo.loc[dfo["tornado"] == 1, "DATpointDegreeOfDamageRating"] = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in p["dod"].values])        for p in DATPoints]
               dfo.loc[dfo["tornado"] == 1, "DATpointComments"]             = [np.nan if len(p) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in p["comments"].values])   for p in DATPoints]
         except Exception as e:
            print(e)
            print("ERROR! Something went wrong with the DAT data. Not adding DAT data.")

   if outlookFolder or mdFolder or watchFolder or warningsFolder:
      years = set([int(t[:4]) for t in dfo["timestamp"]])
      print(years)
      yearmonths = set([t[:6] for t in dfo["timestamp"]])
      print(yearmonths)
      dfo["point"] = np.array(list([Point(lon, lat) for lon, lat in zip(dfo["longitude"], dfo["latitude"])]), dtype = object)
      dfo["ids"] = [tid if not pd.isnull(tid) else id for tid, id in zip(dfo["oneTorID"], dfo["stormEventsReportID"])]
      if "tornadoBeginTime" in dfo.columns:
         torbeginunix = [timegm(time.strptime(t, "%Y%m%d-%H%M")) if not pd.isnull(t) else np.nan for t in dfo["tornadoBeginTime"]]
         starttimes = [t1 if tor == 0 else t2 for t1, t2, tor in zip(dfo["beginUnix"], torbeginunix, dfo["tornado"])]
      else:
         starttimes = [min(dfo[dfo["ids"] == id]["beginUnix"]) if not pd.isnull(id) else np.nan for id in dfo["ids"]]

   if outlookFolder:
      dfoutl = pd.DataFrame()
      missing = False
      for year in years:
         outlookFile = glob.glob("{}/{}/{}*.csv".format(outlookFolder, year, year))
         if len(outlookFile) > 1:
            print("Multiple files found for this year. Change folder strucure or the code. \n{}".format(outlookFile))
            exit()
         elif len(outlookFile) == 0:
            print("Data for {} not found in {}.".format(year, outlookFolder))
            missing = True
            break
         else:
            outlookFile = outlookFile[0]
         try:
            dftemp = pd.read_csv(outlookFile, encoding='ISO-8859-1', na_values = ["-99900",-99900], low_memory=False)
         except OSError as err:
            print("Unable to read {}.".format(outlookFile, err))
            exit(1)
         dfoutl = pd.concat([dfoutl, dftemp], ignore_index=True)
      if not missing:
         print("Creating list of valid outlooks...")
         beginym = dfoutl['beginTime'].str[:6]
         endym = dfoutl['endTime'].str[:6]
         mask = beginym.isin(yearmonths) | endym.isin(yearmonths)
         validotlks = dfoutl[mask].copy()
         print("Done creating outlook list.")
         geoms = ["Tornado_0.02","Tornado_0.05","Tornado_0.10","Tornado_0.15","Tornado_0.25","Tornado_0.30","Tornado_0.35","Tornado_0.45","Tornado_0.60","Tornado_SIG",
                  "Hail_0.05","Hail_0.15","Hail_0.25","Hail_0.30","Hail_0.35","Hail_0.45","Hail_0.60","Hail_SIG",
                  "Wind_0.05","Wind_0.15","Wind_0.25","Wind_0.30","Wind_0.35","Wind_0.45","Wind_0.60","Wind_SIG",
                  "AnySevere_0.05","AnySevere_0.15","AnySevere_0.25","AnySevere_0.30","AnySevere_0.35","AnySevere_0.45","AnySevere_0.60","AnySevere_SIG",
                  "TSTM","MRGL","SLGT","ENH","MDT","HIGH"]
         print("Loading polygons:")
         for poly in tqdm(geoms):
            validotlks[poly] = [loads(p) if p != "No risk" and not pd.isnull(p) else p for p in validotlks[poly]]
         otlkCols = []
         d1times = ["0100", "2000", "1630", "1300", "1200"]
         d2times = ["0600/0700", "1730"]
         d3times = ["0730/0830", "1930"]
         for d in range(1, 3):
            if d == 1:
               times = d1times
            else:
               times = d2times
            for t in times:
               otlkCols.append("otlkD" + str(d) + '-' + t + "_Category")
               otlkCols.append("otlkD" + str(d) + '-' + t + "_Tornado")
               otlkCols.append("otlkD" + str(d) + '-' + t + "_SigTornado")
               otlkCols.append("otlkD" + str(d) + '-' + t + "_Hail")
               otlkCols.append("otlkD" + str(d) + '-' + t + "_SigHail")
               otlkCols.append("otlkD" + str(d) + '-' + t + "_Wind")
               otlkCols.append("otlkD" + str(d) + '-' + t + "_SigWind")
               if d != 1:
                  otlkCols.append("otlkD2-" + t + "_Severe")
                  otlkCols.append("otlkD2-" + t + "_SigSevere")
         for t in d3times:
            otlkCols.append("otlkD3-" + t + "_Category")
            otlkCols.append("otlkD3-" + t + "_Severe")
            otlkCols.append("otlkD3-" + t + "_SigSevere")
         for d in range(4, 9):
            otlkCols.append("otlkD" + str(d) + "Severe")
         newCols = {col: pd.Series([np.nan] * len(dfo), dtype=object) for col in otlkCols}
         #dftemp = pd.DataFrame(newCols)
         # geoms.reverse()
         print("Linking outlooks to reports (2):")
         txtcats = {"TSTM" : 1, "MRGL" : 2, "SLGT" : 3, "ENH" : 4, "MDT" : 5, "HIGH" : 6}
         txtcatsinv = {v: k for k, v in txtcats.items()}
         cats = ["TSTM", "MRGL", "SLGT", "ENH", "MDT", "HIGH"]
         startTimeThreshold = validotlks["beginUnix"]
         endTimeThreshold   = validotlks["endUnix"]
         timeotlks = [validotlks[(startTimeThreshold <= u) & (u <= endTimeThreshold)].copy() 
                        for u in tqdm(dfo["unixTime"])]
         finalotlks = [{g: [x for _, x in t.iterrows() if pd.notnull(x[g]) and x[g] != "No risk" and x[g].contains(p)]
                        for g in geoms} if len(t) > 0 else {} for p, t in zip(tqdm(dfo["point"]), timeotlks)]
         tors = [g for g in geoms if "Tornado" in g and "SIG" not in g]
         wind = [g for g in geoms if "Wind"    in g and "SIG" not in g]
         hail = [g for g in geoms if "Hail"    in g and "SIG" not in g]
         sevr = [g for g in geoms if "Any"     in g and "SIG" not in g]
         types = {"Tornado" : tors, "Wind" : wind, "Hail" : hail, "Severe" : sevr}
         maxotlk = pd.Series(["No risk"] * len(dfo), dtype=object)
         print("Working through outlook columns:")
         check2024 = all(year < 2024 for year in years)
         check2020_1 = all(year > 2020 for year in years)
         check2020_2 = all(year < 2020 for year in years)
         
         for col in tqdm(otlkCols):
            if "1930" in col and check2024:
               continue
            if "D2" in col:
               if "Severe" in col and check2020_1:
                  continue
               if not "Severe" in col and not "Cat" in col and check2020_2:
                  continue
            if '-' in col:
               timepart = col.split('-')[1].split('_')[0]
               times = timepart.split('/') if '/' in timepart else [timepart]
               days = [f"{t}-DAY{col.split('-')[0][-1]}" for t in times]
               day = col[4:col.rfind('_')]
               if "Cat" in col:
                  newCols[col] = [[txtcats[c] for c in cats for r in l[c] if len(l[c]) > 0 and any(d in r["outlookID"] for d in days)] for l in finalotlks]
                  maxotlk  = [day if len(l) > 0 else m for l, m in zip(newCols[col], maxotlk)]
                  newCols[col] = [txtcatsinv[max(l)] if len(l) > 0 else "No risk" for l in newCols[col]]
               elif "Sig" in col:
                  sig = col[col.rfind('_') + 4:] + "_SIG"
                  if "Severe" in col:
                     sig = "Any" + sig
                  newCols[col] = [[1 for r in l[sig] if len(l[sig]) > 0 and any(d in r["outlookID"] for d in days)] for l in finalotlks]
                  newCols[col] = [1 if len(l) > 0 else 0 for l in newCols[col]]
               else:
                  typ = types[col[col.rfind('_')+1:]]
                  newCols[col] = [[int(100*float(c[c.rfind('_')+1:])) for c in typ for r in l[c] if len(l[c]) > 0 and any(d in r["outlookID"] for d in days)] for l in finalotlks]
                  newCols[col] = [max(l) if len(l) > 0 else 0 for l in newCols[col]]
               if "1930" in col and int(year) == 2024:
                  newCols[col] = [np.nan if u < 1723636800 else n for n, u in zip(newCols[col], starttimes)]
               if "D2" in col and int(year) == 2020:
                  if "Severe" in col:
                     newCols[col] = [n if u < 1580472000 else np.nan for n, u in zip(newCols[col], starttimes)]
                  else:
                     newCols[col] = [n if u >= 1580472000 else np.nan for n, u in zip(newCols[col], starttimes)] 
            else:
               d = col[5]
               day = "D" + d
               newCols[col] = [[int(100*float(c[c.rfind('_')+1:])) for c in sevr for r in l[c] if len(l[c]) > 0 and d in r["type"]] for l in finalotlks]
               maxotlk  = [day if len(l) > 0 else m for l, m in zip(newCols[col], maxotlk)]
               newCols[col] = [max(l) if len(l) > 0 else 0 for l in newCols[col]]
         dftemp = pd.DataFrame()
         dftemp["earliestOutlook"] = maxotlk
         dftemp = pd.concat([dftemp, pd.DataFrame(newCols)], axis=1)
         dfo = pd.concat([dfo, dftemp], axis=1)
   
   if mdFolder:
      dfmd = pd.DataFrame()
      missing = False
      for year in years:
         mdFile = glob.glob("{}/{}/{}*_pop.csv".format(mdFolder, year, year))
         if len(mdFile) > 1:
            print("Multiple files found for this year. Change folder strucure or the code. \n{}".format(mdFile))
            exit()
         elif len(mdFile) == 0:
            print("Data for {} not found in {}.".format(year, mdFolder))
            missing = True
            break
         else:
            mdFile = mdFile[0]
         try:
            dftemp = pd.read_csv(mdFile, encoding = "ISO-8859-1", na_values = ["-99900",-99900], low_memory=False)
         except OSError as err:
            print("Unable to read {}.".format(mdFile, err))
            exit(1)
         dfmd = pd.concat([dfmd, dftemp], ignore_index=True)
      if not missing:
         print("Creating list of valid MDs...")
         beginym = dfmd['beginTime'].str[:6]
         endym = dfmd['endTime'].str[:6]
         mask = beginym.isin(yearmonths) | endym.isin(yearmonths)
         validMDs = dfmd[mask].copy()
         print("Done creating MD list.")
         validMDs['geometry'] = validMDs['geometry'].apply(lambda x: loads(x) if pd.notna(x) else None)
         dftemp = pd.DataFrame()
         dftemp["md"] = 0
         mdCols = ["mdID", "mdType", "mdProbability", "mdTornadoIntensity", "mdHailSize", "mdWindGust", "mdArea", "mdPointLeadTime", "mdOverallLeadTime"]
         newCols = {col: pd.Series([np.nan] * len(dfo), dtype=object) for col in mdCols}
         dftemp = pd.concat([dftemp, pd.DataFrame(newCols)], axis=1)
         print("Linking MDs to reports (2):")
         startTimeThreshold = validMDs["beginUnix"]
         # Adding 6 hours to the end of the MD
         endTimeThreshold   = validMDs["endUnix"] + (360 * 60)
         timeMDs = [validMDs[(startTimeThreshold <= u) & (u <= endTimeThreshold)].copy() 
                        for u in tqdm(dfo["unixTime"])]
         finalMDs = [t[(t["geometry"].notna()) & (shapely.contains(t["geometry"], p))].copy() if len(t) > 0 else [] for p, t in zip(tqdm(dfo["point"]), timeMDs)]
         print("Calculating lead times:")
         pointleadtimes = [[int((t - s)/60) for s in w["beginUnix"]] if len(w) > 0 else [] for t, w in zip(tqdm(dfo["unixTime"]), finalMDs)]
         leadtimes = [[int((t - s)/60) for s in w["beginUnix"]] if len(w) > 0 else [] for t, w in zip(starttimes, finalMDs)]

         dftemp["md"]                 = [1 if len(w) > 0 else 0 for w in finalMDs]
         dftemp["mdID"]               = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["mdID"].tolist()]) for w in finalMDs]
         dftemp["mdType"]             = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["type"].tolist()])                 for w in finalMDs]
         dftemp["mdProbability"]      = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["probability"].tolist()])          for w in finalMDs]
         dftemp["mdTornadoIntensity"] = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["peakTornadoIntensity"].tolist()]) for w in finalMDs]
         dftemp["mdHailSize"]         = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["peakHailSize"].tolist()])         for w in finalMDs]
         dftemp["mdWindGust"]         = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["peakWindGust"].tolist()])         for w in finalMDs]
         dftemp["mdArea"]             = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["areakm2"].tolist()])              for w in finalMDs]
         dftemp["mdPointLeadTime"]    = [";;".join(map(str, lt)) if len(lt) > 0 else np.nan for lt in pointleadtimes]
         dftemp["mdOverallLeadTime"]  = [";;".join(map(str, lt)) if len(lt) > 0 else np.nan for lt in leadtimes]
         dfo = pd.concat([dfo, dftemp], axis=1)
   if watchFolder:
      dfwatch = pd.DataFrame()
      missing = False
      for year in years:
         watchFile = glob.glob("{}/{}/{}*_pop.csv".format(watchFolder, year, year))
         watchFile = [f for f in watchFile if "rnd" not in f]
         if len(watchFile) > 1:
            print("Multiple files found for this year. Change folder strucure or the code. \n{}".format(watchFile))
            exit()
         elif len(watchFile) == 0:
            print("Data for {} not found in {}.".format(year, watchFolder))
            missing = True
            break
         else:
            watchFile = watchFile[0]
         try:
            dftemp = pd.read_csv(watchFile, encoding='ISO-8859-1', na_values = ["-99900",-99900], low_memory=False)
         except OSError as err:
            print("Unable to read {}.".format(watchFile, err))
            exit(1)
         dfwatch = pd.concat([dfwatch, dftemp], ignore_index=True)
      if not missing:
         print("Creating list of valid watches...")
         beginym = dfwatch['beginTime'].str[:6]
         endym = dfwatch['endTime'].str[:6]
         mask = beginym.isin(yearmonths) | endym.isin(yearmonths)
         validWatches = dfwatch[mask].copy()
         print("Done creating watch list.")
         validWatches['geometry'] = validWatches['geometry'].apply(lambda x: loads(x) if pd.notna(x) else None)
         dftemp = pd.DataFrame()
         dftemp["watch"] = 0
         watchCols = ["watchID", "watchType", "watchPDS", "watchHailSize", "watchWindGust",
                     "watchProbTor", "watchProbSigTor", "watchProbWind", "watchProbSigWind",
                     "watchProbHail", "watchProbSigHail", "watchProbWindHail", "watchArea",
                     "watchPointLeadTime", "watchOverallLeadTime"]
         newCols = {col: pd.Series([np.nan] * len(dfo), dtype=object) for col in watchCols}
         dftemp = pd.concat([dftemp, pd.DataFrame(newCols)], axis=1)
         print("Linking watches to reports (2):")
         startTimeThreshold = validWatches["beginUnix"]
         endTimeThreshold   = validWatches["endUnix"]
         timeWatches = [validWatches[(startTimeThreshold <= u) & (u <= endTimeThreshold)].copy() 
                        for u in tqdm(dfo["unixTime"])]
         finalWatches = [t[(t["geometry"].notna()) & (shapely.contains(t["geometry"], p))].copy() if len(t) > 0 else [] for p, t in zip(tqdm(dfo["point"]), timeWatches)]
         print("Calculating lead times:")
         pointleadtimes = [[int((t - s)/60) for s in w["beginUnix"]] if len(w) > 0 else [] for t, w in zip(tqdm(dfo["unixTime"]), finalWatches)]
         leadtimes = [[int((t - s)/60) for s in w["beginUnix"]] if len(w) > 0 else [] for t, w in zip(starttimes, finalWatches)]
         
         dftemp["watch"]                = [1 if len(w) > 0 else 0 for w in finalWatches]
         dftemp["watchID"]              = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["watchID"].tolist()]) for w in finalWatches]
         dftemp["watchType"]            = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["type"].tolist()]) for w in finalWatches]
         dftemp["watchPDS"]             = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["PDS"].tolist()]) for w in finalWatches]
         dftemp["watchHailSize"]        = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["maxHailSize"].tolist()]) for w in finalWatches]
         dftemp["watchWindGust"]        = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["maxWindGust"].tolist()]) for w in finalWatches]
         dftemp["watchProbTor"]         = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob2+tor"].tolist()]) for w in finalWatches]
         dftemp["watchProbSigTor"]      = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob1+sigtor"].tolist()]) for w in finalWatches]
         dftemp["watchProbWind"]        = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob10+wind"].tolist()]) for w in finalWatches]
         dftemp["watchProbSigWind"]     = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob1+sigwind"].tolist()]) for w in finalWatches]
         dftemp["watchProbHail"]        = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob10+hail"].tolist()]) for w in finalWatches]
         dftemp["watchProbSigHail"]     = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob1+sighail"].tolist()]) for w in finalWatches]
         dftemp["watchProbWindHail"]    = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["prob6+windhail"].tolist()]) for w in finalWatches]
         dftemp["watchArea"]            = [np.nan if len(w) == 0 else ";;".join([str(r) if str(r) != "nan" else "-99900" for r in w["areakm2"].tolist()]) for w in finalWatches]
         dftemp["watchPointLeadTime"]   = [";;".join(map(str, lt)) if len(lt) > 0 else np.nan for lt in pointleadtimes]
         dftemp["watchOverallLeadTime"] = [";;".join(map(str, lt)) if len(lt) > 0 else np.nan for lt in leadtimes]
         dfo = pd.concat([dfo, dftemp], axis=1)

   if warningsFolder:  
      try:
         paths = sorted(glob.glob(warningsFolder + "/*/*_withText_tags.csv", recursive=True))
         years = []
         for year in pd.unique(dfo["year"]):
            years.append(year)
            if np.abs(timegm(time.strptime(min(dfo[dfo["year"] == year]["timestamp"].values), "%Y%m%d-%H%M")) - timegm(time.strptime("{}0101-0000".format(year), "%Y%m%d-%H%M"))) < 3600:
               years.append(str(int(year)-1))

         finalpaths = [p for y in years for p in paths if "{}_warnings".format(y) in p]
         dfwarn = pd.concat([pd.read_csv(p, encoding='ISO-8859-1', low_memory=False) for p in tqdm(finalpaths)], ignore_index=True)
      except OSError as err:
         print("Error reading warning files from {}:\n{}\nExiting.".format(warningsFolder, err))
         exit()
      print("Creating list of valid warnings...")
      # Extract year-month from BEGIN_TIME and END_TIME
      beginym = dfwarn['BEGIN_TIME'].str[:6]
      endym = dfwarn['END_TIME'].str[:6]
      mask = beginym.isin(yearmonths) | endym.isin(yearmonths)
      validwarns = dfwarn[mask].copy()
      print("Done creating warning list.")
      validwarns['geometry']   = validwarns['geometry'].apply(lambda x: loads(x))
      dftemp = pd.DataFrame()
      dftemp["warned"] = 0
      warningCols = ["warningID", "warningType", "warningArea", "warningTornadoTag", "warningHailTag", "warningWindTag", "warningDamageTag", "pointWarningLeadTime", "overallWarningLeadTime"]
      new_cols = {col: pd.Series([np.nan] * len(dfo), dtype=object) for col in warningCols}
      dftemp = pd.concat([dftemp, pd.DataFrame(new_cols)], axis=1)
      print("Linking warnings to reports (2):")
      start_time_threshold = validwarns["BEGIN_UNIX"] - (wtimeThreshold * 60)
      end_time_threshold   = validwarns["END_UNIX"] + (wtimeThreshold * 60)
      timewarns = [validwarns[(start_time_threshold <= u) & (u <= end_time_threshold)].copy() 
                   for u in tqdm(dfo["unixTime"])]
      finalwarns = [t[t["geometry"].apply(lambda geom: geom.contains(p))].copy() if len(t) > 0 else [] for p, t in zip(tqdm(dfo["point"]), timewarns)]
      print("Calculating lead times:")
      pointleadtimes = [[int((t - s)/60) for s in w["BEGIN_UNIX"]] if len(w) > 0 else [] for t, w in zip(tqdm(dfo["unixTime"]), finalwarns)]
      if "tornadoBeginTime" in dfo.columns:
         torbeginunix = [timegm(time.strptime(t, "%Y%m%d-%H%M")) if not pd.isnull(t) else np.nan for t in dfo["tornadoBeginTime"]]
         starttimes = [t1 if tor == 0 else t2 for t1, t2, tor in zip(dfo["beginUnix"], torbeginunix, dfo["tornado"])]
      else:
         starttimes = [min(dfo[dfo["ids"] == id]["beginUnix"]) if not pd.isnull(id) else np.nan for id in dfo["ids"]]
         endtimes   = [max(dfo[dfo["ids"] == id]["endUnix"]) if not pd.isnull(id) else np.nan for id in dfo["ids"]]
         dfo["tornadoBeginTime"] = [time.strftime("%Y%m%d-%H%M", time.gmtime(t)) if not pd.isnull(id) else "-99900" for t, id in zip(starttimes, dfo["oneTorID"])]
         dfo["tornadoEndTime"] = [time.strftime("%Y%m%d-%H%M", time.gmtime(t)) if not pd.isnull(id) else "-99900" for t, id in zip(endtimes, dfo["oneTorID"])]
      leadtimes = [[int((t - s)/60) for s in w["BEGIN_UNIX"]] if len(w) > 0 else [] for t, w in zip(starttimes, finalwarns)]
      dftemp["warned"]            = [1 if len(w) > 0 else 0 for w in finalwarns]
      dftemp["warningID"]         = [";;".join(map(str, w["ID"].tolist()))         if len(w) > 0 else np.nan for w in finalwarns]
      dftemp["warningType"]       = [";;".join(map(str, w["PHENOMENA"].tolist()))  if len(w) > 0 else np.nan for w in finalwarns]
      dftemp["warningArea"]       = [";;".join(map(str, [round(float(a), 4) for a in w["AREAKM2"]]))    if len(w) > 0 else np.nan for w in finalwarns]
      dftemp["warningTornadoTag"] = [";;".join(map(str, w["TORNADOTAG"].tolist())) if len(w) > 0 else np.nan for w in finalwarns]
      dftemp["warningHailTag"] = [";;".join(map(str, w["HAILTAG"].tolist())) if len(w) > 0 else np.nan for w in finalwarns]
      dftemp["warningWindTag"] = [";;".join(map(str, w["WINDTAG"].tolist())) if len(w) > 0 else np.nan for w in finalwarns]
      dftemp["warningDamageTag"]  = [";;".join(map(str, w["DAMAGETAG"].tolist()))  if len(w) > 0 else np.nan for w in finalwarns]
      dftemp["pointWarningLeadTime"]   = [";;".join(map(str, lt)) if len(lt) > 0 else np.nan for lt in pointleadtimes]
      dftemp["overallWarningLeadTime"] = [";;".join(map(str, lt)) if len(lt) > 0 else np.nan for lt in leadtimes]
      dfo = pd.concat([dfo, dftemp], axis=1)
   
   if outlookFolder or mdFolder or watchFolder or warningsFolder:
      dfo.drop(columns = ["point", "ids"], inplace=True)
   print("Final size of data:")
   print(len(dfo))            
   dfo = dfo.sort_values(by=["timestamp", "segmentNumber"])
   dfo.drop_duplicates(subset=["timestamp", "latitude", "longitude"], inplace=True, ignore_index=True)
   # Write out dataframe to csv
   print("Writing out {}/{}.csv".format(outputDir,outputFile))       
   dfo.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir,outputFile)), index=False, na_rep=-99900)

   return 0

def calculateDist(lat1, lon1, lat2, lon2):
   R = 6373.0
   
   rlat1 = radians(lat1)
   rlon1 = radians(lon1)
   rlat2 = radians(lat2)
   rlon2 = radians(lon2)
   
   dlon = rlon2 - rlon1
   dlat = rlat2 - rlat1
   
   a = sin(dlat / 2)**2 + cos(rlat1) * cos(rlat2) * sin(dlon / 2)**2
   c = 2 * atan2(sqrt(a), sqrt(1 - a))
   
   distance = R * c
   
   return distance

def calculateDistVec(lat1, lon1, lat2, lon2, labels = [], limit = None):
   R = 6373.0
   rlat1 = np.radians(lat1)
   rlon1 = np.radians(lon1)
   rlat2 = np.radians(lat2)
   rlon2 = np.radians(lon2)
   dlat = rlat2 - rlat1
   dlon = rlon2 - rlon1
   a = np.sin(dlat / 2)**2 + np.cos(rlat1) * np.cos(rlat2) * np.sin(dlon / 2)**2
   c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
   distance = np.round(R * c, 3)
   if len(labels) > 0:
      labels = np.array(labels)
      pairedResult = np.column_stack((distance, labels))
      if limit:
         pairedResult = pairedResult[pairedResult[:, 0] < limit]
      sortedResult = pairedResult[pairedResult[:, 0].argsort()]
      return sortedResult
   return distance

def readRadarCSV(radarFile, latName = "", lonName = "", radName = ""):
   try:
      dfr = pd.read_csv(radarFile, encoding = "utf8", na_values=[-99900, "-99900"])
   except OSError as err:
      print("Unable to read radar file {}.".format(radarFile, err))
      sys.exit(1)
   if latName:
      latName = latName.lower()
   if lonName:
      lonName = lonName.lower()
   if radName:
      radName = radName.lower()
   dfr.columns = dfr.columns.str.lower()
   if "network" in dfr.columns:
      dfr = dfr.query("network == 'NEXRAD'")
   latNames = [latName, "lat", "latitude", "lats", "latitudes"]
   lonNames = [lonName, "lon", "longitude", "lons", "longitudes"]
   radNames = [radName, "icao", "rda_id"]
   latName = next((key for key in latNames if key != "" and key in dfr), None)
   lonName = next((key for key in lonNames if key != "" and key in dfr), None)
   radName = next((key for key in radNames if key != "" and key in dfr), None)
   if not latName:
      print("Latitude column not found in {}.".format(radarFile))
      sys.exit(1)
   if not lonName:
      print("Longitude column not found in {}.".format(radarFile))
      sys.exit(1)
   if not radName:
      print("Radar ID column not found in {}.".format(radarFile))
      sys.exit(1)
   dualpol = True
   if "dualpol_date" not in dfr.columns:
      dualpol = False
      print("Cannot find DUALPOL_DATE in columns in {}.\nTurning off dual-pol filtering.".format(radarFile))
   return dfr, latName, lonName, radName, dualpol

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in filtered storm reports and expands them in time.")
   parser.add_argument("-b", metavar="DATbuffer",      type=float, nargs='?', default=0,  help="Buffer (deg) for buffering paths and polygons in DAT data.")    
   parser.add_argument('-c', metavar='watchFolder',    type=str,   nargs='?', default='', help='Folder with warnings.')
   parser.add_argument("-d", metavar="DATfolder",      type=str,   nargs='?', default='', help="Folder with yearly DAT data (ponits, paths, polys).")    
   parser.add_argument("-e", metavar="extraradarsKm",  type=float, nargs='?', default=0,  help="Include column of extra radars within x km.")    
   parser.add_argument('-l', metavar='outlookFolder',  type=str,   nargs='?', default='', help='Folder with outlooks.')    
   parser.add_argument('-m', metavar='mdFolder',       type=str,   nargs='?', default='', help='Folder with reports.')    
   parser.add_argument("-o", metavar="outputFile",     type=str,   nargs='?', default='', help="Output file name (default: [inFile]_Expanded.csv)")    
   parser.add_argument("-p", metavar="popfiles",       type=str,   nargs='?', default='', help="Folder with population density files.")
   parser.add_argument("-s", metavar="SPCmodeFile",    type=str,   nargs='?', default='', help="Path of file with SPC storm mode information.")
   parser.add_argument('-t', metavar='wtimeThreshold', type=int,   nargs='?', default=5,  help='Time threshold for linking reports (default: 5 min)')    
   parser.add_argument("-w", metavar="warningsFolder", type=str,   nargs='?', default='', help="Folder with yearly warning data (shapefiles).")    

   parser.add_argument("inFile",        type=str, nargs=1, help="Storm report csv")
   parser.add_argument("radarFilePath", type=str, nargs=1, help="List of NEXRAD radars csv")
   parser.add_argument("outputDir",     type=str, nargs=1, help="Output directory where the output file will be saved")
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.inFile[0]):
      print("Input file {} does not exist. Exiting.".format(args.inFile[0]))
      exit()

   # Check if the directory exists
   if not path.exists(args.outputDir[0]):
      # Ask the user if they want to create the directory
      create_dir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.outputDir[0])).strip().lower()
      
      if create_dir == 'y':
         try:
            makedirs(args.outputDir[0])
            print("Directory {} created successfully.".format(args.outputDir[0]))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()
   if args.m and not path.exists(args.m):
      print("Input MD folder {} does not exist. Exiting.".format(args.m))
      exit()
   if args.l and not path.exists(args.l):
      print("Input outlook folder {} does not exist. Exiting.".format(args.l))
      exit()  
   if args.c and not path.exists(args.c):
      print("Input watch folder {} does not exist. Exiting.".format(args.c))
      exit()   
   
   main(args.inFile[0], args.radarFilePath[0], args.outputDir[0], DATbuffer = args.b,
        DATfolder = args.d, extraradarsKm = args.e, outputFile = args.o,
        popfiles = args.p, wtimeThreshold = args.t, warningsFolder = args.w,
        watchFolder = args.c, mdFolder = args.m, outlookFolder = args.l, SPCmodeFile = args.s)