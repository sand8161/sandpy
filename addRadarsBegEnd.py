#############################################################################
#
# Adds nearby radars to CSV.
#
# Example command: python addRadars.py -d True Downloads/201201_pre_tornadic_done.csv
#                  Downloads/nexrad_info.csv /Users/theasandmael/test
#
# Author:     Thea Sandmael - 20200402
# Last edit:  Thea Sandmael - 20250205
#
#############################################################################

import argparse, sys
import numpy  as np
import pandas as pd
from math import atan2, cos, radians, sin, sqrt
from os   import makedirs, path 
from tqdm import tqdm

def main(inFile, radarFilePath, outputDir, dualPol = False, outputFile = '',
         nearestRadar = False, thresholdKm = 300, latName = '', lonName = '', radarName = ''):
   
   if outputFile == '':
      if nearestRadar:
         outputFile = inFile[inFile.rfind('/')+1:-4] + "_nearestradar"
      else:
         outputFile = inFile[inFile.rfind('/')+1:-4] + "_extraradars"
   
   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inFile, encoding = "ISO-8859-1", low_memory = False)
   except OSError as err:
      print("Error reading CSV: {}\n{}\nExiting.".format(inFile, err))
      exit()
   
   lats, lons, radars, dates = readRadarCSV(radarFilePath, latName, lonName, radarName)
   
   try:  
      radarInfo = [list([icao, lat, lon, date])
                   for icao, lat, lon, date in zip(radars, lats, lons, dates)]
   except:
      print("Trying to read columns of {}.\nExiting.".format(radarFilePath))
      exit()

   if dualPol:
      try:
         distdiffbeg = [sorted([[calculateDist(lat, lon, info[1], info[2]), info[0]]
                             if ((calculateDist(lat, lon, info[1], info[2]) <= thresholdKm)
                                and (info[3] <= int(timestamp[0:8])))
                             else [99900, "-99900"] for info in radarInfo])
                     for lat, lon, timestamp
                     in zip(tqdm(dfi[dfi.columns[np.where(dfi.columns.str.contains("beginlat",  case = False))[0][0]]]),
                            dfi[dfi.columns[np.where(dfi.columns.str.contains("beginlon",       case = False))[0][0]]],
                            dfi[dfi.columns[np.where(dfi.columns.str.contains("begintimestamp", case = False))[0][0]]])]   
      except OSError as err:
         print("{}.\nExiting.".format(err))
         exit()
      try:
         distdiffend = [sorted([[calculateDist(lat, lon, info[1], info[2]), info[0]]
                             if ((calculateDist(lat, lon, info[1], info[2]) <= thresholdKm)
                                and (info[3] <= int(timestamp[0:8])))
                             else [99900, "-99900"] for info in radarInfo])
                     for lat, lon, timestamp
                     in zip(tqdm(dfi[dfi.columns[np.where(dfi.columns.str.contains("endlat",  case = False))[0][0]]]),
                            dfi[dfi.columns[np.where(dfi.columns.str.contains("endlon",       case = False))[0][0]]],
                            dfi[dfi.columns[np.where(dfi.columns.str.contains("endtimestamp", case = False))[0][0]]])]   
      except OSError as err:
         print("{}.\nExiting.".format(err))
         exit()
   else:
      try:
         distdiffbeg = [sorted([[calculateDist(lat, lon, info[1], info[2]), info[0]]
                             if (calculateDist(lat, lon, info[1], info[2]) <= thresholdKm)
                             else [99900, "-99900"] for info in radarInfo])
                     for lat, lon in zip(tqdm(dfi[dfi.columns[np.where(dfi.columns.str.contains("beginlat", case = False))[0][0]]]),
                                         dfi[dfi.columns[np.where(dfi.columns.str.contains("beginlon", case = False))[0][0]]])]   
      except OSError as err:
         print("{}.\nExiting.".format(err))
         exit()
      try:
         distdiffend = [sorted([[calculateDist(lat, lon, info[1], info[2]), info[0]]
                             if (calculateDist(lat, lon, info[1], info[2]) <= thresholdKm)
                             else [99900, "-99900"] for info in radarInfo])
                     for lat, lon in zip(tqdm(dfi[dfi.columns[np.where(dfi.columns.str.contains("endlat", case = False))[0][0]]]),
                                         dfi[dfi.columns[np.where(dfi.columns.str.contains("endlon", case = False))[0][0]]])]   
      except OSError as err:
         print("{}.\nExiting.".format(err))
         exit()
      
   if nearestRadar:
      begradars = [distdiffbeg[i][0][1] for i in range(len(distdiffbeg))]
      endradars = [distdiffend[i][0][1] for i in range(len(distdiffend))]

      dfi["dualpol"] = [1 if (beg != "-99900") and (end != "-99900") else 0 for beg, end in zip(begradars, endradars)]
      dfi["dualpolBeginRadar"] = ["-99900" if beg == rad else beg for beg, rad in zip(begradars, dfi["beginRadar"])]
      begdist = [distdiffbeg[i][0][0] for i in range(len(distdiffbeg))]
      dfi["dualpolBeginRange"] = ["-99900" if rad == "-99900" else dist for dist, rad in zip(begdist, dfi["dualpolBeginRadar"])]
      dfi["dualpolEndRadar"] = ["-99900" if end == rad else end for end, rad in zip(endradars, dfi["endRadar"])]
      enddist = [distdiffend[i][0][0] for i in range(len(distdiffend))]
      dfi["dualpolEndRange"] = ["-99900" if rad == "-99900" else dist for dist, rad in zip(enddist, dfi["dualpolEndRadar"])]
   else:               
      begradars = [[distdiffbeg[i][j][1] for j in range(len(distdiffbeg[i]))
                   if distdiffbeg[i][j][0] != 99900] for i in range(len(distdiffbeg))]
   
      colName = "beginExtraRadars"
   
      try: 
         for begradar, origRadar in zip(begradars, dfi[dfi.columns[np.where(dfi.columns.str.contains("beginradar", case = False))[0][0]]]):
            if origRadar in begradar:
               begradar.remove(origRadar)
      except:
         print("No radar column exists in {}".format(inFile))
   
         outputFile = outputFile.replace("extra", '')
         colName = "beginRadars"
   
      dfi[colName] = ["-99900" if not begradars[i] else ' '.join(begradars[i]) for i in range(len(begradars))]
      
      endradars = [[distdiffend[i][j][1] for j in range(len(distdiffend[i]))
                 if distdiffend[i][j][0] != 99900] for i in range(len(distdiffend))]
   
      colName = "endExtraRadars"
   
      try: 
         for endradar, origRadar in zip(endradars, dfi[dfi.columns[np.where(dfi.columns.str.contains("endradar", case = False))[0][0]]]):
            if origRadar in endradar:
               endradar.remove(origRadar)
      except:
         print("No radar column exists in {}".format(inFile))
   
         outputFile = outputFile.replace("extra", '')
         colName = "endRadars"
   
      dfi[colName] = ["-99900" if not endradars[i] else ' '.join(endradars[i]) for i in range(len(endradars))]
   
   #spouttext = [1 if "spout" in tex.lower() else 0 for tex in dfi["details"]]
   
   #dfi["spout2"] = [1 if tex or sp == 1 else 0 for tex, sp in zip(spouttext, dfi["spout"])]
   
   # Write out dataframe to csv
   print("This is the output file name: " + outputFile + ".csv")
   dfi.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir, outputFile)), index = False)

   return 0

def calculateDist(lat1, lon1, lat2, lon2):
   rlat1 = radians(lat1)
   rlon1 = radians(lon1)
   rlat2 = radians(lat2)
   rlon2 = radians(lon2)
   
   dlon = rlon2 - rlon1
   dlat = rlat2 - rlat1
   
   a = sin(0.5 * dlat)**2 + cos(rlat1) * cos(rlat2) * sin(0.5 * dlon)**2
   c = 2 * atan2(sqrt(a), sqrt(1 - a))
   
   distance = 6373.0 * c
   
   return round(distance, 2)

def readRadarCSV(radarFile, latName, lonName, radarName):
   try:
      rdf = pd.read_csv(radarFile, encoding = "ISO-8859-1")
   except OSError as err:
      print("Unable to read {}.".format(radarFile,err))
      sys.exit(1)
   if (latName != '') and (latName in rdf):
      lats = rdf[latName]
   elif "lat" in rdf:
      lats = rdf["lat"]
   elif "LAT" in rdf:
      lats = rdf["LAT"]
   elif "latitude" in rdf:
      lats = rdf["latitude"]
   elif "LATITUDE" in rdf:
      lats = rdf["LATITUDE"]
   elif "lats" in rdf:
      lats = rdf["lats"]
   elif "LATS" in rdf:
      lats = rdf["LATS"]
   elif "latitudes" in rdf:
      lats = rdf["latitudes"]
   elif "LATITUDES" in rdf:
      lats = rdf["LATITUDES"]
   else:
      print("Latitude column not found in {}.".format(radarFile))
      sys.exit(1)
   if (lonName != '') and (lonName in rdf):
      lons = rdf[lonName]
   elif "lon" in rdf:
      lons = rdf["lon"]
   elif "LON" in rdf:
      lons = rdf["LON"]
   elif "longitude" in rdf:
      lons = rdf["longitude"]
   elif "LONGITUDE" in rdf:
      lons = rdf["LONGITUDE"]
   elif "lons" in rdf:
      lons = rdf["lons"]
   elif "LATS" in rdf:
      lons = rdf["LATS"]
   elif "longitudes" in rdf:
      lons = rdf["longitudes"]
   elif "LONGITUDES" in rdf:
      lons = rdf["LONGITUDES"]
   else:
      print("Longitude column not found in {}.".format(radarFile))
      sys.exit(1)
   if (radarName != '') and (radarName in rdf):
      rads = rdf[radarName]
   elif "rda_id" in rdf:
      rads = rdf["rda_id"]
   elif "ICAO" in rdf:
      rads = rdf["ICAO"]
   else:
      print("Radar ID column not found in {}.".format(radarFile))
      sys.exit(1)
   try:
      dates = rdf["DUALPOL_DATE"]
   except:
      print("Cannot find DUALPOL_DATE in columns in {}.\nExiting.".format(radarFile))
      exit()
   return lats, lons, rads, dates

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Adds nearby radars to CSV within a set range.")
   parser.add_argument("-d", metavar = "dualPol", type = bool, nargs = '?', default = False,
                       help = "Filters out radars without dual-pol data availiable.")    
   parser.add_argument("-o", metavar = "outputFile", type = str, nargs = '?',
                       default = '', help = "Output file name (default: [inFile]_extraradars.csv)")    
   parser.add_argument("-n", metavar = "nearestRadar", type = bool, nargs = '?',
                       default = False, help = "Add only the nearest radar.")    
   parser.add_argument("-t", metavar = "thresholdKm", type = int, nargs = '?',
                       default = 300, help = "Threshold in km for radars to include. Default = 300.")        
   parser.add_argument("--lt", metavar = "latName", type = str, nargs = '?',
                       default = '', help = "Specify latitude column name for "
                       "list of radars if the column name is not one of the "
                       "following (all upper or lower case): "
                       "lat, lats, latitude, latitudes.")
   parser.add_argument("--ln", metavar = "lonName", type = str, nargs = '?',
                       default = '', help = "Specify longitude column name for "
                       "list of radars if the column name is not one of the "
                       "following (all upper or lower case): "
                       "lon, lons, longitude, longitudes.")
   parser.add_argument("--rn", metavar = "radarName", type = str, nargs = '?',
                       default = '', help = "Specify radar column name for list "
                       "of radars if the column name is not one of the following: "
                       "rda_id, ICAO.")
   parser.add_argument("inFile",  type = str, nargs = 1, help = "Path to CSV with reports.")
   parser.add_argument("radFile", type = str, nargs = 1, help = "Path to CSV with radars.")
   parser.add_argument("outDir",  type = str, nargs = 1, help = "Path to output directory.")
   args = parser.parse_args(sys.argv[1:])
   
   if not path.exists(args.inFile[0]):
      print("Input file {} does not exist.\nExiting.".format(args.inFile[0]))
      exit()
   
   if not path.exists(args.radFile[0]):
      print("Radar file {} does not exist.\nExiting.".format(args.radFile[0]))
      exit()
       
   if not path.exists(args.outDir[0]):
      print("Output directory {} does not exist.".format(args.outDir[0]))
      userInput = input("Do you want to create directory {}? (y/n) ".format(args.outDir[0]))
            
      if (userInput.lower() == 'y') or ("yes" in userInput.lower()):
         print("Creating directory {}".format(args.outDir[0]))
         makedirs(args.outDir[0])
      elif (userInput.lower() == 'n') or ("no" in userInput.lower()):
         print("Not creating directory.\nExiting.")
         exit()
      else:
         print("Cannot interpret input.\nExiting.")
         exit()
       
   main(args.inFile[0], args.radFile[0], args.outDir[0], dualPol = args.d,
        outputFile = args.o, nearestRadar = args.n, thresholdKm = args.t,
        latName = args.lt, lonName = args.ln, radarName = args.rn)
   