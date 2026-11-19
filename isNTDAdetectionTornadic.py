#! /bin/bash

import sys, time, argparse
import pandas as pd
import numpy as np
import datetime
from calendar import timegm
from os import path
from sys import argv
from math import sin, cos, sqrt, atan2, radians
from tqdm import tqdm

#############################################################################
#
# Reads in StormEvent files from NCEI from a specified folder and year range and writes
# a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.
# You can set a time threshold to not include severe reports within a certain time of a tornado.
#
# Example command: python expandReports.py /Users/theasandmael/2011_Severe_Storm_Reports_Dual-pol_Only.csv /Users/theasandmael/Documents/nexrad-stations.csv /Users/theasandmael
#
# Author:  Thea Sandmael - 20190514
#
#############################################################################


def main(ntdaFile, torFile, outputDir, outputFile = ''):
   if outputFile == '':
      outputFile = ntdaFile[ntdaFile.rfind('/')+1:-4] + '_TorInfo'

   print('This is the output file name: ' + outputFile)
   
   # Read in CSV and store as a dataframe
   try:
      dfntda = pd.read_csv(ntdaFile,encoding='ISO-8859-1')
   except OSError as err:
      print('***ERROR READING NTDA CSV FILE***: {}\n{}\nEXITING......'.format(ntdaFile,err))
      exit()
   
   # Read in CSV and store as a dataframe
   try:
      dftor = pd.read_csv(torFile,encoding='ISO-8859-1')
   except OSError as err:
      print("***ERROR READING TORNADO CSV FILE***: {}\n{}\nEXITING......".format(torFile,err))
      exit()
   
   #tor = [1 if (abs(timegm(time.strptime(tortime, '%Y%m%d-%H%M')) - ntdatime) <= 90) and (calculateDist(lat, lon, torlat, torlon) <= 15.0) else 0
   #         for lat, lon, ntdatime in tqdm(zip(dfntda["lat"], dfntda["lon"], dfntda["time"]))
   #         for torlat, torlon, tortime in zip(dftor["lat"], dftor["lon"], dftor["timestamp"])]
   
   #torInfo = [{"time" : timegm(time.strptime(tortime, '%Y%m%d-%H%M')), "lat" : torlat, "lon" : torlon} for torlat, torlon, tortime in zip(dftor["lat"], dftor["lon"], dftor["timestamp"])]
   torInfo = [{"time" : timegm(time.strptime(tortime, '%Y%m%d-%H%M')), "lat" : torlat, "lon" : torlon} for torlat, torlon, tortime in zip(dftor["latitude"], dftor["longitude"], dftor["timestamp"])]
   
   #ntdaInfo = [{"time" : ntdatime, "lat" : ntdalat, "lon" : ntdalon} for ntdalat, ntdalon, ntdatime in zip(dfntda["Lat"], dfntda["Lon"], dfntda["Time"])]
   ntdaInfo = [{"time" : ntdatime, "lat" : ntdalat, "lon" : ntdalon} for ntdalat, ntdalon, ntdatime in zip(dfntda["Latitude"], dfntda["Longitude"], dfntda["Time"])]
   
   print('Size of data:')
   print(len(dfntda))

   torcol = []

   #count = 0
   # Loop through the dataframe to download radar data for each DI
   for ntda in tqdm(ntdaInfo):      
      for tor in torInfo:
         if abs(tor["time"] - ntda["time"]) <= 300:
            #print("timediff = {}".format(abs(info[0] - ntdaUnixTime)))
            #dist = calculateDist(lat, lon, info[1], info[2])
            #print("dist = {}".format(dist))        
            if calculateDist(ntda["lat"], ntda["lon"], tor["lat"], tor["lon"]) <= 20.0:
               #count += 1
               #print(count)
               tor = 1
               break
            else: tor = 0
         else: tor = 0
       
      torcol.append(tor)
   
   #torids   = list(set([id for id, tor in zip(dfntda["ID_date"], torcol) if tor]))   
   #tornadic = [1 if id in torids else 0 for id in dfntda["ID_date"]]
      
   #print("number that should be tor = {}".format(count))
   
   dfntda["Tornado"]   = torcol
   #dfntda["Tornadic"]  = tornadic
   #dfntda["Timestamp"] = [datetime.datetime.utcfromtimestamp(ntda["time"]).strftime('%Y%m%d-%H%M') for ntda in ntdaInfo]
   #dfntda["Year"]      = [timestamp[0:4]  for timestamp in dfntda["Timestamp"]]
   #dfntda["Month"]     = [timestamp[4:6]  for timestamp in dfntda["Timestamp"]]
   #dfntda["Day"]       = [timestamp[6:8]  for timestamp in dfntda["Timestamp"]]
   #dfntda["TimeHHMM"]  = [timestamp[9:13] for timestamp in dfntda["Timestamp"]]

   print("Final size of data:")
   print(len(dfntda))            
   # Write out dataframe to csv
   dfntda.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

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

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Links tor reports to NTDA file.')
   parser.add_argument('-o', metavar='outputFile', type=str,  nargs='?', default='',    help='Output file name (default: [inFile]_TorInfo.csv)')    
   parser.add_argument('ntdaFile', type=str, nargs=1,   help='NTDA csv')
   parser.add_argument('torFile',  type=str, nargs=1,   help='Tornado report csv')
   parser.add_argument('outputDir', type=str, nargs=1,   help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.ntdaFile[0]):
      print("***ntdaFile DOES NOT EXISTS*** Exiting.....")
      exit()    # Check if required input paths are valid
   if not path.exists(args.torFile[0]):
      print("***torFile DOES NOT EXISTS*** Exiting.....")
      exit()

   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
      
   main(args.ntdaFile[0], args.torFile[0], args.outputDir[0], outputFile = args.o)