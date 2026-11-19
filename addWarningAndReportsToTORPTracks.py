#############################################################################
#
# Description: 
#
# Example command: python addWarningAndReportsToTORPTracks.py -h
#
# Author:    Thea Sandmael - 20240123
# Last edit: Thea Sandmael - 20260120
#
#############################################################################

import argparse
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point, LineString
from shapely.wkt import loads
from math import sin, cos, sqrt, atan2, radians
from os import path, makedirs
from sys import argv, exit
from tqdm import tqdm

# A lot of this code can be made more efficient following methods in expandReports.py

def main(trackFile, outputDir, warningsFile = '', reportFile = '', pretornadoFile = '',
         outputFile = '', timeThreshold = 5, distanceThreshold = 20):
   try:
      dftrack = pd.read_csv(trackFile, encoding = "ISO-8859-1", na_values = ["-99900",-99900], low_memory=False)
      if "PhiDP_DivGradient_min" in dftrack.columns:
         cols = ["ID","ID_number","Time","TimeUnix","StartTime","StartTimeUnix","Lat","Lon","Elev","Probability",
                 "ProbabilityEF2+","Probability_05","Probability_10","Probability_15","Probability_20",
                 "Probability_25","Probability_30","MaxProb","Radar","RadarCWA","RangeKm","iAzCenter",
                 "iRanCenter","Speed","SpeedAssumed","SpeedAvg","Direction","DirectionAssumed","DirectionAvg",
                 "AggressiveFilter","NumAggressiveFilter","NearRadarFilter","LTARfilter","RangeFilter","NumTrack",
                 "NumMissing","NumVars","V_rot","V_rotDistance","AzShear_25th_percentile","AzShear_25th_percentile_percentile",
                 "AzShear_25th_percentile_rank","AzShear_25th_percentile_trend","AzShear_75th_percentile","AzShear_max",
                 "AzShear_max_percentile","AzShear_max_rank","AzShear_max_trend","AzShear_median","AzShear_median_percentile",
                 "AzShear_median_rank","AzShear_median_trend","AzShear_min","AzShear_min_percentile","AzShear_min_rank",
                 "AzShear_min_trend","DivShear_25th_percentile","DivShear_75th_percentile","DivShear_75th_percentile_percentile",
                 "DivShear_75th_percentile_rank","DivShear_75th_percentile_trend","DivShear_max","DivShear_max_percentile",
                 "DivShear_max_rank","DivShear_max_trend","DivShear_median","DivShear_median_percentile","DivShear_median_rank",
                 "DivShear_median_trend","DivShear_min","DivShear_min_percentile","DivShear_min_rank","DivShear_min_trend",
                 "PhiDP_AzGradient_25th_percentile","PhiDP_AzGradient_75th_percentile","PhiDP_AzGradient_max",
                 "PhiDP_AzGradient_median","PhiDP_AzGradient_median_percentile","PhiDP_AzGradient_median_rank",
                 "PhiDP_AzGradient_median_trend","PhiDP_AzGradient_min","PhiDP_Gradient_25th_percentile",
                 "PhiDP_Gradient_75th_percentile","PhiDP_Gradient_max","PhiDP_Gradient_max_percentile",
                 "PhiDP_Gradient_max_rank","PhiDP_Gradient_max_trend","PhiDP_Gradient_median","PhiDP_Gradient_median_percentile",
                 "PhiDP_Gradient_median_rank","PhiDP_Gradient_median_trend","PhiDP_Gradient_min","PhiDP_Gradient_min_percentile",
                 "PhiDP_Gradient_min_rank","PhiDP_Gradient_min_trend","PhiDP_MedianFiltered_25th_percentile",
                 "PhiDP_MedianFiltered_75th_percentile","PhiDP_MedianFiltered_max","PhiDP_MedianFiltered_max_percentile",
                 "PhiDP_MedianFiltered_max_rank","PhiDP_MedianFiltered_max_trend","PhiDP_MedianFiltered_median",
                 "PhiDP_MedianFiltered_min","PhiDP_MedianFiltered_min_percentile","PhiDP_MedianFiltered_min_rank",
                 "PhiDP_MedianFiltered_min_trend","PhiDP_RanGradient_25th_percentile","PhiDP_RanGradient_25th_percentile_percentile",
                 "PhiDP_RanGradient_25th_percentile_rank","PhiDP_RanGradient_25th_percentile_trend","PhiDP_RanGradient_75th_percentile","PhiDP_RanGradient_75th_percentile_percentile","PhiDP_RanGradient_75th_percentile_rank","PhiDP_RanGradient_75th_percentile_trend","PhiDP_RanGradient_max","PhiDP_RanGradient_median","PhiDP_RanGradient_median_percentile","PhiDP_RanGradient_median_rank","PhiDP_RanGradient_median_trend","PhiDP_RanGradient_min","PhiDP_RanGradient_min_percentile","PhiDP_RanGradient_min_rank","PhiDP_RanGradient_min_trend","RangeInterval","Reflectivity_AzGradient_25th_percentile","Reflectivity_AzGradient_75th_percentile","Reflectivity_AzGradient_max","Reflectivity_AzGradient_max_percentile","Reflectivity_AzGradient_max_rank","Reflectivity_AzGradient_max_trend","Reflectivity_AzGradient_median","Reflectivity_AzGradient_median_percentile","Reflectivity_AzGradient_median_rank","Reflectivity_AzGradient_median_trend","Reflectivity_AzGradient_min","Reflectivity_AzGradient_min_percentile","Reflectivity_AzGradient_min_rank","Reflectivity_AzGradient_min_trend","Reflectivity_Gradient_25th_percentile","Reflectivity_Gradient_75th_percentile","Reflectivity_Gradient_max","Reflectivity_Gradient_max_percentile","Reflectivity_Gradient_max_rank","Reflectivity_Gradient_max_trend","Reflectivity_Gradient_median","Reflectivity_Gradient_min","Reflectivity_Gradient_min_percentile","Reflectivity_Gradient_min_rank","Reflectivity_Gradient_min_trend","Reflectivity_MedianFiltered_25th_percentile","Reflectivity_MedianFiltered_75th_percentile","Reflectivity_MedianFiltered_max","Reflectivity_MedianFiltered_max_percentile","Reflectivity_MedianFiltered_max_rank","Reflectivity_MedianFiltered_max_trend","Reflectivity_MedianFiltered_median","Reflectivity_MedianFiltered_min","Reflectivity_MedianFiltered_min_percentile","Reflectivity_MedianFiltered_min_rank","Reflectivity_MedianFiltered_min_trend","Reflectivity_RanGradient_25th_percentile","Reflectivity_RanGradient_75th_percentile","Reflectivity_RanGradient_max","Reflectivity_RanGradient_median","Reflectivity_RanGradient_median_percentile","Reflectivity_RanGradient_median_rank","Reflectivity_RanGradient_median_trend","Reflectivity_RanGradient_min","Reflectivity_RanGradient_min_percentile","Reflectivity_RanGradient_min_rank","Reflectivity_RanGradient_min_trend","RhoHV_AzGradient_25th_percentile","RhoHV_AzGradient_25th_percentile_percentile","RhoHV_AzGradient_25th_percentile_rank","RhoHV_AzGradient_25th_percentile_trend","RhoHV_AzGradient_75th_percentile","RhoHV_AzGradient_75th_percentile_percentile","RhoHV_AzGradient_75th_percentile_rank","RhoHV_AzGradient_75th_percentile_trend","RhoHV_AzGradient_max","RhoHV_AzGradient_median","RhoHV_AzGradient_median_percentile","RhoHV_AzGradient_median_rank","RhoHV_AzGradient_median_trend","RhoHV_AzGradient_min","RhoHV_Gradient_25th_percentile","RhoHV_Gradient_75th_percentile","RhoHV_Gradient_max","RhoHV_Gradient_max_percentile","RhoHV_Gradient_max_rank","RhoHV_Gradient_max_trend","RhoHV_Gradient_median","RhoHV_Gradient_min","RhoHV_Gradient_min_percentile","RhoHV_Gradient_min_rank","RhoHV_Gradient_min_trend","RhoHV_MedianFiltered_25th_percentile","RhoHV_MedianFiltered_75th_percentile","RhoHV_MedianFiltered_max","RhoHV_MedianFiltered_max_percentile","RhoHV_MedianFiltered_max_rank","RhoHV_MedianFiltered_max_trend","RhoHV_MedianFiltered_median","RhoHV_MedianFiltered_median_percentile","RhoHV_MedianFiltered_median_rank","RhoHV_MedianFiltered_median_trend","RhoHV_MedianFiltered_min","RhoHV_MedianFiltered_min_percentile","RhoHV_MedianFiltered_min_rank","RhoHV_MedianFiltered_min_trend","RhoHV_RanGradient_25th_percentile","RhoHV_RanGradient_75th_percentile","RhoHV_RanGradient_max","RhoHV_RanGradient_median","RhoHV_RanGradient_median_percentile","RhoHV_RanGradient_median_rank","RhoHV_RanGradient_median_trend","RhoHV_RanGradient_min","SpectrumWidth_AzGradient_25th_percentile","SpectrumWidth_AzGradient_25th_percentile_percentile","SpectrumWidth_AzGradient_25th_percentile_rank","SpectrumWidth_AzGradient_25th_percentile_trend","SpectrumWidth_AzGradient_75th_percentile","SpectrumWidth_AzGradient_75th_percentile_percentile","SpectrumWidth_AzGradient_75th_percentile_rank","SpectrumWidth_AzGradient_75th_percentile_trend","SpectrumWidth_AzGradient_max","SpectrumWidth_AzGradient_median","SpectrumWidth_AzGradient_median_percentile","SpectrumWidth_AzGradient_median_rank","SpectrumWidth_AzGradient_median_trend","SpectrumWidth_AzGradient_min","SpectrumWidth_AzGradient_min_percentile","SpectrumWidth_AzGradient_min_rank","SpectrumWidth_AzGradient_min_trend","SpectrumWidth_Gradient_25th_percentile","SpectrumWidth_Gradient_75th_percentile","SpectrumWidth_Gradient_max","SpectrumWidth_Gradient_median","SpectrumWidth_Gradient_min","SpectrumWidth_Gradient_min_percentile","SpectrumWidth_Gradient_min_rank","SpectrumWidth_Gradient_min_trend","SpectrumWidth_MedianFiltered_25th_percentile","SpectrumWidth_MedianFiltered_75th_percentile","SpectrumWidth_MedianFiltered_max","SpectrumWidth_MedianFiltered_max_percentile","SpectrumWidth_MedianFiltered_max_rank","SpectrumWidth_MedianFiltered_max_trend","SpectrumWidth_MedianFiltered_median","SpectrumWidth_MedianFiltered_min","SpectrumWidth_MedianFiltered_min_percentile","SpectrumWidth_MedianFiltered_min_rank","SpectrumWidth_MedianFiltered_min_trend","SpectrumWidth_RanGradient_25th_percentile","SpectrumWidth_RanGradient_25th_percentile_percentile","SpectrumWidth_RanGradient_25th_percentile_rank","SpectrumWidth_RanGradient_25th_percentile_trend","SpectrumWidth_RanGradient_75th_percentile","SpectrumWidth_RanGradient_75th_percentile_percentile","SpectrumWidth_RanGradient_75th_percentile_rank","SpectrumWidth_RanGradient_75th_percentile_trend","SpectrumWidth_RanGradient_max","SpectrumWidth_RanGradient_median","SpectrumWidth_RanGradient_median_percentile","SpectrumWidth_RanGradient_median_rank","SpectrumWidth_RanGradient_median_trend","SpectrumWidth_RanGradient_min","SpectrumWidth_RanGradient_min_percentile","SpectrumWidth_RanGradient_min_rank","SpectrumWidth_RanGradient_min_trend","Velocity_Gradient_25th_percentile","Velocity_Gradient_25th_percentile_percentile","Velocity_Gradient_25th_percentile_rank","Velocity_Gradient_25th_percentile_trend","Velocity_Gradient_75th_percentile","Velocity_Gradient_max","Velocity_Gradient_median","Velocity_Gradient_min","Velocity_Gradient_min_percentile","Velocity_Gradient_min_rank","Velocity_Gradient_min_trend","Velocity_MedianFiltered_25th_percentile","Velocity_MedianFiltered_75th_percentile","Velocity_MedianFiltered_absmax","Velocity_MedianFiltered_absmax_percentile","Velocity_MedianFiltered_absmax_rank","Velocity_MedianFiltered_absmax_trend","Velocity_MedianFiltered_absmin","Velocity_MedianFiltered_absmin_percentile","Velocity_MedianFiltered_absmin_rank","Velocity_MedianFiltered_absmin_trend","Velocity_MedianFiltered_median","Velocity_MedianFiltered_median_percentile","Velocity_MedianFiltered_median_rank","Velocity_MedianFiltered_median_trend","Zdr_AzGradient_25th_percentile","Zdr_AzGradient_75th_percentile","Zdr_AzGradient_max","Zdr_AzGradient_median","Zdr_AzGradient_median_percentile","Zdr_AzGradient_median_rank","Zdr_AzGradient_median_trend","Zdr_AzGradient_min","Zdr_Gradient_25th_percentile","Zdr_Gradient_75th_percentile","Zdr_Gradient_max","Zdr_Gradient_median","Zdr_Gradient_min","Zdr_Gradient_min_percentile","Zdr_Gradient_min_rank","Zdr_Gradient_min_trend","Zdr_MedianFiltered_25th_percentile","Zdr_MedianFiltered_75th_percentile","Zdr_MedianFiltered_max","Zdr_MedianFiltered_max_percentile","Zdr_MedianFiltered_max_rank","Zdr_MedianFiltered_max_trend","Zdr_MedianFiltered_median","Zdr_MedianFiltered_median_percentile","Zdr_MedianFiltered_median_rank","Zdr_MedianFiltered_median_trend","Zdr_MedianFiltered_min","Zdr_MedianFiltered_min_percentile","Zdr_MedianFiltered_min_rank","Zdr_MedianFiltered_min_trend","Zdr_RanGradient_25th_percentile","Zdr_RanGradient_25th_percentile_percentile","Zdr_RanGradient_25th_percentile_rank","Zdr_RanGradient_25th_percentile_trend","Zdr_RanGradient_75th_percentile","Zdr_RanGradient_75th_percentile_percentile","Zdr_RanGradient_75th_percentile_rank","Zdr_RanGradient_75th_percentile_trend","Zdr_RanGradient_max","Zdr_RanGradient_median","Zdr_RanGradient_median_percentile","Zdr_RanGradient_median_rank","Zdr_RanGradient_median_trend","Zdr_RanGradient_min","Zdr_RanGradient_min_percentile","Zdr_RanGradient_min_rank","Zdr_RanGradient_min_trend","MergedIDs","FracAggressiveFilter","TrackDist"]
         dftrack = dftrack[cols]
         dftrack = dftrack[dftrack["ID"].notna()]
         dftrack.to_csv(path_or_buf = trackFile, index = False, na_rep=-99900)
   except OSError as err:
      print("Unable to read {}.\n{}".format(trackFile, err))
      exit(1)
   
   if warningsFile:
      try:
         dfwarn = pd.read_csv(warningsFile, encoding='ISO-8859-1', na_values = ["-99900",-99900], low_memory=False)
      except OSError as err:
         print("Unable to read {}.\n{}".format(warningsFile, err))
         exit(1)
      
   if reportFile:
      try:
         dfrep = pd.read_csv(reportFile, encoding = "ISO-8859-1", na_values = ["-99900",-99900], low_memory=False)
      except OSError as err:
         print("Unable to read {}.\n{}".format(reportFile, err))
         exit(1)

   if pretornadoFile:
      try:
         dfpt = pd.read_csv(pretornadoFile, encoding = "ISO-8859-1", na_values = ["-99900",-99900], low_memory=False)
      except OSError as err:
         print("Unable to read {}.\n{}".format(pretornadoFile, err))
         exit(1)
   
   if outputFile == '':
      info = "_"
      if warningsFile: info += "Warning"
      if reportFile: info += "Report"
      if pretornadoFile: info += "PreTornado"
      info += "Info"
      outputFile = trackFile[trackFile.rfind('/')+1:-4] + info
   
   indices, unixs, lats, lons = readTrackCSV(dftrack, fileName = trackFile)
   # tracks = pd.DataFrame({'unix': unixs, 'lat': lats, 'lon': lons})
   # tracks = tracks.set_index(pd.Index(indices))
   # tracks["point"] = gpd.GeoSeries([Point(lon, lat) for lon, lat in zip(tracks["lon"], tracks["lat"])])
   tracks = gpd.GeoDataFrame({"unix": unixs, "lat": lats, "lon": lons}, index=pd.Index(indices), geometry=[Point(lon, lat) for lon, lat in zip(lons, lats)], crs="EPSG:4326")
   # tracks = tracks.to_crs(tracks.estimate_utm_crs())
   yearmonths = set([t[:6] for t in dftrack["Time"]])

   if reportFile:
      dfrep["magnitude"] = pd.to_numeric(dfrep["magnitude"].replace("U", -1))
      beginym = dfrep['beginTimestamp'].str[:6]
      endym = dfrep['endTimestamp'].str[:6]
      mask = beginym.isin(yearmonths) | endym.isin(yearmonths)
      validreps = dfrep[mask].copy()
      validreps["paths"] = [Point(lon1, lat1) if lon1 == lon2 and lat1 == lat2 else 
                            LineString([(lon1, lat1), (lon2, lat2)]) for lon1, lat1, lon2, lat2 in zip(validreps["beginLongitude"], validreps["beginLatitude"], validreps["endLongitude"], validreps["endLatitude"])]
      validreps  = gpd.GeoDataFrame(validreps, geometry="paths", crs="EPSG:4326")
      proj_crs = validreps.estimate_utm_crs()
      validreps = validreps.to_crs(proj_crs)
      tracksreproject = tracks.to_crs(proj_crs)
      # validreps  = validreps.to_crs(validreps.estimate_utm_crs())
      start_time_threshold = validreps["beginUnix"] - (timeThreshold * 60)
      end_time_threshold   = validreps["endUnix"] + (timeThreshold * 60)
      print("Filtering valid times for reports:")
      validreps = [validreps[(start_time_threshold <= u) & (u <= end_time_threshold)].copy() 
                   for u in tqdm(tracks["unix"])]
      tracks["dist"] = [[round(0.001 * p.distance(v), 3) for v in validreps[i].geometry] for i, p in enumerate(tracksreproject.geometry)]
      tracks["reportID"] = [[validreps[i]["stormEventsReportID"].iloc[idx] for idx, d in enumerate(p) if d <= distanceThreshold] for i, p in enumerate(tracks["dist"])]
      dfrep_by_id = dfrep.set_index("stormEventsReportID")
      tracks["tempdfs"] = [dfrep_by_id.loc[list(ids)].reset_index() if ids else pd.DataFrame() for ids in tracks["reportID"]]
      summary = pd.DataFrame([summarizeReports(df) for df in tracks["tempdfs"]], index = tracks.index)
      tracks = tracks.join(summary)
      tracks["reportID"] = [";;".join(map(str, ids)) if ids and isinstance(ids, list) else ids if ids else pd.NA for ids in tracks["reportID"]]
      tracks.drop(columns = ["tempdfs", "dist"], inplace=True)

   if pretornadoFile:
      ym = dfpt['timestamp'].str[:6]
      mask = ym.isin(yearmonths)
      validpts = dfpt[mask].copy()
      start_time_threshold = validpts["unixTime"] - (timeThreshold * 60)
      end_time_threshold   = validpts["unixTime"] + (timeThreshold * 60)
      print("Filtering valid times for pre-tornadic data:")
      validpts = [validpts[(start_time_threshold <= u) & (u <= end_time_threshold)].copy() 
                  for u in tqdm(tracks["unix"])]
      print("Calculating distances:")
      tracks["dist"] = [calculateDistVec(p.y, p.x, validpts[i]["latitude"], validpts[i]["longitude"], labels = validpts[i]["tornadoID"], limit = distanceThreshold) for i, p in tqdm(enumerate(tracks.geometry))]
      tracks["pretorID"] = [min(d, key=lambda x: x[0])[1] if d is not None and len(d) > 0 else pd.NA for d in tracks["dist"]]
      tracks["pretorMinutes"] = [d if pd.notnull(id) and len(b := dfrep[dfrep["oneTorID"] == id]["beginUnix"].values) > 0 and (d := int(min((b - t)) / 60)) > 0 else pd.NA for t, id in zip(tracks["unix"], tracks["pretorID"])]
      tracks["pretor"] = [1 if pd.notnull(t) else 0 for t in tracks["pretorMinutes"]]
      tracks.loc[tracks["pretor"] == 0, "pretorID"] = pd.NA
      tracks["stormID"] = [dfpt[dfpt["tornadoID"] == p]["stormID"].values[0] if pd.notna(p) else pd.NA for p in tracks["pretorID"]]
      tracks.drop(columns = ["dist"], inplace=True)

   if warningsFile:
      beginym = dfwarn['BEGIN_TIME'].str[:6]
      endym = dfwarn['END_TIME'].str[:6]
      mask = beginym.isin(yearmonths) | endym.isin(yearmonths)
      validwarns = dfwarn[mask].copy()
      validwarns['geometry']   = validwarns['geometry'].apply(lambda x: loads(x))
      validwarns  = gpd.GeoDataFrame(validwarns, geometry="geometry", crs="EPSG:4326")
      # validwarns  = validwarns.to_crs(validwarns.estimate_utm_crs())
      start_time_threshold = validwarns["BEGIN_UNIX"] - (timeThreshold * 60)
      end_time_threshold   = validwarns["END_UNIX"] + (timeThreshold * 60)
      print("Filtering valid times for warnings:")
      validwarns = [validwarns[(start_time_threshold <= u) & (u <= end_time_threshold)].copy() 
                   for u in tqdm(tracks["unix"])]
      # print(validwarns[-1])
      print("Calculating in or out of polygon:")
      validwarns = [vw[vw.geometry.apply(lambda v: v.contains(p))].reset_index(drop=True) if vw is not None and not vw.empty else pd.DataFrame() for p, vw in zip(tqdm(tracks.geometry), validwarns)]
      tracks["warningID"] = [";;".join(map(str, w["ID"].tolist())) if not w.empty else pd.NA for w in validwarns]
      tracks["tornadoWarned"] = [1 if not w.empty and w["PRODUCT"].str.contains("TOR").any() else 0 for w in validwarns]
      tracks["severeWarned"]  = [1 if not w.empty and w["PRODUCT"].str.contains("SVR").any() else 0 for w in validwarns]
      tracks["marineWarned"]  = [1 if not w.empty and w["PRODUCT"].str.contains("SMW").any() else 0 for w in validwarns]

   # print("Linking tracks to info:")
   # for index, row in tqdm(tracks.iterrows()):
   #    if reportFile:
   #       reps = validreps[validreps.apply(lambda row2: (row2['beginUnix'] - (timeThreshold * 60) <= row["unix"] <= row2['endUnix'] + (timeThreshold * 60)), axis=1)]
   #       if len(reps) > 0:
   #          reptimes = [np.arange(btime, etime + 60, 60) for btime, etime in zip(reps["beginUnix"], reps["endUnix"])]
   #          mintimes = [np.argmin([abs(row["unix"]-reptime) for reptime in reptimes2]) for reptimes2 in reptimes]
   #          replats = [np.linspace(reps["beginLatitude"].iloc[i], reps["endLatitude"].iloc[i], len(reptimes[i]))[mintimes[i]] for i in range(len(reptimes))]
   #          replons = [np.linspace(reps["beginLongitude"].iloc[i], reps["endLongitude"].iloc[i], len(reptimes[i]))[mintimes[i]] for i in range(len(reptimes))]
   #          validdistreps = pd.DataFrame(reps.iloc[ind]
   #                                       for ind in range(len(reptimes))
   #                                       if calculateDist(row["lat"], row["lon"], replats[ind], replons[ind]) <= distanceThreshold)
   #          if len(validdistreps) > 0:
   #             tracks.at[index, 'reportID'] = ";;".join(map(str, validdistreps["stormEventsReportID"].tolist()))
   #             tracks.at[index, 'reportTypes'] = ";;".join(f"{count} {value}" for value, count in validdistreps["type"].value_counts().items())
               
   dfout = dftrack.merge(tracks, left_index=True, right_index=True)
   columntoremove = ["unix", "lat", "lon", "geometry"]

   dfout.drop(columns = columntoremove, inplace=True)
   print("Writing file: {}/{}.csv".format(outputDir,outputFile))
   dfout.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir,outputFile)), index = False, na_rep=-99900)
   
   return 0

def summarizeReports(df):
   if df is None or df.empty:
      return pd.Series({
         "tornado":    0,
         "hail":       0,
         "wind":       0,
         "spout":      0,
         "sigtornado": 0,
         "sighail":    0,
         "sigwind":    0,
         "magtornado": pd.NA,
         "maghail":    pd.NA,
         "magwind":    pd.NA
      })
   return pd.Series({
      "tornado":    df["tornado"].max(),
      "hail":       df["hail"].max(),
      "wind":       df["wind"].max(),
      "spout":      df["spout"].max(),
      "sigtornado": 1 if not df[df["type"] == "Significant Tornado"].empty else 0,
      "sighail":    1 if not df[(df["hail"] == 1) & (df["type"] == "Significant Severe Non-Tornadic")].empty else 0,
      "sigwind":    1 if not df[(df["wind"] == 1) & (df["type"] == "Significant Severe Non-Tornadic")].empty else 0,
      "magtornado": "U" if (m := df.loc[df["tornado"] == 1, "magnitude"].max()) == -1 else m,
      "maghail":    df[df["hail"]    == 1]["magnitude"].max(),
      "magwind":    df[df["wind"]    == 1]["magnitude"].max()})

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

def readTrackCSV(df, latName = '', lonName = '', unixName = '', fileName = ''): 
   unixNames = ["TimeUnix", "time", "TIME"]
   if (unixName != '') and (unixName in df):
      times = df[unixName]
   elif sum([header in df for header in unixNames]) == 1:
      times = df[next((header for header in unixNames if header in df.columns), None)]
   else:
      print("Time column not found or ambiguous (more than one column matches the list of possible time names) in {}.".format(fileName))
      exit(1)
   latNames = ["lat", "LAT", "Lat", "latitude", "LATITUDE", "lats", "LATS", "latitudes", "LATITUDES"]
   if (latName != '') and (latName in df):
      lats = df[latName]
   elif sum([header in df for header in latNames]) == 1:
      lats = df[next((header for header in latNames if header in df.columns), None)]
   else:
      print("Latitude column not found or ambiguous (more than one column matches the list of possible latitude names) in {}.".format(fileName))
      exit(1)
   lonNames = ["lon", "LON", "Lon", "longitude", "LONGITUDE", "lons", "LONS", "longitudes", "LONGITUDES"]
   if (lonName != '') and (lonName in df):
      lons = df[latName]
   elif sum([header in df for header in lonNames]) == 1:
      lons = df[next((header for header in lonNames if header in df.columns), None)]
   else:
      print("Longitude column not found or ambiguous (more than one column matches the list of possible longitude names) in {}.".format(fileName))
      exit(1)
   return df.index.to_list(), times.tolist(), lats.tolist(), lons.tolist()
 
if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Attaches warning and report info to storm tracks. \
   \n Usage: {} <path_to_warning_shapefile> <path_to_report_csv> <path_to_storm_track_csv> <output_directory>")
   parser.add_argument('-d', metavar='distanceThreshold', type=float, nargs='?', default=20,         help='Distance threshold for linking reports (default: 20 km)')    
   parser.add_argument('-o', metavar='outputFile',        type=str,   nargs='?', default='', help='Output file name (default: [inFile]_Info.csv)')    
   parser.add_argument('-p', metavar='pretornadoFile',    type=str,   nargs='?', default='', help='Output file name (default: [inFile]_Info.csv)')    
   parser.add_argument('-r', metavar='reportFile',        type=str,   nargs='?', default='', help='File with reports.')    
   parser.add_argument('-t', metavar='timeThreshold',     type=int,   nargs='?', default=5,  help='Time threshold for linking reports (default: 5 min)')
   parser.add_argument('-w', metavar='warningsFile',      type=str,   nargs='?', default='', help='File with warnings.')
   parser.add_argument("trackFile",    type=str, nargs=1, help="File with tracks.")
   parser.add_argument('outputDir',    type=str, nargs=1, help='Output directory where the output file will be saved')

   args = parser.parse_args(argv[1:])
      
   # Check if required input path is valid
   if not path.exists(args.trackFile[0]):
      print("Input file {} does not exist. Exiting.".format(args.trackFile[0]))
      exit()

   # Check if required input paths are valid
   if not args.w and not args.r and not args.p:
      print("Neither warning file, pre-tornadic file, nor report file specified. Call with either -p, -r, or -w keyword. Exiting.")
      exit()
      
   if args.r and not path.exists(args.r):
      print("Input report file {} does not exist. Exiting.".format(args.r))
      exit()
   
   if args.w and not path.exists(args.w):
      print("Input warning file {} does not exist. Exiting.".format(args.w))
      exit()

   if args.p and not path.exists(args.p):
      print("Input pre-tornadic file {} does not exist. Exiting.".format(args.p))
      exit()

   # Check if the directory exists
   if not path.exists(args.outputDir[0]):
      # Ask the user if they want to create the directory
      create_dir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.outputDir[0])).strip().lower()
      
      if create_dir == 'y':
         try:
            makedirs(args.outputDir[0])
            print("Directory '{args.outputDir[0]}' created successfully.".format(args.outputDir[0]))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()

   main(args.trackFile[0], args.outputDir[0], warningsFile = args.w,
        reportFile = args.r, pretornadoFile = args.p, outputFile = args.o, timeThreshold = args.t,
        distanceThreshold = args.d)