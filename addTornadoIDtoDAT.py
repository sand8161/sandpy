#############################################################################
#
# Description: Adds tornado ID to DAT data
#
# Example command: python code/telework_code/python/addTornadoIDtoDAT.py data/DATdata data/DATdata data/tornado_reports/2011-2023_Tornado_Reports_QCd_pretorinfo_Expanded.csv
#
# Author:    Thea Sandmael - 20241113
# Last edit: Thea Sandmael - 20260827
#
#############################################################################

import argparse, glob, time, warnings
import geopandas as gpd
import numpy as np
import pandas as pd
from calendar import timegm
from math import sin, cos, sqrt, atan2, radians
from os import listdir, makedirs, path
from shapely.geometry import LineString, Point
from shapely.ops import linemerge, unary_union
from shapely.wkt import loads
from sys import argv
from tqdm import tqdm

def main(inputDir, outputDir, tornadoFile):
   try:
      dftor = pd.read_csv(tornadoFile, encoding="ISO-8859-1", low_memory=False, na_values=[-99900, "-99900"])
   except OSError as err:
      print("Error reading file {}.\n{}\nExiting.\n".format(tornadoFile, err))
      exit()

   if "year" not in dftor.columns:
      print("'year' column not found in tornado report file {}".format(tornadoFile))
      exit()

   report_years = sorted(pd.to_numeric(dftor["year"], errors="coerce").dropna().astype(int).unique())
   years = [str(y) for y in report_years]
   print("Years from tornado report:", years)

   paths = {}
   for year in years:
      year_paths = [p for p in glob.glob(inputDir + "/*/*" + str(year) + "*.csv", recursive=True)
                    if "_tornadoIDs" not in path.basename(p)]
      if year_paths:
         paths[year] = year_paths

   if not paths:
      print("No DAT files found in {} for tornado report years {}".format(inputDir, years))
      exit()

   dftor["torPoints"] = [Point(lon, lat) for lon, lat in zip(dftor["longitude"], dftor["latitude"])]

   print("Reading DAT csv files:")
   shps = {}
   for year in tqdm(paths.keys()):
      for p in paths[year]:
         try:
            df = pd.read_csv(p, encoding="utf8", low_memory=False, na_values=[-99900, "-99900", "N/A", "nan", "UNKNOWN"]).copy()
         except OSError as err:
            print("Error reading DAT csv {}:\n{}\nSkipping file.".format(p, err))
            continue

         if "geometry" not in df.columns:
            print("'geometry' column not found in {}. Skipping file.".format(p))
            continue

         df["geometry"] = [loads(g) if isinstance(g, str) and g.strip() not in ["", "-99900"] else None for g in df["geometry"]]
         df = gpd.GeoDataFrame(df, geometry="geometry", crs="EPSG:4326")

         fname = path.basename(p).lower()
         if "point" in fname:
            geomType = "Point"
         elif "path" in fname or "line" in fname:
            geomType = "LineString"
         elif "polygon" in fname or "poly" in fname:
            geomType = "Polygon"
         else:
            print("Could not identify DAT type from filename {}. Expected point/path/polygon in name. Skipping file.".format(p))
            continue

         shps[(year, geomType)] = df.copy()
   processedPathsByYear = {}
   geomOrder = {"LineString": 0, "Polygon": 1, "Point": 2}

   for kyear in sorted(shps.keys(), key=lambda key: (int(key[0]), geomOrder.get(key[1], 99))):
      shp = shps[kyear].copy()
      if 'timestamp' in shp:
         shp.loc[:, "unixTime"] = [parseUnixTimeValue(stime) for stime in shp["timestamp"]]
      else:
         print("'timestamp' not found in {}".format(kyear))
         shp.loc[:, "unixTime"] = -99900
      if sum(shp.columns.str.contains('beginTim|endTim')) == 2:
         shp.loc[:, "beginUnix"] = [parseUnixTimeValue(stime) for stime in shp[shp.columns[shp.columns.str.contains('beginTim')][0]]]
         shp.loc[:, "endUnix"] = [parseUnixTimeValue(stime) for stime in shp[shp.columns[shp.columns.str.contains('endTim')][0]]]
      sortCol = "timestamp" if "timestamp" in shp.columns else "unixTime"
      shp = shp.sort_values(by=sortCol, ignore_index=True).copy()
      dftyr = dftor.loc[dftor["year"] == int(kyear[0])].copy()
      torcomb = np.column_stack((dftyr["torPoints"], dftyr["unixTime"], dftyr["oneTorID"]))
      shp = shp.loc[~shp['efscale'].isin(['TSTM/Wind', 'N/A', 'Tropical', 'Other'])].copy()
      if kyear[1] == "Point":
         shprelevant = np.column_stack((shp["unixTime"], shp['geometry']))
         threshold_distance = 5
         print("Matching point DAT features to tornado reports within 1 hour and 5 km for year {}:".format(kyear[0]))
         torIDs1 = [[(id, calculateDist(p.y, p.x, geom.y, geom.x)) for p, t, id in torcomb if (abs(tim - t) < 3600) and calculateDist(p.y, p.x, geom.y, geom.x) <= threshold_distance] if (geom is not None and not geom.is_empty) else [] for tim, geom in tqdm(shprelevant)]
         #torIDs2 = [[(calculateDist(p.y, p.x, geom.y, geom.x), id) for p, t, id in torcomb if (abs(tim - t) < 86400) and calculateDist(p.y, p.x, geom.y, geom.x) <= threshold_distance]
         #          for tim, geom in tqdm(shprelevant)]
         threshold_distance = 10
         print("Matching point DAT features to tornado reports within 24 hours and 10 km for year {}:".format(kyear[0]))
         torIDs2 = [sorted([(id, round(calculateDist(p.y, p.x, geom.y, geom.x), 4)) for p, t, id in torcomb if (abs(tim - t) < 86400) and calculateDist(p.y, p.x, geom.y, geom.x) <= threshold_distance], key=lambda x: x[1]) if (geom is not None and not geom.is_empty) else [] for tim, geom in tqdm(shprelevant)]
         # Get the id of the minimum distance, or -99900 if no match
         torIDsClosest1 = [min(filtered_ids, key=lambda x: x[1])[0]
                          if filtered_ids else -99900 for filtered_ids in torIDs1]
         torIDs3 = [l if len(l) < 2 else sorted([(id, distance) for id, distance in {id: min(d[1] for d in l if d[0] == id) for id in set(d[0] for d in l)}.items()], key=lambda x: x[1]) for l in torIDs2]
         shp.loc[:, "tornadoID"] = [id1 if id1 != -99900 else id2[0][0] if len(id2) == 1 else -99900 for id1, id2 in zip(torIDsClosest1,torIDs3)]
         shp.loc[:, "torID10km"] = [str(t).replace(',', ';') if len(t) > 0 else -99900 for t in torIDs3]
         yearPaths = processedPathsByYear.get(kyear[0])
         shp.loc[:, "approxTime"] = -99900
         shp.loc[:, "approxTimeStr"] = pd.Series(["-99900"] * len(shp), dtype=object)
         if yearPaths is not None and "tornadoID" in yearPaths.columns:
            validIds = sorted({int(tid) for tid in shp.loc[shp["tornadoID"] != -99900, "tornadoID"] if not pd.isnull(tid)})
            tornadoTracksById = {tid: dftyr[dftyr["oneTorID"] == tid].sort_values("unixTime").copy() for tid in validIds}
            datPathSegmentsById = {tid: buildDatPathSegments(yearPaths.loc[yearPaths["tornadoID"] == tid], tornadoTracksById[tid]) for tid in validIds if tid in tornadoTracksById}
            shp.loc[:, "approxTime"] = [estimateDatPointTime(geom, tid, datPathSegmentsById) for geom, tid in zip(shp["geometry"], shp["tornadoID"])]
            shp.loc[:, "approxTimeStr"] = [formatUnixTime(tim) for tim in shp["approxTime"]]
         shp_out = prepareForShapefile(shp)
         saveShapefile(shp_out, outputDir + '/' + kyear[0] + '/' + kyear[0] + '_DAT_' + kyear[1].lower() + "s_tornadoIDs.shp")
         shp.to_csv(outputDir + '/' + kyear[0] + '/' + kyear[0] + '_DAT_' + kyear[1].lower() + "s_tornadoIDs.csv", index=False, na_rep=-99900)
      elif kyear[1] == "LineString":
         buffered = getBufferedGeometry(shp)
         shprelevant = np.column_stack((shp["unixTime"], buffered))
         print("Matching path DAT features to tornado reports for year {}:".format(kyear[0]))
         torIDs = [[id for p, t, id in torcomb if (abs(tim - t) < 86400) and geom.contains(p)] if (geom is not None and not geom.is_empty) else [] for tim, geom in tqdm(shprelevant)]
         percentInPath = [sorted([(i, round(float(100*id.count(i)/(dftyr["oneTorID"]==i).sum()), 2)) for i in list(set(id))], key=lambda x: x[1], reverse=True) for id in torIDs]
         shp.loc[:, "tornadoID"] = [id[0][0] if len(id) == 1 else max(id, key=lambda x: x[1])[0] if len(id) > 0 and (max(id, key=lambda x: x[1])[1] == 100 and len([p for i, p in id if p == max(id, key=lambda x: x[1])[1]]) == 1) else -99900 for id in percentInPath]
         shp.loc[:, "pctInPath"] = [str(t).replace(',', ';') if len(t) > 0 else -99900 for t in percentInPath]
         processedPathsByYear[kyear[0]] = shp.copy()
         shp_out = prepareForShapefile(shp)
         saveShapefile(shp_out, outputDir + '/' + kyear[0] + '/' + kyear[0] + '_DAT_' + "path" + "s_tornadoIDs.shp")
         shp.to_csv(outputDir + '/' + kyear[0] + '/' + kyear[0] + '_DAT_' + "path" + "s_tornadoIDs.csv", index=False, na_rep=-99900)
      elif kyear[1] == "Polygon":
         buffered = getBufferedGeometry(shp)
         shprelevant = np.column_stack((shp["unixTime"], buffered))
         print("Matching polygon DAT features to tornado reports for year {}:".format(kyear[0]))
         torIDs = [[id for p, t, id in torcomb if (abs(tim - t) < 86400) and geom.contains(p)] if (geom is not None and not geom.is_empty) else [] for tim, geom in tqdm(shprelevant)]
         percentInPoly = [sorted([(i, round(float(100*id.count(i)/(dftyr["oneTorID"]==i).sum()), 2)) for i in list(set(id))], key=lambda x: x[1], reverse=True) for id in torIDs]
         shp.loc[:, "tornadoID"] = [id[0][0] if len(id) == 1 else max(id, key=lambda x: x[1])[0] if len(id) > 0 and (max(id, key=lambda x: x[1])[1] == 100 and len([p for i, p in id if p == max(id, key=lambda x: x[1])[1]]) == 1) else -99900 for id in percentInPoly]
         shp.loc[:, "pctInPoly"] = [str(t).replace(',', ';') if len(t) > 0 else -99900 for t in percentInPoly]
         shp_out = prepareForShapefile(shp)
         saveShapefile(shp_out, outputDir + '/' + kyear[0] + '/' + kyear[0] + '_DAT_' + kyear[1].lower() + "s_tornadoIDs.shp")
         shp.to_csv(outputDir + '/' + kyear[0] + '/' + kyear[0] + '_DAT_' + kyear[1].lower() + "s_tornadoIDs.csv", index=False, na_rep=-99900)
      else:
         print("{} is neither Point, LineString, nor Polygon. Fix code.".format(kyear[1]))
         exit()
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

def getBufferedGeometry(shp, bufferMeters=2000):
   geo = gpd.GeoSeries(shp["geometry"].values, index=np.arange(len(shp)), crs=shp.crs if shp.crs is not None else "EPSG:4326")
   validMask = np.array([geom is not None and not geom.is_empty for geom in geo], dtype=bool)
   buffered = np.empty(len(geo), dtype=object)
   buffered[:] = None
   if validMask.any():
      validIdx = np.where(validMask)[0]
      for idx in validIdx:
         geom = geo.iloc[idx]
         try:
            centroid = geom.centroid
            zone = int(np.floor((centroid.x + 180.0) / 6.0) + 1)
            zone = max(1, min(60, zone))
            utmEpsg = 32600 + zone if centroid.y >= 0 else 32700 + zone
            geomBuffered = gpd.GeoSeries([geom], crs="EPSG:4326").to_crs(f"EPSG:{utmEpsg}").buffer(bufferMeters).to_crs("EPSG:4326").iloc[0]
            buffered[idx] = geomBuffered
         except Exception:
            geomBuffered = gpd.GeoSeries([geom], crs="EPSG:4326").to_crs("EPSG:3857").buffer(bufferMeters).to_crs("EPSG:4326").iloc[0]
            buffered[idx] = geomBuffered
   return buffered

def prepareForShapefile(gdf):
   # Convert datetime columns and long/conflicting names for ESRI Shapefile compatibility.
   out = gdf.copy()
   fieldNameMap = {
      "created_date": "createDate",
      "last_edited_date": "lstEdtDate",
      "Shape__Area": "ShapeArea",
      "Shape__Length": "ShapeLen",
      "stormdate_readable": "sdateRead",
      "beginTimestamp": "beginTimeS",
      "endTimestamp": "endTimeS",
      "gps_horiz_accuracy": "gpsHorzAcc"
   }
   renameMap = {oldName: newName for oldName, newName in fieldNameMap.items() if oldName in out.columns}
   if renameMap:
      out = out.rename(columns=renameMap)

   if "approxTimeStr" in out.columns:
      out = out.rename(columns={"approxTimeStr": "apxTimeStr"})

   datetimeCols = out.select_dtypes(include=["datetime64[ns]", "datetime64[ns, UTC]"]).columns
   for col in datetimeCols:
      out.loc[:, col] = pd.to_datetime(out[col], errors="coerce").dt.strftime("%Y%m%d-%H%M")

   # Convert numeric epoch-ms columns (e.g., createDate/edit_time) to readable strings
   # so values don't overflow shapefile numeric field widths.
   msMin, msMax = -9.007199254e15, 9.007199254e15
   for col in out.columns:
      if col == "geometry":
         continue
      numeric = pd.to_numeric(out[col], errors="coerce")
      validNumeric = numeric.dropna()
      if len(validNumeric) == 0 or validNumeric.abs().median() <= 1e11:
         continue
      safeNumeric = numeric.where(numeric.between(msMin, msMax))
      out.loc[:, col] = safeNumeric.apply(lambda v: pd.to_datetime(v, unit="ms", utc=True).strftime("%Y%m%d-%H%M") if pd.notnull(v) else pd.NA)

   stringCols = [col for col in out.columns if col != "geometry" and pd.api.types.is_string_dtype(out[col])]
   for col in stringCols:
      out.loc[:, col] = out[col].apply(lambda v: v[:254] if isinstance(v, str) and len(v) > 254 else v)

   if "geometry" in out.columns:
      out.loc[:, "geometry"] = [None if (geom is not None and hasattr(geom, "is_empty") and geom.is_empty) else geom for geom in out["geometry"]]
      out = gpd.GeoDataFrame(out, geometry="geometry", crs="EPSG:4326")
   return out

def reportTruncatedShapefileFields(gdf):
   truncatedFields = []
   for col in gdf.columns:
      if col == "geometry" or not pd.api.types.is_string_dtype(gdf[col]):
         continue
      maxLen = gdf[col].dropna().astype(str).str.len().max()
      if pd.notnull(maxLen) and maxLen > 254:
         truncatedFields.append((col, int(maxLen)))

   if truncatedFields:
      print("\nNote: The following text fields exceed 254-character Shapefile limit and will be truncated:")
      for field, length in sorted(truncatedFields, key=lambda x: -x[1]):
         print(f"  • {field}: max length {length} → 254 characters")
      print()

def saveShapefile(gdf, shpFile):
   reportTruncatedShapefileFields(gdf)
   with warnings.catch_warnings():
      warnings.filterwarnings("ignore", message=".*GeoSeries.notna.*")
      warnings.filterwarnings("ignore", message=".*Field .* create as date field.*")
      warnings.filterwarnings("ignore", message=".*of field .* has been truncated to 254 characters.*")
      gdf.to_file(shpFile)

def formatUnixTime(unixTime):
   if pd.isnull(unixTime) or unixTime == -99900:
      return -99900
   try:
      return time.strftime("%Y%m%d-%H%M", time.gmtime(int(unixTime)))
   except (TypeError, ValueError, OSError, OverflowError):
      return -99900

def parseUnixTimeValue(value):
   if pd.isnull(value):
      return -99900
   text = str(value).strip()
   if text == "" or text.lower() == "nan" or text == "-99900":
      return -99900

   # Preferred DAT timestamp format.
   try:
      return int(timegm(time.strptime(text, "%Y%m%d-%H%M")))
   except (TypeError, ValueError):
      pass

   # Numeric fallback: supports unix seconds, milliseconds, microseconds, nanoseconds.
   try:
      numericValue = float(text)
      absValue = abs(numericValue)
      if absValue > 1e17:
         numericValue = numericValue / 1e9
      elif absValue > 1e14:
         numericValue = numericValue / 1e6
      elif absValue > 1e11:
         numericValue = numericValue / 1e3
      return int(numericValue)
   except (TypeError, ValueError, OverflowError):
      return -99900

def getRowUnixValue(row, colName, defaultValue):
   if colName not in row.index:
      return defaultValue
   value = row[colName]
   if pd.isnull(value) or str(value) in ["nan", "-99900"]:
      return defaultValue
   try:
      return int(float(value))
   except (TypeError, ValueError):
      return defaultValue

def getTrackPointForUnix(tornadoTrackDf, unixTime):
   if tornadoTrackDf is None or len(tornadoTrackDf) == 0:
      return None
   diffs = np.abs(tornadoTrackDf["unixTime"].values.astype(float) - float(unixTime))
   idx = int(np.argmin(diffs))
   return Point(tornadoTrackDf.iloc[idx]["longitude"], tornadoTrackDf.iloc[idx]["latitude"])

def orientLineToTrack(lineGeom, startPoint, endPoint):
   if lineGeom is None or lineGeom.is_empty or lineGeom.length == 0 or startPoint is None or endPoint is None:
      return lineGeom
   lineCoords = list(lineGeom.coords)
   startCoord = Point(lineCoords[0][0], lineCoords[0][1])
   endCoord = Point(lineCoords[-1][0], lineCoords[-1][1])
   forwardDistance = startCoord.distance(startPoint) + endCoord.distance(endPoint)
   reverseDistance = endCoord.distance(startPoint) + startCoord.distance(endPoint)
   return LineString(lineCoords[::-1]) if reverseDistance < forwardDistance else lineGeom

def buildDatPathSegments(pathRows, tornadoTrackDf):
   if tornadoTrackDf is None or len(tornadoTrackDf) == 0 or pathRows is None or len(pathRows) == 0:
      return []

   # Use the tornado report begin/end times for interpolation endpoints.
   torStart = int(tornadoTrackDf["unixTime"].min())
   torEnd   = int(tornadoTrackDf["unixTime"].max())
   segments = []

   for _, row in pathRows.iterrows():
      geom = row["geometry"] if "geometry" in row.index else None
      if geom is None or geom.is_empty:
         continue

      lineGeoms = []
      if geom.geom_type == "LineString":
         lineGeoms = [geom]
      elif geom.geom_type == "MultiLineString":
         lineGeoms = [line for line in geom.geoms if line is not None and not line.is_empty]
      if len(lineGeoms) == 0:
         continue

      # Use DAT segment times only to orient the line to the track direction.
      datStart = getRowUnixValue(row, "beginUnix", torStart)
      datEnd   = getRowUnixValue(row, "endUnix", torEnd)
      if datEnd < datStart:
         datStart, datEnd = datEnd, datStart

      startPoint = getTrackPointForUnix(tornadoTrackDf, datStart)
      endPoint   = getTrackPointForUnix(tornadoTrackDf, datEnd)

      for lineGeom in lineGeoms:
         orientedLine = orientLineToTrack(lineGeom, startPoint, endPoint)
         segments.append({"geometry": orientedLine, "startUnix": torStart, "endUnix": torEnd})

   return segments

def estimateDatPointTime(pointGeom, tornadoId, datPathSegmentsById):
   if pd.isnull(tornadoId) or tornadoId == -99900:
      return -99900

   segments = datPathSegmentsById.get(tornadoId)
   if segments is None or len(segments) == 0:
      return -99900

   validSegments = [seg for seg in segments if seg["geometry"] is not None and not seg["geometry"].is_empty]
   if len(validSegments) == 0:
      return -99900

   bestSegment = min(validSegments, key=lambda seg: pointGeom.distance(seg["geometry"]))
   segmentGeom = bestSegment["geometry"]
   startUnix = int(bestSegment["startUnix"])
   endUnix = int(bestSegment["endUnix"])
   if segmentGeom.length == 0 or startUnix == endUnix:
      return startUnix

   normalizedDistance = float(np.clip(segmentGeom.project(pointGeom, normalized=True), 0, 1))
   rawTime = startUnix + normalizedDistance * (endUnix - startUnix)
   return int(round(rawTime / 60) * 60)

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Adds tornado ID to DAT data.")
   parser.add_argument("inputDir",    type=str, nargs=1, help="Directory with DAT data")
   parser.add_argument("outputDir",   type=str, nargs=1, help="Output directory where the output files will be saved")
   parser.add_argument("tornadoFile", type=str, nargs=1, help="File with expanded tornado reports.")
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.inputDir[0]):
      print("Input directory {} does not exist. Exiting.".format(args.inputDir[0]))
      exit()

   # Check if required input path is valid
   if not path.exists(args.tornadoFile[0]):
      print("Input tornado report file {} does not exist. Exiting.".format(args.tornadoFile[0]))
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
      
   main(args.inputDir[0], args.outputDir[0], args.tornadoFile[0])