#############################################################################
#
# Description: 
#
# Example command: python addWarningAndReportsToTracks.py /Users/thea.sandmael/NWS_warnings/2023_tsmf_sbw/wwa_202301010000_202312312359.shp /Users/thea.sandmael/2023_Storm_Reports.csv /Users/thea.sandmael/Downloads/20230419-15-track.csv $PWD
#
# Author:    Thea Sandmael - 20240123
# Last edit: Thea Sandmael - 20250730
#
#############################################################################

import argparse, time
from datetime import datetime
import geopandas as gpd
import numpy as np
import pandas as pd
from calendar import timegm
from shapely.geometry import Point
from math import sin, cos, sqrt, atan2, radians
from os import path, makedirs
from sys import argv, exit
from tqdm import tqdm

# A lot of this code can be made more efficient following methods in expandReports.py

def main(trackFile, outputDir, warningsFile = '', reportFile = '',
         outputFile = '', timeThreshold = 5, distanceThreshold = 20,
         dateformat = "%Y-%m-%d"):
   try:
      dftrack = pd.read_csv(trackFile, encoding = "ISO-8859-1", na_values = ["-99900",-99900])
   except OSError as err:
      print("Unable to read {}.".format(trackFile, err))
      exit(1)
   
   if warningsFile:
      try:
         dfwarn = gpd.read_file(warningsFile)#, crs=gpd.read_file(warningsFile).crs)
      except OSError as err:
         print("Unable to read {}.".format(warningsFile, err))
         exit(1)
      
   if reportFile:
      try:
         dfrep = pd.read_csv(reportFile, encoding = "ISO-8859-1", na_values = ["-99900",-99900], low_memory=False)
      except OSError as err:
         print("Unable to read {}.".format(reportFile, err))
         exit(1)
   
   if outputFile == '':
      info = "_"
      if warningsFile: info += "Warning"
      if reportFile: info += "Report"
      info += "Info"
      outputFile = trackFile[trackFile.rfind('/')+1:-4] + info
   
   #TODO: Fix read in
   indices, unixs, lats, lons = readTrackCSV(dftrack, dateFormat = dateformat, fileName = trackFile)
   tracks = pd.DataFrame({'unix': unixs, 'lat': lats, 'lon': lons})
   tracks = tracks.set_index(pd.Index(indices))
   tracks["point"] = gpd.GeoSeries([Point(lon, lat) for lon, lat in zip(tracks["lon"], tracks["lat"])])

   if reportFile:
      validreps = dfrep[dfrep.apply(
       lambda row: any(
           (row['beginUnix'] - (timeThreshold * 60) <= unix <= row['endUnix'] + (timeThreshold * 60))
           for unix in tracks['unix']), axis=1)]

      validreps["magnitude"].replace('U', -1, inplace=True)
      validreps["maxMagnitudeAcrossSeg"].replace('U', -1, inplace=True)

      tracks["reportIDs"] = "-99900"
      tracks["reportTypes"] = "-99900"
      reptimes = [np.arange(btime, etime + 60, 60) for btime, etime in zip(validreps["beginUnix"], validreps["endUnix"])]
   
   #for i in range(len(reptimes)):
   #   replat = np.linspace(dfrep["beginLatitude"][i], dfrep["endLatitude"][i], len(reptimes[i]))
   #   replon = np.linspace(dfrep["beginLongitude"][i], dfrep["endLongitude"][i], len(reptimes[i]))

   if warningsFile:
      tracks["warningID"] = "-99900"
      #TODO: Remove stuff that's not needed anymore
      dfwarn["ISSUED_unix"] = np.array([timegm(time.strptime(x, "%Y%m%d%H%M")) for x in dfwarn["ISSUED"]])
      dfwarn["EXPIRED_unix"] = np.array([timegm(time.strptime(x, "%Y%m%d%H%M")) for x in dfwarn["EXPIRED"]])
      validwarns = dfwarn[dfwarn.apply(
       lambda row: any(
           (row['ISSUED_unix'] - (timeThreshold * 60) <= unix <= row['EXPIRED_unix'] + (timeThreshold * 60))
           for unix in tracks['unix']), axis=1)]
      validwarns["ID"] = ["{}-{}{}-{}".format(i[:4], p, c, str(etn).zfill(4)) for i, c, p, etn in zip(validwarns["ISSUED"], validwarns["WFO"], validwarns["PHENOM"], validwarns["ETN"])]

   print("Linking tracks to info:")
   for index, row in tqdm(tracks.iterrows()):
      if reportFile:
         reps = validreps[validreps.apply(lambda row2: (row2['beginUnix'] - (timeThreshold * 60) <= row["unix"] <= row2['endUnix'] + (timeThreshold * 60)), axis=1)]
         if len(reps) > 0:
            reptimes = [np.arange(btime, etime + 60, 60) for btime, etime in zip(reps["beginUnix"], reps["endUnix"])]
            mintimes = [np.argmin([abs(row["unix"]-reptime) for reptime in reptimes2]) for reptimes2 in reptimes]
            replats = [np.linspace(reps["beginLatitude"].iloc[i], reps["endLatitude"].iloc[i], len(reptimes[i]))[mintimes[i]] for i in range(len(reptimes))]
            replons = [np.linspace(reps["beginLongitude"].iloc[i], reps["endLongitude"].iloc[i], len(reptimes[i]))[mintimes[i]] for i in range(len(reptimes))]
            validdistreps = pd.DataFrame(reps.iloc[ind]
                                         for ind in range(len(reptimes))
                                         if calculateDist(row["lat"], row["lon"], replats[ind], replons[ind]) <= distanceThreshold)
            if len(validdistreps) > 0:
               tracks.at[index, 'reportIDs'] = ':'.join(map(str, validdistreps["stormEventsReportID"].tolist()))
               tracks.at[index, 'reportTypes'] = ':'.join(f"{count} {value}" for value, count in validdistreps["type"].value_counts().items())
      if warningsFile:
         warns = validwarns[validwarns.apply(lambda row2: (row2['ISSUED_unix'] - (timeThreshold * 60) <= row["unix"] <= row2['EXPIRED_unix'] + (timeThreshold * 60)) and (row2["geometry"].contains(row["point"])), axis=1)]
         if len(warns) > 0:
            tracks.at[index, "warningID"] = ':'.join(map(str, warns["ID"].tolist()))
               
   dfout = dftrack.merge(tracks, left_index=True, right_index=True)
   columntoremove = ["point", "lat", "lon"]

   dfout.drop(columns = columntoremove, inplace=True)
   print("Writing file: {}/{}.csv".format(outputDir,outputFile))
   dfout.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir,outputFile)), index = False, na_rep=-99900)
   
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

def readTrackCSV(df, latName = '', lonName = '', dateName = '', timeName = '', dateFormat = '', fileName = ''): 
   dateNames = ["date_utc", "date", "timestamp", "timeStamp", "DATE", "Date", "DATE_UTC", "Date_UTC", "TIMESTAMP"]
   if (dateName != '') and (dateName in df):
      df[dateName] = pd.to_datetime(df[dateName], errors='coerce')
      df = df.dropna(subset=[dateName])
      dates = df[dateName]
   elif sum([header in df for header in dateNames]) == 1:
      dateName = next((header for header in dateNames if header in df.columns), None)
      df[dateName] = pd.to_datetime(df[dateName], errors='coerce')
      df = df.dropna(subset=[dateName])
      dates = df[dateName]
   else:
      print("Date column not found or ambiguous (more than one column matches the list of possible date names) in {}.".format(fileName))
      exit(1)
   timeNames = ["time", "TIME", "Time"]
   if (timeName != '') and (timeName in df):
      times = df[timeName]
   elif sum([header in df for header in timeNames]) == 1:
      times = df[next((header for header in timeNames if header in df.columns), None)]
   else:
      print("Time column not found or ambiguous (more than one column matches the list of possible time names) in {}.".format(fileName))
      exit(1)
   latNames = ["lat", "LAT", "latitude", "LATITUDE", "lats", "LATS", "latitudes", "LATITUDES"]
   if (latName != '') and (latName in df):
      lats = df[latName]
   elif sum([header in df for header in latNames]) == 1:
      lats = df[next((header for header in latNames if header in df.columns), None)]
   else:
      print("Latitude column not found or ambiguous (more than one column matches the list of possible latitude names) in {}.".format(fileName))
      exit(1)
   lonNames = ["lon", "LON", "longitude", "LONGITUDE", "lons", "LONS", "longitudes", "LONGITUDES"]
   if (lonName != '') and (lonName in df):
      lons = df[latName]
   elif sum([header in df for header in lonNames]) == 1:
      lons = df[next((header for header in lonNames if header in df.columns), None)]
   else:
      print("Longitude column not found or ambiguous (more than one column matches the list of possible longitude names) in {}.".format(fileName))
      exit(1)
   timestamps = dates.astype(str) + '-' + times.apply(lambda x: format(int(x), '04d')).astype(str) + "+0000"
   unixtimes = [int(datetime.strptime(timestamp, dateFormat + "-%H%M%z").timestamp()) for timestamp in timestamps]
   return df.index.to_list(), unixtimes, lats.tolist(), lons.tolist()
 
if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Attaches warning and report info to storm tracks. \
   \n Usage: {} <path_to_warning_shapefile> <path_to_report_csv> <path_to_storm_track_csv> <output_directory>")
   parser.add_argument('-d', metavar='distanceThreshold', type=float, nargs='?', default=20,         help='Distance threshold for linking reports (default: 20 km)')    
   parser.add_argument('-f', metavar='dateformat',        type=str,   nargs='?', default="%Y-%m-%d", help='Input file date format.')    
   parser.add_argument('-o', metavar='outputFile',        type=str,   nargs='?', default='', help='Output file name (default: [inFile]_Info.csv)')    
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
   if not args.w and not args.r:
      print("Neither warning file nor report file specified. Call with either -r or -w keyword. Exiting.")
      exit()
      
   if args.r and not path.exists(args.r):
      print("Input report file {} does not exist. Exiting.".format(args.r))
      exit()
   
   if args.w and not path.exists(args.w):
      print("Input warning file {} does not exist. Exiting.".format(args.w))
      exit()

   # Check if the directory exists
   if not path.exists(args.outputDir[0]):
      # Ask the user if they want to create the directory
      create_dir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.outputDir[0])).strip().lower()
      
      if create_dir == 'y':
         try:
            makedirs(args.outputDir[0])
            print("Directory '{}' created successfully.".format(args.outputDir[0]))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()

   main(args.trackFile[0], args.outputDir[0], warningsFile = args.w,
        reportFile = args.r, outputFile = args.o, timeThreshold = args.t,
        distanceThreshold = args.d, dateformat = args.f)