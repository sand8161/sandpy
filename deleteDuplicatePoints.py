#! /bin/bash

import argparse, datetime, time
import numpy  as np
import pandas as pd
from calendar import timegm
from math import atan2, cos, radians, sin, sqrt
from os   import makedirs, path 
from sys  import argv
from tqdm import tqdm

#############################################################################
#
# Delete close duplicates.
#
# Example command: python deleteDuplicatePoints.py /Users/theasandmael/2011_Severe_Storm_Reports_Dual-pol_Only.csv /Users/theasandmael/Documents/nexrad-stations.csv /Users/theasandmael
#
# Author:  Thea Sandmael - 20200420
#
#############################################################################


def main(ntdaFile, torFile, outputDir, outputFile = ''):
   if outputFile == '':
      outputFile = ntdaFile[ntdaFile.rfind('/')+1:-4] + '_TorInfo'

   print('This is the output file name: ' + outputFile)
   
   # Read in CSV and store as a dataframe
   try:
      df = pd.read_csv(ntdaFile, encoding="ISO-8859-1", low_memory = False)
   except OSError as err:
      print("Error reading CSV: {}\n{}\nExiting.".format(ntdaFile, err))
      exit()
   
   for index, row in tqdm(df.iterrows()):
      simind = [idx for idx, timestamp in df["timestamp"].iteritems()
                if (abs(timegm(time.strptime(timestamp, '%Y%m%d-%H%M')) -
                        timegm(time.strptime(row["timestamp"], '%Y%m%d-%H%M'))) < 300)]
      
      dists = [calculateDist(row["lat"], row["lon"], simlat, simlon) for simlat, simlon in zip(df.iloc[simind]["lat"], df.iloc[simind]["lon"])]
      
      df.iloc[simind] 
   
   ntdaInfo = [{"time" : ntdatime, "lat" : ntdalat, "lon" : ntdalon} for ntdalat, ntdalon, ntdatime in zip(dfntda["lat"], dfntda["lon"], dfntda["time"])]
   
   print('Size of data:')
   print(len(dfntda))

   torcol = []

   #count = 0
   # Loop through the dataframe to download radar data for each DI
   for ntda in tqdm(ntdaInfo):      
      for tor in torInfo:
         if abs(tor["time"] - ntda["time"]) <= 90:
            #print("timediff = {}".format(abs(info[0] - ntdaUnixTime)))
            #dist = calculateDist(lat, lon, info[1], info[2])
            #print("dist = {}".format(dist))        
            if calculateDist(ntda["lat"], ntda["lon"], tor["lat"], tor["lon"]) <= 15.0:
               #count += 1
               #print(count)
               tor = 1
               break
            else: tor = 0
         else: tor = 0
       
      torcol.append(tor)
   
   torids   = list(set([id for id, tor in zip(dfntda["ID_date"], torcol) if tor]))   
   tornadic = [1 if id in torids else 0 for id in dfntda["ID_date"]]
      
   #print("number that should be tor = {}".format(count))
   
   dfntda["tornado"]   = torcol
   dfntda["tornadic"]  = tornadic
   dfntda["timestamp"] = [datetime.datetime.utcfromtimestamp(ntda["time"]).strftime('%Y%m%d-%H%M') for ntda in ntdaInfo]
   dfntda["year"]      = [timestamp[0:4]  for timestamp in dfntda["timestamp"]]
   dfntda["month"]     = [timestamp[4:6]  for timestamp in dfntda["timestamp"]]
   dfntda["day"]       = [timestamp[6:8]  for timestamp in dfntda["timestamp"]]
   dfntda["timehhmm"]  = [timestamp[9:13] for timestamp in dfntda["timestamp"]]

   print("Final size of data:")
   print(len(dfntda))            
   # Write out dataframe to csv
   dfntda.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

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
   parser = argparse.ArgumentParser(description="Removes close duplicates entries in storm report CSVs.")
   parser.add_argument("-o", metavar = "outputFile", type = str,  nargs = '?', \
                       default='', help = "Output file name (default: [inFile]_TorInfo.csv)")    
   parser.add_argument("ntdaFile",  type = str, nargs = 1, help = "NTDA csv")
   parser.add_argument("torFile",   type = str, nargs = 1, help = "Tornado report csv")
   parser.add_argument("outputDir", type = str, nargs = 1,
                       help = "Output directory where the output file will be saved")
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.ntdaFile[0]):
      print("{} does not exist. Exiting.".format(args.ntdaFile[0]))
      exit()
   if not path.exists(args.torFile[0]):
      print("{} does not exist. Exiting.".format(args.torFile[0]))
      exit()

   if not path.exists(args.outputDir[0]):
      print("Output directory {} does not exist.".format(args.outputDir[0]))
      userInput = input("Do you want to create directory {}? (y/n) ".format(args.outputDir[0]))
            
      if (userInput.lower() == 'y') or ("yes" in userInput.lower()):
         print("Creating directory {}".format(args.outDir[0]))
         makedirs(args.outputDir[0])
      elif (userInput.lower() == 'n') or ("no" in userInput.lower()):
         print("Not creating directory.\nExiting.")
         exit()
      else:
         print("Cannot interpret input.\nExiting.")
         exit()
      
   main(args.ntdaFile[0], args.torFile[0], args.outputDir[0], outputFile = args.o)