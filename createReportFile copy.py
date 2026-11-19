#############################################################################
#
# Reads in StormEvent files from NCEI from a specified folder and year range and writes
# a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.
# You can set a time threshold to not include severe reports within a certain time of a tornado.
#
# Example command: python createReportFile.py -d True /Users/theasandmael /Users/theasandmael/Documents/nexrad-stations.csv /Users/theasandmael/Downloads/StormEvents 2013
#
# Author:    Thea Sandmael - 20190509
# Last edit: Thea Sandmael - 20250212
#
#############################################################################

import argparse, datetime, glob, sys, time
import geopandas as gpd
import numpy as np
import pandas as pd
from calendar import timegm
from os import path, makedirs, listdir
from sys import argv
from math import sin, cos, sqrt, atan2, radians
from tqdm import tqdm

def main(years, stormDataDir, radarFilePath, outputDir, tcFile = '', dualPol = False,
         stormDataPrefix = '', outputFile = '', preTorDir = '', onetor = False, torTimeDiff = 3600,
         qcFile = True, nonsevere = False, timeFormat = '%d-%b-%y %H:%M:%S',
         cwafile = "/Users/thea.sandmael/code/telework_code/python/shapefiles_for_locations/w_10nv20/w_10nv20.shp",
         torOnly = False):
   # Read in CSV and store as a dataframe
   dfr, latName, lonName, radName, dualpolInfo = readRadarCSV(radarFilePath)
   
   checkValidRadar = False
   if 'LAST_DATE' in dfr.columns and 'FIRST_DATE' in dfr.columns:
      dfr.fillna({"LAST_DATE" : int(datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d"))}, inplace=True)
      checkValidRadar = True

   if outputFile == '':
      if len(years) > 1:
         if sorted(years) == list(range(min(years), max(years)+1)): outputFile += str(min(years)) + '-' + str(max(years)) + '_'
         else:
            for year in years: outputFile += str(year) + '_'  
      else: outputFile += str(years[0]) + '_'
      if nonsevere: outputFile += 'Storm_Reports'
      elif torOnly: outputFile += 'Tornado_Reports'
      else: outputFile += 'Severe_Storm_Reports'
      if dualPol: outputFile += '_Dual-pol_Only'
   print("This is the output file name: " + outputFile)
   dfs = pd.DataFrame()
   for year in years:
      try:
         if stormDataPrefix == '':
            stormDataFile = glob.glob(stormDataDir + '/StormEvents_details-ftp_v1.0_d' + str(year) + '*')[0]
         else:
            stormDataFile = glob.glob(stormDataDir + '/' + stormDataPrefix + str(year) + '*')[0]
      except OSError as err:
         print("Could not find file for year {}. File must be renamed or set StormDataPrefix to match your files.\n{}\nTrying a different path.".format(year, err))
         try:
            stormDataFile = glob.glob(stormDataDir + '/*' + year + '*')[0]
         except OSError as err:
            print("Could not find any file for year {}:\n{}\nExiting.".format(year, err))
            exit()
      # Read in CSV and store as a dataframe
      try:
         dfsAdd = pd.read_csv(stormDataFile, encoding='utf8', na_values=-99900, low_memory=False)
      except OSError as err:
         print("Error reading file {}:\n{}\nExiting.".format(stormDataFile, err))
         exit()
      dfs = pd.concat([dfs, dfsAdd])
   
   print("Number of reports (all types) before filters:")
   print(len(dfs))

   dfs["tz"] = [getTZoffset(t) for t in dfs["CZ_TIMEZONE"]]
   dfst = dfs.query('EVENT_TYPE == "Tornado"')
   dfss = dfs.query('EVENT_TYPE == "Waterspout"')
   dfss = dfss.reset_index(drop=True)
   dfsts = pd.concat([dfst, dfss], ignore_index=True)
   
   if not torOnly:
      filterhail = 'EVENT_TYPE == "Hail"'
      if not nonsevere: filterhail +=' & MAGNITUDE >= 1'
   
      filterwind = 'EVENT_TYPE == "Thunderstorm Wind"'
      if not nonsevere: filterwind +=' & MAGNITUDE >= 50'
      
      dfsh = dfs.query(filterhail)
      dfsh = dfsh.reset_index(drop=True)
      dfsw = dfs.query(filterwind)
      dfsw = dfsw.reset_index(drop=True)
      dfshw = pd.concat([dfsh, dfsw], ignore_index=True)

      if torTimeDiff > 0:
         beginTimeUTC = [timegm(time.strptime(stime, timeFormat)) - (60*60*timeZone)
                      for stime, timeZone, in zip(dfshw["BEGIN_DATE_TIME"], dfshw["tz"])]
         torTimes = [timegm(time.strptime(timestamp, timeFormat)) - (60*60*timeZone)
                     for beginTimeStamp, endTimeStamp, timeZone in zip(dfsts["BEGIN_DATE_TIME"],dfsts["END_DATE_TIME"],dfsts["tz"])
                     for timestamp in (beginTimeStamp, endTimeStamp)] 
         dfshw = dfshw.reindex(np.where(np.amin(np.abs(np.array(beginTimeUTC)[:,None] - np.array(torTimes)), axis=1) > torTimeDiff)[0])

      dfs = pd.concat([dfsts, dfshw], ignore_index=True)
   else:
      dfs = pd.concat([dfsts], ignore_index=True)
   
   print("Calculating radar distances (2):")
   begRadDist = [calculateDistVec(beginLat, beginLon, np.array(dfr[latName].values), np.array(dfr[lonName].values), np.array(dfr[radName].values))
                if not pd.isnull(beginLat) else np.nan for beginLat, beginLon in zip(tqdm(dfs["BEGIN_LAT"]),dfs["BEGIN_LON"])]
   endRadDist = [calculateDistVec(endLat, endLon, np.array(dfr[latName].values), np.array(dfr[lonName].values), np.array(dfr[radName].values))
                if not pd.isnull(endLat) else np.nan for endLat, endLon in zip(tqdm(dfs["END_LAT"]),dfs["END_LON"])]
   print(begRadDist[0][0][0])
   beginTimeUTC = [time.strftime('%Y%m%d-%H%M', time.gmtime(timegm(time.strptime(stime, timeFormat)) - (60*60*timeZone)))
                   for stime, timeZone, in zip(dfs["BEGIN_DATE_TIME"], dfs["tz"])]
   endTimeUTC   = [time.strftime('%Y%m%d-%H%M', time.gmtime(timegm(time.strptime(etime, timeFormat)) - (60*60*timeZone)))
                   for etime, timeZone, in zip(dfs["END_DATE_TIME"], dfs["tz"])]
   
   if checkValidRadar:
      dfr = dfr[(dfr["FIRST_DATE"] <= int(processDate)) & (dfr["LAST_DATE"] >= int(processDate))] 
   
   if dualpolInfo:
      isdualpol = [(int(bstamp[:8]) >= dfr.loc[dfr['icao'] == brad[:, 1][0], 'dualpol_date'].values[0]) or
                   (int(estamp[:8]) >= dfr.loc[dfr['icao'] == erad[:, 1][0], 'dualpol_date'].values[0])
                   if isinstance(brad, np.ndarray) and isinstance(erad, np.ndarray) else False
                   for bstamp, estamp, brad, erad in zip(tqdm(beginTimeUTC), endTimeUTC, begRadDist, endRadDist)]
      if dualPol:
         print("Number of reports before dual-pol filter:")
         print(len(dfs))
         begRadDist = np.array(begRadDist)[np.where(isdualpol)[0]]
         endRadDist = np.array(endRadDist)[np.where(isdualpol)[0]]
         beginTimeUTC = np.array(beginTimeUTC)[np.where(isdualpol)[0]]
         endTimeUTC   = np.array(endTimeUTC)[np.where(isdualpol)[0]]
         dfs = dfs.reindex(np.where(isdualpol)[0])
         begRadDist = [beg if (int(btime[:8]) >= int(beg[2])) else [calculateDist(beginlat, beginlon, radarInfo[np.where(np.array(radarInfo) == end[1])[0][0]][1], radarInfo[np.where(np.array(radarInfo) == end[1])[0][0]][2]),end[1],end[2],end[3]] for btime, beg, end, beginlat, beginlon in zip(beginTimeUTC, begRadDist, endRadDist,dfs["BEGIN_LAT"],dfs["BEGIN_LON"])]
         endRadDist = [end if (int(etime[:8]) >= int(end[2])) else [calculateDist(endlat, endlon, radarInfo[np.where(np.array(radarInfo) == beg[1])[0][0]][1], radarInfo[np.where(np.array(radarInfo) == beg[1])[0][0]][2]),beg[1],beg[2],beg[3]] for etime, end, beg, endlat, endlon in zip(endTimeUTC, endRadDist, begRadDist,dfs["END_LAT"],dfs["END_LON"])]   
   print("Final number of reports:")
   print(len(dfs))
   
   df = pd.DataFrame()

   df["beginTimestamp"] = beginTimeUTC
   df["beginYear"]      = [btime[0:4]  for btime in beginTimeUTC]
   df["beginMonth"]     = [btime[4:6]  for btime in beginTimeUTC]
   df["beginDay"]       = [btime[6:8]  for btime in beginTimeUTC]
   df["beginTime"]      = [btime[9:13] for btime in beginTimeUTC]
   df["beginUnix"]      = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in beginTimeUTC]
   df["beginLongitude"] = dfs["BEGIN_LON"].values
   df["beginLatitude"]  = dfs["BEGIN_LAT"].values
   df["endTimestamp"]   = endTimeUTC
   df["endYear"]        = [etime[0:4]  for etime in endTimeUTC] 
   df["endMonth"]       = [etime[4:6]  for etime in endTimeUTC] 
   df["endDay"]         = [etime[6:8]  for etime in endTimeUTC] 
   df["endTime"]        = [etime[9:13] for etime in endTimeUTC] 
   df["endUnix"]        = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in endTimeUTC]
   df["endLongitude"]   = dfs["END_LON"].values
   df["endLatitude"]    = dfs["END_LAT"].values
   df["durationMin"]    = [int((e - b)/60.0) for b, e in zip(df["beginUnix"], df["endUnix"])]
   df["tornado"]        = [1 if event == "Tornado" or event == "Waterspout" else 0 for event in dfs["EVENT_TYPE"]]
   df["spout"]          = [1 if event == "Waterspout" or (event == "Tornado" and (not pd.isnull(details) and "spout" in details.lower())) else 0 for event, details in zip(dfs["EVENT_TYPE"], dfs["EVENT_NARRATIVE"])]
   df["anticyclonic"]   = [1 if event == "Tornado" and (not pd.isnull(details) and ("anticyclonic" in details.lower() or "anti-cyclonic" in details.lower())) else 0 for event, details in zip(dfs["EVENT_TYPE"], dfs["EVENT_NARRATIVE"])]
   df["hail"]           = [1 if event == "Hail"              else 0 for event in dfs["EVENT_TYPE"]]
   df["wind"]           = [1 if event == "Thunderstorm Wind" else 0 for event in dfs["EVENT_TYPE"]]
   df["severeType"]     = dfs["EVENT_TYPE"].replace(["Thunderstorm Wind", "Waterspout"], ["Wind", "Tornado"]).values
   mags                 = [ef[-1:] if pd.isnull(mag) and not pd.isnull(ef) else -1 if pd.isnull(mag) and pd.isnull(ef) else mag for mag, ef in zip(dfs["MAGNITUDE"],dfs["TOR_F_SCALE"])]
   df["magnitude"]      = [int(m) if m != "U" else -1 for m in mags]
   df["magnitudeType"]  = dfs["MAGNITUDE_TYPE"].values
   if nonsevere:
      df["severeType"]  = ["None" if ((tpe == "Wind" and float(mag) < 50) or (tpe == "Hail" and float(mag) < 1))
                           else tpe
                           for tpe, mag in zip(df["severeType"], df["magnitude"])]
   waterspout = [1 if event == "Waterspout" or (event == "Tornado" and (not pd.isnull(details) and ("waterspout" in details.lower() or "water spout" in details.lower()))) else 0 for event, details in zip(dfs["EVENT_TYPE"], dfs["EVENT_NARRATIVE"])]
   landspout  = [1 if event == "Tornado" and (not pd.isnull(details) and ("landspout" in details.lower() or "land spout" in details.lower())) else 0 for event, details in zip(dfs["EVENT_TYPE"], dfs["EVENT_NARRATIVE"])]
   df["type"]           = ["Non-Severe"               if (type == "None")
                           else "Waterspout"          if (wspout == 1) 
                           else "Landspout"           if (lspout == 1) 
                           else "Tornado"             if (type == "Tornado" and mag == "U" and lspout == 0) 
                           else "Tornado"             if (type == "Tornado" and float(mag) < 2) 
                           else "Significant Tornado" if (type == "Tornado" and float(mag) > 1)
                           else "Severe Non-Tornadic" if ((type == "Hail" and float(mag) < 2) or (type == "Wind" and float(mag) < 65))
                           else "Significant Severe Non-Tornadic"
                           for type, mag, lspout, wspout in zip(df["severeType"], df["magnitude"], landspout, waterspout)]
   df["tornadoLength"]  = dfs["TOR_LENGTH"].values
   df["tornadoWidth"]   = dfs["TOR_WIDTH"].values
   df["injuriesDirect"] = dfs["INJURIES_DIRECT"].values
   df["injuriesIndirect"] = dfs["INJURIES_INDIRECT"].values
   df["deathsDirect"]   = dfs["DEATHS_DIRECT"].values
   df["deathsIndirect"] = dfs["DEATHS_INDIRECT"].values
   df["damageProperty"] = dfs["DAMAGE_PROPERTY"].values
   df["damageCrops"]    = dfs["DAMAGE_CROPS"].values
   replDict = {'[kK]': '*1e3', '[mM]': '*1e6', '[bB]': '*1e9', '[hH]': '*1e2', '[\?]': ''}
   df['damageProperty'] = df['damageProperty'].replace(replDict, regex=True)
   df['damageCrops']    = df['damageCrops'].replace(replDict, regex=True)
   df["damageProperty"] = [eval(val) if type(val) == str and not val[0] == '*' else np.nan if type(val) == str and val[0] == '*' else val for val in df["damageProperty"].values]
   df["damageCrops"]    = [eval(val) if type(val) == str and not val[0] == '*' else np.nan if type(val) == str and val[0] == '*' else val for val in df["damageCrops"].values]
   df["source"]         = dfs["SOURCE"].values
   df["overview"]       = dfs["EPISODE_NARRATIVE"].values
   df["details"]        = dfs["EVENT_NARRATIVE"].values
   df["stormEventsReportID"]  = dfs["EVENT_ID"].values
   df["stormEventsEpisodeID"] = dfs["EPISODE_ID"].values
   df["QCd"] = 0
   df["corrected"] = 0
   df["QCnotes"] = np.nan
   
   if qcFile:
      try:
         dfqc = pd.read_csv(qcFile, encoding="utf8", na_values=[-99900,"-99900"])
         ids = dfqc["stormEventsReportID"].values
         df["QCd"]       = [0      if id not in ids else dfqc[dfqc["stormEventsReportID"] == id]["QCd"].values[0]       for id in df["stormEventsReportID"]]
         df["corrected"] = [np.nan if id not in ids else dfqc[dfqc["stormEventsReportID"] == id]["corrected"].values[0] for id in df["stormEventsReportID"]]
         df["QCnotes"]   = [np.nan if id not in ids else dfqc[dfqc["stormEventsReportID"] == id]["stormEventsReportID"].values[0] for id in df["stormEventsReportID"]]
         df["autoQCnotes"] = [np.nan if df["corrected"].iloc[i] == 0 else summarizeRowDifferences(df.iloc[i], dfqc.iloc[i], df.columns) for i in range(len(df))]
         ids = dfqc[dfqc["corrected"] == 1]["stormEventsReportID"].values
         df["beginTimestamp"] = [t if id not in ids else dfqc[dfqc["stormEventsReportID"] == id]["beginTimestamp"].values[0] for id, t in zip(df["stormEventsReportID"], df["beginTimestamp"])]
         df["beginYear"]      = [btime[0:4]  for btime in df["beginTimestamp"]]
         df["beginMonth"]     = [btime[4:6]  for btime in df["beginTimestamp"]]
         df["beginDay"]       = [btime[6:8]  for btime in df["beginTimestamp"]]
         df["beginTime"]      = [btime[9:13] for btime in df["beginTimestamp"]]
         df["beginUnix"]      = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in df["beginTimestamp"]]
         df["beginLongitude"] = [l if id not in ids else dfqc[dfqc["stormEventsReportID"] == id]["beginLongitude"].values[0] for id, l in zip(df["stormEventsReportID"], df["beginLongitude"])]
         df["beginLatitude"]  = [l if id not in ids else dfqc[dfqc["stormEventsReportID"] == id]["beginLatitude"].values[0] for id, l in zip(df["stormEventsReportID"], df["beginLatitude"])]
         df["endTimestamp"]   = [t if id not in ids else dfqc[dfqc["stormEventsReportID"] == id]["endTimestamp"].values[0] for id, t in zip(df["stormEventsReportID"], df["endTimestamp"])]
         df["endYear"]        = [etime[0:4]  for etime in df["endTimestamp"]] 
         df["endMonth"]       = [etime[4:6]  for etime in df["endTimestamp"]] 
         df["endDay"]         = [etime[6:8]  for etime in df["endTimestamp"]] 
         df["endTime"]        = [etime[9:13] for etime in df["endTimestamp"]] 
         df["endUnix"]        = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in df["endTimestamp"]]
         df["endLongitude"]   = [l if id not in ids else dfqc[dfqc["stormEventsReportID"] == id]["endLongitude"].values[0] for id, l in zip(df["stormEventsReportID"], df["endLongitude"])]
         df["endLatitude"]    = [l if id not in ids else dfqc[dfqc["stormEventsReportID"] == id]["endLatitude"].values[0] for id, l in zip(df["stormEventsReportID"], df["endLatitude"])]
         df["durationMin"]    = [int((e - b)/60.0) for b, e in zip(df["beginUnix"], df["endUnix"])]
      except OSError as err:
         print("Something is wrong with the QC file {}:\n{}\nSkipping adding QC info.".format(qcFile, err))
   if tcFile:
      try:
         dftc = pd.read_csv(tcFile, encoding="utf8", na_values=[-99900,"-99900"])
         ids = dftc["stormEventsReportID"].values
         df["QCd"]       = [0      if id not in ids else dftc[dftc["stormEventsReportID"] == id]["QCd"].values[0]       for id in df["stormEventsReportID"]]
         df["corrected"] = [np.nan if id not in ids else dftc[dftc["stormEventsReportID"] == id]["corrected"].values[0] for id in df["stormEventsReportID"]]
         df["QCnotes"]   = [np.nan if id not in ids else dftc[dftc["stormEventsReportID"] == id]["stormEventsReportID"].values[0] for id in df["stormEventsReportID"]]
         df["autoQCnotes"] = [np.nan if df["corrected"].iloc[i] == 0 else summarizeRowDifferences(df.iloc[i], dftc.iloc[i], df.columns) for i in range(len(df))]
         ids = dftc[dftc["corrected"] == 1]["stormEventsReportID"].values
         df["beginTimestamp"] = [t if id not in ids else dftc[dftc["stormEventsReportID"] == id]["beginTimestamp"].values[0] for id, t in zip(df["stormEventsReportID"], df["beginTimestamp"])]
         df["beginYear"]      = [btime[0:4]  for btime in df["beginTimestamp"]]
         df["beginMonth"]     = [btime[4:6]  for btime in df["beginTimestamp"]]
         df["beginDay"]       = [btime[6:8]  for btime in df["beginTimestamp"]]
         df["beginTime"]      = [btime[9:13] for btime in df["beginTimestamp"]]
         df["beginLongitude"] = [l if id not in ids else dftc[dftc["stormEventsReportID"] == id]["beginLongitude"].values[0] for id, l in zip(df["stormEventsReportID"], df["beginLongitude"])]
         df["beginLatitude"]  = [l if id not in ids else dftc[dftc["stormEventsReportID"] == id]["beginLatitude"].values[0] for id, l in zip(df["stormEventsReportID"], df["beginLatitude"])]
         df["endTimestamp"]   = [t if id not in ids else dftc[dftc["stormEventsReportID"] == id]["endTimestamp"].values[0] for id, t in zip(df["stormEventsReportID"], df["endTimestamp"])]
         df["endYear"]        = [etime[0:4]  for etime in df["endTimestamp"]] 
         df["endMonth"]       = [etime[4:6]  for etime in df["endTimestamp"]] 
         df["endDay"]         = [etime[6:8]  for etime in df["endTimestamp"]] 
         df["endTime"]        = [etime[9:13] for etime in df["endTimestamp"]] 
         df["endLongitude"]   = [l if id not in ids else dftc[dftc["stormEventsReportID"] == id]["endLongitude"].values[0] for id, l in zip(df["stormEventsReportID"], df["endLongitude"])]
         df["endLatitude"]    = [l if id not in ids else dftc[dftc["stormEventsReportID"] == id]["endLatitude"].values[0] for id, l in zip(df["stormEventsReportID"], df["endLatitude"])]
         df["beginUnix"]      = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in df["beginTimestamp"]]
         df["endUnix"]        = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in df["endTimestamp"]]
         df["durationMin"]    = [int((e - b)/60.0) for b, e in zip(df["beginUnix"], df["endUnix"])]
      except OSError as err:
            print("Something is wrong with the TC file {}:\n{}\nSkipping adding QC info.".format(tcFile, err))
  
   if onetor:
      torids = df["stormEventsReportID"].values
      conttor = []     
      for torid, starttime, slat, slon, tor in zip(tqdm(df["stormEventsReportID"], desc="TornadoID calculations (out of {})".format(len(df[df["tornado"] == 1]))), df["beginUnix"], df["beginLatitude"], df["beginLongitude"], df["tornado"]):
         id = torid
         if tor:
            for bid, endtime, elat, elon in zip(torids, df["endUnix"], df["endLatitude"], df["endLongitude"]):
               if (abs(starttime - endtime) <= 1):
                  #print("{} dist = {}".format(bid, calculateDist(elat,elon,slat,slon)))
                  if calculateDist(elat, elon, slat, slon) < 1:
                     id = bid
         else: id = np.nan
         conttor.append(id)
      
      df["previousSegment"] = [id1 if (id1 != id2 and not pd.isnull(id1)) else np.nan for id1, id2 in zip(conttor, df["stormEventsReportID"])]
      
      beginids = [id for p, id in zip(df["previousSegment"], df["stormEventsReportID"]) if pd.isnull(p)]
      
      idgroups = [[id1, id2] for id1, id2 in zip(conttor, df["stormEventsReportID"]) if not pd.isnull(id1)]
      
      # Make graph-like dict
      graph = {}
      for i1, i2 in idgroups:
          graph.setdefault(i1, set()).add(i2)
          graph.setdefault(i2, set()).add(i1)
      # Find clusters
      listgroup = {}
      clusters = []
      
      print("Clustering tornado report segments.")
      for start, ends in tqdm(graph.items()):
          # If vertex is already in a cluster skip
          if any(start in cluster for cluster in clusters):
              continue
          # Cluster set
          cluster = {start}
          # Process neighbors transitively
          queue = list(ends)
          while queue:
              v = queue.pop()
              # If vertex is new
              if v not in cluster:
                  # Add it to cluster and put neighbors in queue
                  cluster.add(v)
                  queue.extend(graph[v])
          # Save cluster
          clusters.append(cluster)
          id = list(set(cluster)&set(beginids))[0]
          for x in list(cluster):
             listgroup[x] = id

      df["oneTorID"] = [id if pd.isnull(seg) else listgroup[id] for id, seg in zip(conttor, df["previousSegment"])]
      df["multiSegment"] = [1 if not pd.isnull(id) and list(df["oneTorID"]).count(id) > 1 else 0 for id in df["oneTorID"]]
      df["totalDurationMin"]      = [sum(df[df["oneTorID"] == x]["durationMin"]) if not pd.isnull(x) else np.nan for x in df["oneTorID"]]
      df["maxMagnitudeAcrossSeg"] = [max(df[df["oneTorID"] == x]["magnitude"]) if not pd.isnull(x) else np.nan for x in df["oneTorID"]]
      df['maxMagnitudeAcrossSeg'] = df['maxMagnitudeAcrossSeg'].replace(-1, 'U')
      df["totalTornadoLength"]    = [round(sum(df[df["oneTorID"] == x]["tornadoLength"]), 2) if not pd.isnull(x) else np.nan for x in df["oneTorID"]]
      df["maxTornadoWidth"]       = [max(df[df["oneTorID"] == x]["tornadoWidth"]) if not pd.isnull(x) else np.nan for x in df["oneTorID"]]
      
      print("Adding totals for multisegment tornadoes:")
      for col in tqdm(["injuriesDirect", "injuriesIndirect", "deathsDirect", "deathsIndirect", "damageProperty", "damageCrops"]):
         df["total" + col[0].upper() + col[1:]] = [round(sum(df[df["oneTorID"] == x][col]), 2) if not pd.isnull(x) else np.nan for x in df["oneTorID"]]
   else:
      for col in ["oneTorID", "multiSegment", "totalDurationMin", "maxMagnitudeAcrossSeg", "totalTornadoLength", "maxTornadoWidth"]:
         df[col] = np.nan
      for col in ["injuriesDirect", "injuriesIndirect", "deathsDirect", "deathsIndirect", "damageProperty", "damageCrops"]:
         df["total" + col[0].upper() + col[1:]] = np.nan

   df['magnitude'] = df['magnitude'].replace(-1, 'U')
   df["stormID"]   = np.nan
   df["stormType"] = np.nan
   df["preTornadoTracked"] = np.nan
   df["county"] = dfs["CZ_NAME"].str.title().values
   df["state"]  = dfs["STATE"].str.title().values
   df["CWA"]    = dfs["WFO"].values
   
   if path.exists(cwafile):
      try:                                                                       
         cwash = gpd.read_file(cwafile)
      except OSError as err:
         print("Error reading CWA shapefile {}:\n{}\nExiting.".format(cwafile, err))
         exit()
      print("Finding NWS region:")
      df["NWSRegion"] = [cwash[cwash["CWA"] == c]["Region"].values[0] if c in cwash["CWA"].values else np.nan for c in tqdm(df["CWA"])]

   df["beginRadar"] = [rads[0][1] if isinstance(rads, np.ndarray) else np.nan for rads in begRadDist]
   df["beginRange"] = [round(rads[0][0], 3) if isinstance(rads, np.ndarray) else np.nan for rads in begRadDist]
   df["endRadar"]   = [rads[0][1] if isinstance(rads, np.ndarray) else np.nan for rads in endRadDist]
   df["endRange"]   = [round(rads[0][0], 3) if isinstance(rads, np.ndarray) else np.nan for rads in endRadDist]
   df["dualpol"] =  [1 if d else 0 for d in isdualpol]
   #if dualPol:
   #   df["dualpol"] = 1
   #else:
   #   df["dualpol"] = [1 if d else 0 for d in isdualpol]
   #   print("Calculating dual-pol radar distances (2):")
   #   try:
   #      begRadDisteg = [sorted([[calculateDist(lat, lon, info[1], info[2]), info[0]]
   #                          if ((calculateDist(lat, lon, info[1], info[2]) <= 250)
   #                             and (info[3] <= int(timestamp[0:8])))
   #                          else [np.nan, np.nan] for info in radarInfo])
   #                  for lat, lon, timestamp
   #                  in zip(tqdm(df["beginLatitude"]), df["beginLongitude"], df["beginTimestamp"])]   
   #   except OSError as err:
   #      print("{}.\nExiting.".format(err))
   #      exit()
   #   try:
   #      endRadDistnd = [sorted([[calculateDist(lat, lon, info[1], info[2]), info[0]]
   #                          if ((calculateDist(lat, lon, info[1], info[2]) <= 250)
   #                             and (info[3] <= int(timestamp[0:8])))
   #                          else [np.nan, np.nan] for info in radarInfo])
   #                  for lat, lon, timestamp
   #                  in zip(tqdm(df["endLatitude"]), df["endLongitude"], df["endTimestamp"])]   
   #   except OSError as err:
   #      print("{}.\nExiting.".format(err))
   #      exit()
   #   begradars = [begRadDisteg[i][0][1] for i in range(len(begRadDisteg))]
   #   endradars = [endRadDistnd[i][0][1] for i in range(len(endRadDistnd))]
   #   df["dualpolBeginRadar"] = [np.nan if beg == rad else beg for beg, rad in zip(begradars, df["beginRadar"])]
   #   begdist = [begRadDisteg[i][0][0] for i in range(len(begRadDisteg))]
   #   df["dualpolBeginRange"] = [np.nan if pd.isnull(rad) else dist for dist, rad in zip(begdist, df["dualpolBeginRadar"])]
   #   df["dualpolEndRadar"] = [np.nan if end == rad else end for end, rad in zip(endradars, df["endRadar"])]
   #   enddist = [endRadDistnd[i][0][0] for i in range(len(endRadDistnd))]
   #   df["dualpolEndRange"] = [np.nan if pd.isnull(rad) else dist for dist, rad in zip(enddist, df["dualpolEndRadar"])]
   #   df["anyDualpol"] = [1 if pd.isnull(b) or pd.isnull(e) or d else 0 for b, e, d in zip(df["dualpolBeginRadar"], df["dualpolEndRadar"], df["dualpol"])]
         
   if preTorDir:
      if path.isdir(preTorDir):
         files = listdir(preTorDir)
         if ".DS_Store" in files: files.remove(".DS_Store")
         files.sort()
         dfpre = pd.DataFrame()
         dfs = [pd.read_csv("{}/{}".format(preTorDir, file), encoding='utf8', na_values=[-99900,"-99900"])
             for file in files if file[-4:] == ".csv"]
         dfpre = pd.concat(dfs, ignore_index=True)
      else:
         try:
            dfpre = pd.read_csv(preTorDir, encoding="utf8")
         except OSError as err:
            print("Error reading pre-tornadic file \"{}\". Error:\n{}\n".format(preTorDir, err), flush=True)
            exit()

         dfpre.dropna(axis = 0, how = 'all', inplace = True)
      if onetor: idCol = "oneTorID"
      else: idCol = "stormEventsReportID"
      tpe = [dfpre["stormType"][dfpre["tornadoID"] == id].values[-1] if id in dfpre["tornadoID"].values else st for st, id in zip(df["stormType"], df["oneTorID"])]
      sid = [dfpre["stormID"][dfpre["tornadoID"] == id].values[0] if id in dfpre["tornadoID"].values else st for st, id in zip(df["stormID"], df["oneTorID"])]
      df["stormID"]   = sid
      df["stormType"] = tpe
      pretracked = dfpre["tornadoID"].unique()
      df["preTornadoTracked"] = [1 if ((id in pretracked) or (tr == 1)) else 0 if to else np.nan for id, tr, to in zip(df[idCol], df["preTornadoTracked"], df["tornado"])]
      df["QCd"] = [1 if ((id in pretracked) or (qc == 1)) else 0 for id, qc in zip(df[idCol], df["QCd"])]

   df.sort_values(by=['beginTimestamp'], inplace=True)   
   # Write out dataframe to csv
   df.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False, na_rep=-99900)

   return 0

def getTZoffset(timeZone):
   if timeZone[-3:].isdigit() or (timeZone[-3] in ['+', '-'] and timeZone[-2:].isdigit()):
      return int(timeZone[-3:])
   elif timeZone[-2:].isdigit() or (timeZone[-2] in ['+', '-'] and timeZone[-1].isdigit()):
      return int(timeZone[-2:])
   else:
      timezone_offsets = {
      "UTC": 0, "GMT": 0,  # Coordinated Universal Time (UTC), Greenwich Mean Time (GMT)
      "EST": -5, "EDT": -4,  # Eastern Standard Time, Eastern Daylight Time (during daylight saving)
      "CST": -6, "CDT": -5,  # Central Standard Time, Central Daylight Time
      "MST": -7, "MDT": -6,  # Mountain Standard Time, Mountain Daylight Time
      "PST": -8, "PDT": -7,  # Pacific Standard Time, Pacific Daylight Time
      "AKST": -9, "AKDT": -8,  # Alaska Standard Time, Alaska Daylight Time
      "HST": -10,  # Hawaii-Aleutian Standard Time
      "SST": -11,  # Samoa Standard Time
      "CHST": 10, "GST": 10,  # Chamorro Standard Time (Guam, CNMI)
      "AST": -4,  "ADT": -3   # Atlantic Standard Time, # Atlantic Daylight Time (used in Puerto Rico, US Virgin Islands)
      }
      if timeZone.upper() in timezone_offsets:
         return timezone_offsets[timeZone.upper()]
      else:
         print("Could not find timezone {}. Fix code to handle it. Exiting.".format(timeZone))
         exit()

def calculateDistVec(lat1, lon1, lat2, lon2, rads):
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
   # Convert radar_ids to a numpy array (ensuring it matches the length of distances)
   rads = np.array(rads)

   # Stack the distance and radar_ids
   pairedResult = np.column_stack((distance, rads))

   # Filter to keep only distances less than 300 km
   filteredResult = pairedResult[pairedResult[:, 0] < 300]

   # Sort by the first column (distance), which is the distance column
   sortedFilteredResult = filteredResult[filteredResult[:, 0].argsort()]
   
   return sortedFilteredResult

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

def readRadarCSV(radarFile, latName = '', lonName = '', radName = ''):
   try:
      dfr = pd.read_csv(radarFile, encoding = "utf8")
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
   if 'network' in dfr.columns:
      dfr = dfr.query('network == "NEXRAD"')
   latNames = [latName, "lat", "latitude", "lats", "latitudes"]
   lonNames = [lonName, "lon", "longitude", "lons", "longitudes"]
   radNames = [radName, "icao", "rda_id"]
   latName = next((key for key in latNames if key != '' and key in dfr), None)
   lonName = next((key for key in lonNames if key != '' and key in dfr), None)
   radName = next((key for key in radNames if key != '' and key in dfr), None)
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

# Function to compare rows
def summarizeRowDifferences(row1, row2, columns):
   differences = []
   for col in columns:
      val1 = row1[col]
      val2 = row2[col]
      if val1 != val2:
         differences.append(f"{col}: {val1} --> {val2}")
   return ";; ".join(differences)

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Reads in StormEvent files from NCEI from a specified folder and year range and writes a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.')
   parser.add_argument('-c', metavar='tcFile',          type=str,  nargs='?', default='',    help='Path to TC tor reports.')    
   parser.add_argument('-d', metavar='dualPol',         type=bool, nargs='?', default=False, help='Only use reports where dual-pol was available (default: False)')    
   parser.add_argument('-e', metavar='endYear',         type=int,  nargs='?', default=-1,    help='Specify end year for year range. Start year will be waht you specify in the required input.')    
   parser.add_argument('-f', metavar='timeFormat',      type=str,  nargs='?', default='%d-%b-%y %H:%M:%S', help='Time format in storm data files.')    
   parser.add_argument('-n', metavar='nonSevere',       type=bool, nargs='?', default=False, help='Include non-severe reports (default: False)')    
   parser.add_argument('-o', metavar='outputFile',      type=str,  nargs='?', default='',    help='Output file name (default: [years]_Severe_Storm_Reports.csv)')    
   parser.add_argument('-p', metavar='preTorDir',       type=str,  nargs='?', default='',    help='Directory for pre-tornadic files to extract storm ID and mode from.')    
   parser.add_argument('-q', metavar='qcFile',          type=str,  nargs='?', default='',    help='Path to QCd report file for applying report corrections.')    
   parser.add_argument('-r', metavar='onetor',          type=bool, nargs='?', default=False, help='Include tornado segment cluster information')    
   parser.add_argument('-s', metavar='stormDataPrefix', type=str,  nargs='?', default='',    help='Everything in the file name before the year (default: StormEvents_details-ftp_v1.0_d)')    
   parser.add_argument('-t', metavar='torTimeDiff',     type=int,  nargs='?', default=3600,  help='Time threshold for non-tornadic reports to be included around a tornado report (default: 3600 seconds)')    
   parser.add_argument('-y', metavar='torOnly',         type=bool, nargs='?', default=False, help='Only create tornado reports.')    
   parser.add_argument('outputDir',     type=str, nargs=1,   help='Output directory where the output file will be saved')
   parser.add_argument('radarFilePath', type=str, nargs=1,   help='Path to list of radar info')
   parser.add_argument('stormDataDir',  type=str, nargs=1,   help='Directory where storm reports are located')
   parser.add_argument('years',         type=int, nargs='+', help='Years to include for storm reports')
   args = parser.parse_args(argv[1:])

  # Check if required input paths are valid
   if not path.exists(args.stormDataDir[0]):
      print("Input directory with Storm Events Database file(s) {} does not exist. Exiting.".format(args.stormDataDir[0]))
      exit()

   if not path.exists(args.radarFilePath[0]):
      print("Input radar info file {} does not exist. Exiting.".format(args.radarFilePath[0]))
      exit()

   # Check if the output directory exists
   if not path.exists(args.outputDir[0]):
      # Ask the user if they want to create the directory
      createDir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.outputDir[0])).strip().lower()
      
      if createDir == 'y':
         try:
            makedirs(args.outputDir[0])
            print("Directory '{args.outputDir[0]}' created successfully.".format(args.outputDir[0]))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()
   if not args.e == -1 and len(args.years) == 1:
      years = list(range(args.years[0], args.e + 1))
   else:
      years = args.years

   main(years, args.stormDataDir[0], args.radarFilePath[0], args.outputDir[0],
        tcFile = args.c, dualPol = args.d, stormDataPrefix = args.s, outputFile = args.o,
        preTorDir = args.p, onetor = args.r, torTimeDiff = args.t, qcFile = args.q,
        nonsevere = args.n, timeFormat = args.f, torOnly = args.y)