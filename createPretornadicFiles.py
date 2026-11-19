#############################################################################
#
# Description: This script expands pre-tornadic storm report data using radar,
#              tornado, location, and population density data. It processes the
#              input data, integrates additional information, and outputs an enriched dataset.
#
# Example command: python createPretornadicFiles.py -d True -e 300 -l /path/to/locationfiles
#                         -o output.csv -p /path/to/popfiles -t /path/to/tornadoFile.csv
#                         inFile.csv radarFilePath.csv outputDir
#
# Author:     Thea Sandmael - 20220809
# Last Edit:  Thea Sandmael - 20250529
#
#############################################################################

import datetime
import argparse, glob, re, sys, time, traceback
import geopandas as gpd
import pandas as pd
import numpy as np
import rioxarray as rxr
import xarray as xr
from calendar import timegm
from os import listdir, makedirs, path
from math import sin, cos, sqrt, atan2, radians
from scipy import interpolate
from shapely.geometry import Point
from sys import argv
from tqdm import tqdm

def main(inFile, radarFilePath, outputDir, dualpol = False, extraradarsKm = 0,
         locationfiles = '', outputFile = '', popfiles = '', tornadoFile = ''):
   
   if tornadoFile:
      try:
         dftor = pd.read_csv(tornadoFile, encoding="utf8", low_memory=False)
      except OSError as err:
         print("Error reading tornado report file {}:\n{}\nExiting.".format(tornadoFile, err))
         exit()
   # Read in CSV and store as a dataframe
   dfr, latName, lonName, radName, dualpolInfo = readRadarCSV(radarFilePath)
   checkValidRadar = False
   if "last_date" in dfr.columns and "first_date" in dfr.columns:
      dfr.fillna({"last_date" : int(datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d"))}, inplace=True)
      checkValidRadar = True
   else:
      print("Change radar file to one including 'first_date' and 'last_date'")
   
   try:
      df = pd.read_csv(inFile, encoding="utf8")
   except OSError as err:
      print("Error reading pre-tornadic file {}:\n{}\nExiting.".format(inFile, err))
      exit()
      
   df.dropna(axis = 0, how = 'all', inplace = True)
   if "radar" in df.columns:
      df.drop(labels=["radar","rangeKm"],axis=1,inplace=True)
   
   if "unixTime" not in df.columns:
      df["unixTime"] = [int(pd.to_datetime(timestamp_str, format="%Y%m%d-%H%M", utc=True).timestamp()) for timestamp_str in df["timestamp"]]
      
   if outputFile == '':
      outputFile = inFile[inFile.rfind('/')+1:inFile.rfind('.')] + "_expanded"

   df["minPreTornado"]  = [int(minPreTornado) for minPreTornado in df["minPreTornado"]]
   df["minPostTornado"] = [int(minPostTornado) for minPostTornado in df["minPostTornado"]]
   
   df.sort_values(['stormID', 'tornadoID', 'timestamp'], ascending=[1, 1, 1], inplace=True, ignore_index=True)
   
   dfotimestamps = []
   dfounixtimes  = []
   dfolats       = []
   dfolons       = []
   dfominpretor  = []
   dfominposttor = []
   dfoprevtor    = []
   dfostormid    = []
   dfotornadoid  = []
   dfostormtype  = []
   dfotpostornadoid = []
   
   print("Extrapolating columns:")
   for id in tqdm(df["tornadoID"].unique()):
      try:
         dfseg = df[df["tornadoID"] == id].copy()

         if (len(dfseg) < 2):
            if (dfseg["minPreTornado"].iloc[0] == 1) or not tornadoFile:
               dfotimestamps.extend(dfseg["timestamp"].values)
               dfounixtimes.extend(dfseg["unixTime"].values)
               dfolats.extend(dfseg["latitude"].values)
               dfolons.extend(dfseg["longitude"].values)
               dfominpretor.extend(dfseg["minPreTornado"].values)
               dfominposttor.extend(dfseg["minPostTornado"].values)
               dfoprevtor.extend(dfseg["previousTornado"].values)
               dfostormid.extend(dfseg["stormID"].values)
               dfostormtype.extend(dfseg["stormType"].values)
               dfotornadoid.extend(dfseg["tornadoID"].values)
               dfotpostornadoid.extend(dfseg["postTornadoID"].values)
               continue
            else:
               if id == -99900:
                  print("No tornado ID found. Skipping {}".format(dfseg.iloc[0]))
                  continue
               
               dftorseg = dftor[dftor["oneTorID"] == id].copy()

               if dfseg["postTornadoID"].iloc[0] == -99900:
                  timevals = interpolate.interp1d(np.hstack([0, dfseg["minPreTornado"]]),
                                               np.hstack(np.array([timegm(time.strptime(dftorseg["beginTimestamp"].min(), '%Y%m%d-%H%M')), dfseg["unixTime"].values], dtype=object)), fill_value = "extrapolate")
                  latvals  = interpolate.interp1d(np.hstack([0, dfseg["minPreTornado"]]),
                                               np.hstack(np.array([dftorseg[dftorseg["beginTimestamp"] == dftorseg["beginTimestamp"].min()]["beginLatitude"].values, dfseg["latitude"].values], dtype=object)), fill_value = "extrapolate")
                  lonvals  = interpolate.interp1d(np.hstack([0, dfseg["minPreTornado"]]),
                                               np.hstack(np.array([dftorseg[dftorseg["beginTimestamp"] == dftorseg["beginTimestamp"].min()]["beginLongitude"].values, dfseg["longitude"].values], dtype=object)), fill_value = "extrapolate")
               else:
                  dftorpost = dftor[dftor["oneTorID"] == dfseg["postTornadoID"].iloc[0]].copy()
                  firstInd = min(dfseg["minPostTornado"])

                  timevals = interpolate.interp1d(np.hstack([0, dfseg["minPreTornado"], max(dfseg["minPreTornado"]) + firstInd]),
                                               np.hstack(np.array([timegm(time.strptime(dftorseg["beginTimestamp"].min(), '%Y%m%d-%H%M')), dfseg["unixTime"].values, timegm(time.strptime(dftorpost["endTimestamp"].max(), '%Y%m%d-%H%M'))], dtype=object)), fill_value = "extrapolate")      
                  latvals  = interpolate.interp1d(np.hstack([0, dfseg["minPreTornado"], max(dfseg["minPreTornado"]) + (firstInd)]),
                                               np.hstack(np.array([dftorseg[dftorseg["beginTimestamp"] == dftorseg["beginTimestamp"].min()]["beginLatitude"].values, dfseg["latitude"].values, dftorpost[dftorpost["endTimestamp"] == dftorpost["endTimestamp"].max()]["endLatitude"].values], dtype=object)), fill_value = "extrapolate")      
                  lonvals  = interpolate.interp1d(np.hstack([0, dfseg["minPreTornado"], max(dfseg["minPreTornado"]) + (firstInd)]),
                                               np.hstack(np.array([dftorseg[dftorseg["beginTimestamp"] == dftorseg["beginTimestamp"].min()]["beginLongitude"].values, dfseg["longitude"].values, dftorpost[dftorpost["endTimestamp"] == dftorpost["endTimestamp"].max()]["endLongitude"].values], dtype=object)), fill_value = "extrapolate")      
         else:
            timevals = interpolate.interp1d(dfseg["minPreTornado"], dfseg["unixTime"], fill_value = "extrapolate")
            latvals  = interpolate.interp1d(dfseg["minPreTornado"], dfseg["latitude"], fill_value = "extrapolate")
            lonvals  = interpolate.interp1d(dfseg["minPreTornado"], dfseg["longitude"], fill_value = "extrapolate")
            if max(dfseg["previousTornado"]) == 1:
               postvals = interpolate.interp1d(dfseg["minPreTornado"], dfseg["minPostTornado"], fill_value = "extrapolate")
         if max(dfseg["previousTornado"]) == 0:
            if (len(dfseg) < 2):
               maxTime = max(dfseg["minPreTornado"])
            else:
               maxTime = 60 if (max(dfseg["minPreTornado"]) + abs(max(np.diff(dfseg["minPreTornado"]))) >= 60) else max(dfseg["minPreTornado"])
         else:
            maxTime = max(dfseg["minPreTornado"]) + (min(dfseg["minPostTornado"]) - 1)
         timeArr = np.linspace(maxTime, 1, maxTime)
         unixtimes  = timevals(timeArr)
         timestamps =  [time.strftime("%Y%m%d-%H%M", time.gmtime(t)) for t in unixtimes]
         lats = latvals(timeArr)
         lons = lonvals(timeArr)
         if max(dfseg["previousTornado"]) == 1:
            if (len(dfseg) < 2):
               minPostTor = timeArr[::-1]
            else:
               minPostTor = postvals(timeArr)
         else:
            minPostTor = [-99900 for i in range(len(timeArr))]
         dfotimestamps.extend(timestamps)
         dfounixtimes.extend(unixtimes)
         dfolats.extend(lats)
         dfolons.extend(lons)
         dfominpretor.extend(timeArr)
         dfominposttor.extend(minPostTor)
         dfoprevtor.extend([max(dfseg["previousTornado"]) for i in range(len(timeArr))])
         dfostormid.extend([dfseg["stormID"].iloc[0] for i in range(len(timeArr))])
         dfostormtype.extend([dfseg["stormType"].iloc[0] for i in range(len(timeArr))])
         if "tornadoID" in df.columns and (dfseg["tornadoID"].iloc[0] != -99900):
            dfotornadoid.extend([dfseg["tornadoID"].iloc[0] for i in range(len(timeArr))])
         else:
            dfotornadoid.extend([dfseg["tornadoID"].iloc[0] for i in range(len(timeArr))])
         dfotpostornadoid.extend([dfseg["postTornadoID"].iloc[0] for i in range(len(timeArr))])
      except Exception as e:
         traceback.print_exc()
         print(e)
         print("Something might be wrong with this data entry or a previous entry for this storm ID:")
         print(dfseg)

   dfo = pd.DataFrame()
   
   dfo["timestamp"]       = dfotimestamps
   dfo["year"]            = [timestamp[:4]  for timestamp in dfo["timestamp"]]
   dfo["month"]           = [timestamp[4:6] for timestamp in dfo["timestamp"]]
   dfo["day"]             = [timestamp[6:8] for timestamp in dfo["timestamp"]]
   dfo["time"]            = [timestamp[-4:] for timestamp in dfo["timestamp"]]
   dfo["unixTime"]        = dfounixtimes 
   dfo["season"]          = ["MAM" if int(month) in range(3,6) else "JJA" if int(month) in range(6,9) else "SON" if int(month) in range(9,12) else "DJF" for month in dfo["month"]]
   dfo["longitude"]       = dfolons
   dfo["latitude"]        = dfolats
   dfo["longitude"]       = dfo["longitude"] .round(5)
   dfo["latitude"]        = dfo["latitude"].round(5)
   dfo["stormID"]         = dfostormid   
   dfo["tornadoID"]       = dfotornadoid   
   dfo["stormType"]       = dfostormtype
   dfo["minPreTornado"]   = dfominpretor 
   dfo["previousTornado"] = dfoprevtor
   dfo["postTornadoID"]   = dfotpostornadoid
   dfo["minPostTornado"]  = dfominposttor
   
   dfo["preTornado"] = 1
   dfo["tornado"] = 0           

   radlats   = dfr[latName].values
   radlons   = dfr[lonName].values
   radlabels = dfr[radName].values
   radDist = [calculateDistVec(lat, lon, radlats, radlons, radlabels, 300)
              if not pd.isnull(lat) else np.nan for lat, lon in zip(tqdm(dfo["latitude"]),dfo["longitude"])]

   if checkValidRadar:
      print("Filtering out invalid radars (4):")
      radValid = [np.array(dfr.loc[(dfr["first_date"] <= int(btime[:8])) & (dfr["last_date"] >= int(btime[:8])), "icao"].values) for btime in tqdm(dfo["timestamp"])]
      radDist = [radarArray[np.isin(radarArray[:, 1], validRads)] if isinstance(radarArray, np.ndarray) else np.nan
                    for radarArray, validRads in zip(tqdm(radDist), radValid)]
   if dualpolInfo:
      print("Checking for dual-pol data (0-2)...")
      years = np.unique(df["year"].values)
      if all(year < 2011 for year in years):
         isdualpol = np.array([False for x in radDist])
         dualpolInfo = False
      elif all(year > 2014 for year in years):
         isdualpol = np.array([True for x in radDist])
         dualpolInfo = False
      else:
         radValid = [np.array(dfr.loc[(dfr["dualpol_date"] <= int(btime[:8])), "icao"].values) for btime in tqdm(dfo["timestamp"])]
         isdualpol = np.array([(radarArray.shape[0] > 0 and radarArray[0, 1] in validRads)
                               if isinstance(radarArray, np.ndarray) else False
                               for radarArray, validRads in zip(radDist, radValid)])
      print("Calculating dual-pol radar distances (2):")
      radDisteg = [radarArray[np.isin(radarArray[:, 1], validRads)][0] if not d and isinstance(radarArray, np.ndarray) and len(radarArray) > 0 and any(np.isin(radarArray[:, 1], validRads)) else np.nan
                      for radarArray, validRads, d in zip(tqdm(radDist), radValid, isdualpol)]
      dfo["dualpolRadar"] = [rads[1] if isinstance(rads, np.ndarray) and len(rads) > 0 else np.nan for rads in radDisteg]
      dfo["dualpolRangeKm"] = [round(rads[0], 3) if isinstance(rads, np.ndarray) and len(rads) > 0 else np.nan for rads in radDisteg]
      dfo["dualpolNotNearest"] =  [1 if not pd.isnull(d) else 0 for d in dfo["dualpolRadar"]]
   else:
      dfo["dualpolRadar"] = np.nan
      dfo["dualpolRangeKm"] = np.nan
      dfo["dualpolNotNearest"] = 0

   dfo["radar"]   = [rads[0][1] if isinstance(rads, np.ndarray) and len(rads) > 0 else np.nan for rads in radDist]
   dfo["rangeKm"] = [round(rads[0][0], 3) if isinstance(rads, np.ndarray) and len(rads) > 0 else np.nan for rads in radDist]
   dfo["dualpol"] = [1 if d else 0 for d in isdualpol]
  
   #if extraradarsKm >= 0:
   #   if dualpol:
   #      try:
   #         print("Calculating distance to every radar:")
   #         distdiff = [sorted([[calculateDist(lat, lon, info[1], info[2]), info[0]]
   #                             if ((calculateDist(lat, lon, info[1], info[2]) <= extraradarsKm)
   #                                and (info[3] <= int(timestamp[0:8])))
   #                             else [99900, "-99900"] for info in radarInfo])
   #                     for lat, lon, timestamp
   #                     in zip(tqdm(dfo["latitude"]), dfo["longitude"], dfo["timestamp"])]   
   #      except OSError as err:
   #         print("{}.\nExiting.".format(err))
   #         exit()
   #   else:
   #      try:
   #         print("Calculating distance to every radar:")
   #         distdiff = [sorted([[calculateDist(lat, lon, info[1], info[2]), info[0]]
   #                             if (calculateDist(lat, lon, info[1], info[2]) <= extraradarsKm)
   #                             else [99900, "-99900"] for info in radarInfo])
   #                     for lat, lon in zip(tqdm(dfo["latitude"]), dfo["longitude"])]   
   #      except OSError as err:
   #         print("{}.\nExiting.".format(err))
   #         exit()
   #   
   #   radars = [[distdiff[i][j][1] for j in range(len(distdiff[i]))
   #              if distdiff[i][j][0] != 99900] for i in range(len(distdiff))]
   #   try: 
   #      for radar, origRadar in zip(radars, dfo["radar"]):
   #         if origRadar in radar:
   #            radar.remove(origRadar)
   #   except:
   #      print("No radar column exists in {}".format(inFile))
   #
   #   dfo["extraRadars"] = ["-99900" if not radars[i] else ' '.join(radars[i]) for i in range(len(radars))]
   #   strcol = "numberOf"
   #   if dualpol: strcol += "DualPolRadarsWithin"
   #   else: strcol += "RadarsWithin"
   #   if round(extraradarsKm) == extraradarsKm: strcol += str(round(extraradarsKm)) + "Km"
   #   else: strcol += str(extraradarsKm) + "Km"
   #   dfo[strcol] = [len(i)+1 for i in radars]

   if locationfiles:
      try:
         cwafile = glob.glob(locationfiles + "/*/w_10nv20.shp")[0]
         stfile = glob.glob(locationfiles + "/*/cb_2018_us_state_500k.shp")[0]
         cofile = glob.glob(locationfiles + "/*/cb_2018_us_county_5m.shp")[0]
         mzfile = glob.glob(locationfiles + "/*/mz30mr21.shp")[0]
         
         cwash = gpd.read_file(cwafile)
         stsh = gpd.read_file(stfile)
         cosh = gpd.read_file(cofile)
         mzsh = gpd.read_file(mzfile)
         
         points = [Point(lon, lat) for lon, lat in zip(dfo["longitude"], dfo["latitude"])]
         cwapolys = cwash["geometry"]
         stpolys = stsh["geometry"]
         copolys = cosh["geometry"]
         mzpolys = mzsh["geometry"]
         
         states = []
         counties = []
         cwas = []
         nwsregions = []
         
         print("Calculating location information:")
         for p in tqdm(points):
            for i in stpolys.index:
               if stpolys[i].contains(p):
                  statestemp = stsh["NAME"][i]
                  for j in cosh[cosh["STATEFP"] == stsh["STATEFP"][i]].index:
                     if copolys[j].contains(p):
                        countiestemp = cosh["NAME"][j]
                        break
                     if j == copolys.index.stop-1:
                        countiestemp = "County not found"
                  break
               if i == stpolys.index.stop-1:
                  for j in mzpolys.index:
                     if mzpolys[j].contains(p):
                        statestemp = "Body of water"
                        countiestemp = mzsh["NAME"][j]
                        cwatemp = mzsh["WFO"][j]
                        regi = cwash[cwash["CWA"] == mzsh["WFO"][j]].index
                        nwsregionstemp = cwash["Region"][regi[0]]
                        break
                     if j == mzpolys.index.stop-1:
                        statestemp = -99900
                        countiestemp = -99900
                        cwatemp = -99900
                        nwsregionstemp = -99900
            for c in cwapolys.index:
               if cwapolys[c].contains(p):
                  cwatemp = cwash["CWA"][c]
                  nwsregionstemp = cwash["Region"][c]
                  break
            states.append(statestemp)
            counties.append(countiestemp)
            cwas.append(cwatemp)
            nwsregions.append(nwsregionstemp)
         dfo["CWA"] = cwas
         dfo["NWSregion"]  = nwsregions
         dfo["county"]  = counties
         dfo["state"]  = states
      except:
         print("Issue with location files. Not adding location info.")
   
   if popfiles:
      popfilesList = sorted([f for f in listdir(popfiles) if f.endswith(".tif")])
      years = [int((re.match(r".*([1-2][0-9]{3})", popfile[popfile.rfind('/')+1:])).group(1)) for popfile in popfilesList]
      
      if not years:
         print("No year found in population density file path name: {}\n{}\n".format(popfiles, err))
         try:
            years = [int(input("Enter a valid year to continue: "))]
         except ValueError as err:
            print("Not a valid input year.\n{}\nExiting.\n".format(err))
            exit()
            
      closestYear = [min(years, key=lambda x:abs(x-int(y))) for y in dfo["year"]]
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
      lats = xr.DataArray(dfo["latitude"], dims="points")
      
      #print("Interpolating population density:")
      for key in popden.keys():
         colname = "populationDensity" + key
         years = list(popden[key].keys())
         closestYear = [min(years, key=lambda x:abs(x-int(y))) for y in dfo["year"]]
         print("Calculating population density:")
         popinterp = {}
         for year in tqdm(years):
            popyearinterp = np.nan_to_num(popden[key][year].interp(x=lons, y=lats, method="linear").values[0], nan=-99900)
            popinterp[year] = {(la, lo) : val for la, lo, val in zip(dfo["latitude"], dfo["longitude"], popyearinterp)}
            
         dfo[colname] = [round(popinterp[year][(lat, lon)], 4) for lat, lon, year in zip(dfo["latitude"], dfo["longitude"], closestYear)]
         #dfo[colname] = [popden[key][year].interp(x=lon, y=lat, method="linear").values[0] for lat, lon, year in tqdm(zip(dfo["latitude"], dfo["longitude"], closestYear))]
   dfo.fillna(value=-99900, inplace=True)
   dfo.sort_values(['stormID', 'timestamp'], ascending=[1, 1], inplace=True, ignore_index=True)
   dfo.drop_duplicates(subset=["timestamp", "latitude", "longitude"], inplace=True, ignore_index=True)
   
   dfo["tortime"] = [t - m*60 for t, m in zip(dfo["unixTime"], dfo["minPreTornado"])]
   dfo["firsttortime"] = [min(dfo[dfo["stormID"] == id]["tortime"].values) for id in dfo["stormID"]]
   dfo.sort_values(["firsttortime", "stormID", "timestamp"], ascending=[1, 1, 1], inplace=True, ignore_index=True)
   dfo = dfo.drop(['tortime', 'firsttortime'], axis=1)

   print("Final size of data:")
   print(len(dfo))  
   # Write out dataframe to csv
   dfo.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir,outputFile)), index=False)

   return 0   

def calculateDistVec(lat1, lon1, lat2, lon2, labels = [], limit = None):
   R = 6373.0  # Radius of the Earth in kilometers

   # Convert latitudes and longitudes to radians (vectorized)
   rlat1 = np.radians(lat1)
   rlon1 = np.radians(lon1)
   rlat2 = np.radians(lat2)
   rlon2 = np.radians(lon2)

   # Calculate differences (vectorized)
   dlat = rlat2 - rlat1
   dlon = rlon2 - rlon1

   # Apply the Haversine formula (vectorized)
   a = np.sin(dlat / 2)**2 + np.cos(rlat1) * np.cos(rlat2) * np.sin(dlon / 2)**2
   c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))

   # Calculate distance (vectorized)
   distance = R * c

   if len(labels) > 0:
      # Convert radar_ids to a numpy array (ensuring it matches the length of distances)
      labels = np.array(labels)

      # Stack the distance and radar_ids
      pairedResult = np.column_stack((distance, labels))

      if limit:
         filteredResult = pairedResult[pairedResult[:, 0] < limit]

      # Sort by the first column (distance), which is the distance column
      sortedFilteredResult = filteredResult[filteredResult[:, 0].argsort()]
   
      return sortedFilteredResult
   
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

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in filtered storm reports and expands them in time.\
   \n Usage: {} <path_to_storm_reports_csv> <path_to_radar_csv> <output_directory>")
   parser.add_argument("-d",  metavar="dualpol",       type=bool, nargs="?",  default=False, help="Only add radars with dual-pol.")    
   parser.add_argument("-e",  metavar="extraradarsKm", type=float, nargs="?", default=300, help="Include column of extra radars within x km.")    
   parser.add_argument("-l",  metavar="locationfiles", type=str, nargs="?", default='/Users/thea.sandmael/telework_code/python/shapefiles_for_locations', help = "Folder with location shapefiles.")
   parser.add_argument("-o",  metavar="outputFile",    type=str, nargs="?", default='', help="Output file name (default: [inFile]_Expanded.csv)")    
   parser.add_argument("-p",  metavar="popfiles",      type=str, nargs="?", default='/Users/thea.sandmael/population_density', help = "Folder with population density files.")
   parser.add_argument("-t",  metavar="tornadoFile",   type=str, nargs="?", default='/Users/thea.sandmael/2011-2022_Tornado_Reports_QCd.csv', help="(Non-expanded) File with tornado reports.")    
   parser.add_argument("inFile",   type=str, nargs=1,   help="Directory or file with pre-tornadic csvs")
   parser.add_argument("radarFilePath", type=str, nargs=1,   help="List of NEXRAD radars csv")
   parser.add_argument("outputDir",     type=str, nargs=1,   help="Output directory where the output file will be saved")
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.inFile[0]):
      print("Input pre-tornadic file {} does not exist. Exiting.".format(args.inFile[0]))
      exit()
   if not path.exists(args.radarFilePath[0]):
      print("Input radar file {} does not exist. Exiting.".format(args.radarFilePath[0]))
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
      
   main(args.inFile[0], args.radarFilePath[0], args.outputDir[0], dualpol = args.d,
        extraradarsKm = args.e, locationfiles = args.l, outputFile = args.o,
        popfiles = args.p, tornadoFile = args.t)