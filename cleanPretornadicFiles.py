#############################################################################
#
# Description: This script processes pre-tornadic storm report data,
#              integrates radar and tropical cyclone (TC) information,
#              calculates distances to radars, and outputs a cleaned dataset.
#
# Example command: python cleanPretornadicFiles.py -d True -e 300 -o output.csv
#                         -p /path/to/population_density inFile.csv\
#                         radarFilePath.csv tcFile.csv outputDir
#
# Author:     Thea Sandmael - 20250225
# Last Edit:  Thea Sandmael - 20250529
#
#############################################################################

import argparse, datetime, sys
import pandas as pd
import numpy as np
from os import makedirs, path
from tqdm import tqdm

def main(inFile, radarFilePath, tcFile, outputDir, outputFile = ""):
   # Load TC report data
   if tcFile:
      try:
         dftc = pd.read_csv(tcFile, encoding="utf8")
      except OSError as err:
         print("Error reading TC tornado report file {}:\n{}\nExiting.".format(tcFile, err))
         exit()

   # Load pre-tornadic data
   try:
      df = pd.read_csv(inFile, encoding="utf8")
   except OSError as err:
      print("Error reading pre-tornadic file {}:\n{}\nExiting.".format(inFile, err))
      exit()

   # Read in CSV and store as a dataframe
   dfr, latName, lonName, radName, dualpolInfo = readRadarCSV(radarFilePath)

   checkValidRadar = False
   if "last_date" in dfr.columns and "first_date" in dfr.columns:
      dfr.fillna({"last_date" : int(datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d"))}, inplace=True)
      checkValidRadar = True

   # Convert timestamps to Unix time
   df["unixTime"] = [int(pd.to_datetime(timestamp_str, format="%Y%m%d-%H%M", utc=True).timestamp()) for timestamp_str in df["timestamp"]]
   if outputFile == "":
      outputFile = inFile[inFile.rfind("/")+1:inFile.rfind(".")] + "_cleaned"

   # Pad date/time fields with zeros
   df["month"] = df["month"].astype(str).str.zfill(2)
   df["day"]   = df["day"].astype(str).str.zfill(2)
   df["time"]  = df["time"].astype(str).str.zfill(4)
   df["minPreTornado"]  = [int(minPreTornado) for minPreTornado in df["minPreTornado"]]
   df["minPostTornado"] = [int(minPostTornado) for minPostTornado in df["minPostTornado"]]
   df.sort_values(by=["stormID", "timestamp"], inplace=True)
   df["stormID"] = ["{}-{}".format(timestamp[:-7], df[df["stormID"] == id]["tornadoID"].values[0]) for timestamp, id in zip(df["timestamp"], df["stormID"])]
   df["season"] = ["MAM" if int(month) in range(3,6) else "JJA" if int(month) in range(6,9) else "SON" if int(month) in range(9,12) else "DJF" for month in df["month"]]

   # Add TC report corrections
   try:
      print("Adding TC report corrections...")
      dftc = pd.read_csv(tcFile, encoding="utf8", na_values=[-99900,"-99900"])
      ids = dftc["stormEventsReportID"].values
      df["stormType"] = ["TC" if id in ids else t for id, t in zip(df["tornadoID"], df["stormType"])]
   except OSError as err:
      print("Something is wrong with the TC file {}:\n{}\nSkipping adding QC info.".format(tcFile, err))

   # Calculate radar distances
   print("Calculating all radar distances (2):")
   radlats   = dfr[latName].values
   radlons   = dfr[lonName].values
   radlabels = dfr[radName].values
   radDist = [calculateDistVec(lat, lon, radlats, radlons, radlabels, 300) if not pd.isnull(lat) else np.nan for lat, lon in zip(tqdm(df["latitude"]),df["longitude"])]

   # Filter out invalid radars
   if checkValidRadar:
      print("Filtering out invalid radars (4):")
      radValid = [np.array(dfr.loc[(dfr["first_date"] <= int(btime[:8])) & (dfr["last_date"] >= int(btime[:8])), "icao"].values) for btime in tqdm(df["timestamp"])]
      radDist = [radarArray[np.isin(radarArray[:, 1], validRads)] if isinstance(radarArray, np.ndarray) else np.nan for radarArray, validRads in zip(tqdm(radDist), radValid)]

   df["dualpolRadar"] = np.nan
   df["dualpolRangeKm"] = np.nan
   df["dualpolNotNearest"] = 0

   # Check for dual-pol data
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
         radValid = [np.array(dfr.loc[(dfr["dualpol_date"] <= int(btime[:8])), "icao"].values) for btime in tqdm(df["timestamp"])]
         isdualpol = np.array([(radarArray.shape[0] > 0 and radarArray[0, 1] in validRads) if isinstance(radarArray, np.ndarray) else False for radarArray, validRads in zip(radDist, radValid)])
         print("Calculating dual-pol radar distances (2):")
         radDisteg = [radarArray[np.isin(radarArray[:, 1], validRads)][0] if not d and isinstance(radarArray, np.ndarray) and len(radarArray) > 0 and any(np.isin(radarArray[:, 1], validRads)) else np.nan for radarArray, validRads, d in zip(tqdm(radDist), radValid, isdualpol)]
         df["dualpolRadar"] = [rads[1] if isinstance(rads, np.ndarray) and len(rads) > 0 else np.nan for rads in radDisteg]
         df["dualpolRangeKm"] = [round(rads[0], 3) if isinstance(rads, np.ndarray) and len(rads) > 0 else np.nan for rads in radDisteg]
         df["dualpolNotNearest"] =  [1 if not pd.isnull(d) else 0 for d in df["dualpolRadar"]]

   # Add radar information to the dataframe
   df["radar"]   = [rads[0][1] if isinstance(rads, np.ndarray) and len(rads) > 0 else np.nan for rads in radDist]
   df["rangeKm"] = [round(rads[0][0], 3) if isinstance(rads, np.ndarray) and len(rads) > 0 else np.nan for rads in radDist]
   df["dualpol"] = [1 if d else 0 for d in isdualpol]

   # Final cleaning
   df.fillna(value=-99900, inplace=True)
   df.sort_values(["stormID", "timestamp"], ascending=[1, 1], inplace=True, ignore_index=True)
   df.drop_duplicates(subset=["timestamp", "latitude", "longitude"], inplace=True, ignore_index=True)

   print("Final size of data:")
   print(len(df))

   df["tortime"] = [t - m*60 for t, m in zip(df["unixTime"], df["minPreTornado"])]
   df["firsttortime"] = [min(df[df["stormID"] == id]["tortime"].values) for id in df["stormID"]]
   df.sort_values(["firsttortime", "stormID", "timestamp"], ascending=[1, 1, 1], inplace=True, ignore_index=True)

   df = df[["timestamp","year","month","day","time","unixTime","longitude","latitude","stormID","tornadoID","stormType","minPreTornado","previousTornado","postTornadoID","minPostTornado","season","radar","rangeKm","dualpol","dualpolRadar","dualpolRangeKm","dualpolNotNearest"]]

   # Write out dataframe to csv
   df.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir,outputFile)), index=False)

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

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in filtered storm reports and expands them in time.\n Usage: {} <path_to_storm_reports_csv> <path_to_radar_csv> <output_directory>")
   parser.add_argument("-d",  metavar="dualpol",      type=bool, nargs="?",  default=False, help="Only add radars with dual-pol.")
   parser.add_argument("-e",  metavar="extraradarsKm", type=float, nargs="?", default=300, help="Include column of extra radars within x km.")
   parser.add_argument("-o",  metavar="outputFile",   type=str, nargs="?", default="", help="Output file name (default: [inFile]_Expanded.csv)")
   parser.add_argument("-p",  metavar="popfiles",     type=str, nargs="?", default="/Users/thea.sandmael/population_density", help = "Folder with population density files.")
   parser.add_argument("inFile",      type=str, nargs=1,   help="Directory or file with pre-tornadic csvs")
   parser.add_argument("radarFilePath", type=str, nargs=1,   help="List of NEXRAD radars csv")
   parser.add_argument("tcFile",      type=str, nargs=1,   help="List of TC tornadoes.")
   parser.add_argument("outputDir",    type=str, nargs=1,   help="Output directory where the output file will be saved")
   args = parser.parse_args(sys.argv[1:])

   # Check if required input paths are valid
   if not path.exists(args.inFile[0]):
      print("Input pre-tornadic file {} does not exist. Exiting.".format(args.inFile[0]))
      exit()
   if not path.exists(args.radarFilePath[0]):
      print("Input radar file {} does not exist. Exiting.".format(args.radarFilePath[0]))
      exit()
   if not path.exists(args.tcFile[0]):
      print("Input TC tornado file {} does not exist. Exiting.".format(args.tcFile[0]))
      exit()

   # Check if the directory exists
   if not path.exists(args.outputDir[0]):
      # Ask the user if they want to create the directory
      create_dir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.outputDir[0])).strip().lower()

      if create_dir == "y":
         try:
            makedirs(args.outputDir[0])
            print("Directory {} created successfully.".format(args.outputDir[0]))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()
         
   main(args.inFile[0], args.radarFilePath[0], args.tcFile[0], args.outputDir[0], outputFile = args.o)