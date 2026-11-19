import argparse, sys
import numpy  as np
import pandas as pd
from math import atan2, cos, radians, sin, sqrt
from os   import makedirs, path 
from shapely.geometry import Polygon
from tqdm import tqdm

#############################################################################
#
# Adds nearby radars to CSV.
#
# Example command: python addRadars.py -d True Downloads/201201_pre_tornadic_done.csv
#                  Downloads/nexrad_info.csv /Users/theasandmael/test
#
# Author:  Thea Sandmael - 20200402
#
#############################################################################
#TODO: Not complete

def main(inFile, outputDir, radarFilePath, outputFile = '', latName = '', lonName = ''):
   if outputFile == '':
      outputFile = inFile[inFile.rfind('/')+1:-4] + "_nodup"

   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inFile,encoding="ISO-8859-1")
   except OSError as err:
      print("***ERROR READING WARNING CSV FILE***: {}\n{}\nEXITING......".format(inFile,err))
      exit()
   
   points = [Polygon(poly).centroid for poly in dfi["geometry"]]
   
   # Read in CSV and store as a dataframe
   radars, rlats, rlons, rdates = readRadarCSV(radarFilePath)
   
   try:  
      radarInfo = np.array([list([icao, lat, lon, date])
                   for icao, lat, lon, date in zip(radars, rlats, rlons, rdates)])

   except:
      print("Trying to read columns of {}.\nExiting.".format(radarFilePath))
      exit()
   
   print("Size of data before expansion:")
   print(len(dfi))
   
   print("Calculating times in UTC:")
   times = [np.arange(timegm(time.strptime(btime, "%Y%m%d-%H%M")), timegm(time.strptime(etime, "%Y%m%d-%H%M")) + 60, 60) for btime, etime in zip(tqdm(dfi["ISSUED"]), dfi["EXPIRED"])]

   ran = []
   rad = []
   lats = []
   lons = []
   lminr = []
   
   print("Calculating interpolated values:")
   for i in tqdm(range(len(times))):
      lat = np.linspace(dfi["beginLatitude"][i], dfi["endLatitude"][i], len(times[i]))
      lon = np.linspace(dfi["beginLongitude"][i], dfi["endLongitude"][i], len(times[i]))
      lats.extend(lat)
      lons.extend(lon)
      lminr.extend(np.min([np.arange(0, len(times[i])), np.arange(0, len(times[i]))[::-1]], axis=0))
      
      if dfi["beginRadar"][i] == dfi["endRadar"][i]:
         ran.extend(np.linspace(dfi["beginRange"][i], dfi["endRange"][i], len(times[i])))
         rad.extend([dfi["beginRadar"][i]]*len(times[i]))
      else:
         info1 = radarInfo[np.where(radarInfo == dfi["beginRadar"][i])[0][0]]
         info2 = radarInfo[np.where(radarInfo == dfi["endRadar"][i])[0][0]]
         dist1 = [calculateDist(lat1, lon1, float(info1[1]), float(info1[2])) for lat1, lon1 in zip(lat, lon)]
         dist2 = [calculateDist(lat2, lon2, float(info1[1]), float(info1[2])) for lat2, lon2 in zip(lat, lon)]
         
         minin = np.argmin([np.array(dist1),np.array(dist2)], axis=0) 
                
         ran.extend(np.min([np.array(dist1),np.array(dist2)], axis=0))
         rad.extend([[dfi["beginRadar"][i], dfi["endRadar"][i]][mini] for mini in minin])
      
   timesflat = [item for sublist in times for item in sublist]
   
   timeStamp = [time.strftime("%Y%m%d-%H%M", time.gmtime(reptime)) for reptime in timesflat]
   
   dfo = pd.DataFrame()
   
   dfo["timestamp"] = timeStamp
   dfo["year"]      = [stamp[0:4]  for stamp in timeStamp]
   dfo["month"]     = [stamp[4:6]  for stamp in timeStamp]
   dfo["day"]       = [stamp[6:8]  for stamp in timeStamp]
   dfo["time"]      = [stamp[9:13] for stamp in timeStamp]
   dfo["unixTime"]  = timesflat
   dfo["latitude"]  = lats#[item for sublist in lats  for item in sublist]
   dfo["longitude"] = lons#[item for sublist in lons  for item in sublist]
 
   for t in dfi["radarTimestamp"].unique():
      rtime = timegm(time.strptime(t, "%Y%m%d-%H%M%S"))
      dfr=dfi[dfi["radarTimestamp"]==t]
      timediff = {tt : abs(timegm(time.strptime(tt, "%Y%m%d-%H%M"))-rtime) for tt in dfr["timestamp"]}
      dfo = dfo.append(dfr[dfr["timestamp"] == min(timediff, key=timediff.get)], ignore_index = True)
      
   if dualPol:
      try:
         distdiff = [sorted([[calculateDist(lat, lon, info[1], info[2]), info[0]]
                             if ((calculateDist(lat, lon, info[1], info[2]) <= thresholdKm)
                                and (info[3] <= int(timestamp[0:8])))
                             else [99900, "-99900"] for info in radarInfo])
                     for lat, lon, timestamp
                     in zip(tqdm(dfi[dfi.columns[np.where(dfi.columns.str.contains("lat",  case = False))[0][0]]]),
                            dfi[dfi.columns[np.where(dfi.columns.str.contains("lon",       case = False))[0][0]]],
                            dfi[dfi.columns[np.where(dfi.columns.str.contains("timestamp", case = False))[0][0]]])]   
      except OSError as err:
         print("{}.\nExiting.".format(err))
         exit()
   else:
      try:
         distdiff = [sorted([[calculateDist(lat, lon, info[1], info[2]), info[0]]
                             if (calculateDist(lat, lon, info[1], info[2]) <= thresholdKm)
                             else [99900, "-99900"] for info in radarInfo])
                     for lat, lon in zip(tqdm(dfi[dfi.columns[np.where(dfi.columns.str.contains("lat", case = False))[0][0]]]),
                                         dfi[dfi.columns[np.where(dfi.columns.str.contains("lon", case = False))[0][0]]])]   
      except OSError as err:
         print("{}.\nExiting.".format(err))
         exit()
         
   if nearestRadar:      
      radars = [distdiff[i][0][1] for i in range(len(distdiff))]
      dfi["radar"]   = radars
      dfi["rangeKm"] = [distdiff[i][0][0] for i in range(len(distdiff))]
      ind = [i for i in range(len(radars)) if radars[i] == "-99900"]
      dfi.drop(ind, inplace = True)
   else:               
      radars = [[distdiff[i][j][1] for j in range(len(distdiff[i]))
                 if distdiff[i][j][0] != 99900] for i in range(len(distdiff))]
   
      colName = "extraradars"
   
      try: 
         for radar, origRadar in zip(radars, dfi[dfi.columns[np.where(dfi.columns.str.contains("radar", case = False))[0][0]]]):
            if origRadar in radar:
               radar.remove(origRadar)
      except:
         print("No radar column exists in {}".format(inFile))
   
         outputFile = outputFile.replace("extra", '')
         colName = "radars"
   
      dfi[colName] = ["-99900" if not radars[i] else ' '.join(radars[i]) for i in range(len(radars))]
   
   # Write out dataframe to csv
   print("This is the output file name: " + outputFile + ".csv")
   dfo.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir, outputFile)), index = False)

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
   
   return distance

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Removes duplicate radar data.")
   parser.add_argument("-o", metavar = "outputFile", type = str, nargs = '?',
                       default = '', help = "Output file name (default: [inFile]_nodup.csv)")       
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
   parser.add_argument("inFile",  type = str, nargs = 1, help = "Path to CSV with reports.")
   parser.add_argument("outDir",  type = str, nargs = 1, help = "Path to output directory.")
   parser.add_argument("radarFilePath",  type = str, nargs = 1, help = "Path to radar file.")
   args = parser.parse_args(sys.argv[1:])
   
   if not path.exists(args.inFile[0]):
      print("Input file {} does not exist.\nExiting.".format(args.inFile[0]))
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
       
   main(args.inFile[0], args.outDir[0], args.radarFilePath[0],  outputFile = args.o,
        latName = args.lt, lonName = args.ln)
   