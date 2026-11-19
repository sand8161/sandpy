#! /bin/bash

import sys, argparse, time
import numpy as np
import pandas as pd
from calendar import timegm
from math import sin, cos, sqrt, atan2, radians
from os import path
from sys import argv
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


def main(inFile, SPCFilePath, outputDir, outputFile = ''):
   if outputFile == '':
       outputFile = inFile[inFile.rfind('/')+1:-4] + '_SPC'

   print('This is the output file name: ' + outputFile)
   
   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inFile,encoding='ISO-8859-1',low_memory=False)
   except OSError as err:
      print('***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......'.format(inFile,err))
      exit()
   
   # Read in CSV and store as a dataframe
   try:
      dfs = pd.read_csv(SPCFilePath,encoding='ISO-8859-1')
   except OSError as err:
      print("***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......".format(SPCFilePath,err))
      exit()
       
   stormTimes = np.array([timegm(time.strptime(stamp, "%Y%m%d-%H%M")) for stamp in dfi["timestamp"]])
   spcTimes   = np.array([timegm(time.strptime(stamp, "%Y%m%d-%H%M")) for stamp in dfs["timestamp"]])
   
   print('Total number of lines:')
   print(len(dfi))

   label = []
   rm    = []
   qlcs  = []

   for stime, lat, lon in zip(tqdm(stormTimes), dfi['lat'], dfi['lon']):
      nearTimes = np.argwhere(np.logical_and(spcTimes >= stime - 600, spcTimes <= stime + 600))
      
      if len(nearTimes) == 0:
         label.append(-99900)
         rm.append(-99900)
         qlcs.append(-99900)
         continue
      
      timeDiff = np.abs(spcTimes[nearTimes] - stime)
      
      minin = nearTimes[np.where(timeDiff == timeDiff.min())]
        
      dist  = np.array([calculateDist(lat, lon, slat, slon) for slat, slon in zip(dfs["lat"][minin], dfs["lon"][minin])])
      
      if dist.min() < 100:
         label.append(np.array(dfs["mode"][minin])[dist.argmin()])
         rm.append(np.array(dfs["RM"][minin])[dist.argmin()])
         qlcs.append(np.array(dfs["QLCS"][minin])[dist.argmin()])
      else:
         label.append(-99900)
         rm.append(-99900)
         qlcs.append(-99900)
      
   dfi["SPC_label"] = label
   dfi["SPC_RM"]    = rm
   dfi["SPC_QLCS"]  = qlcs
       
   # Write out dataframe to csv
   dfi.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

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
   parser = argparse.ArgumentParser(description='Adds SPC labels.')
   parser.add_argument('-o', metavar='outputFile', type=str,  nargs='?', default='', help='Output file name (default: [inFile]_SPC.csv)')    
   parser.add_argument('inFile',      type=str, nargs=1, help='Storm report csv')
   parser.add_argument('SPCFilePath', type=str, nargs=1, help='SPC Label csv')
   parser.add_argument('outputDir',   type=str, nargs=1, help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.inFile[0]):
      print("***inFile DOES NOT EXISTS*** Exiting.....")
      exit()
   
   # Check if required input paths are valid
   if not path.exists(args.SPCFilePath[0]):
      print("***inFile DOES NOT EXISTS*** Exiting.....")
      exit()

   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
      
   main(args.inFile[0], args.SPCFilePath[0], args.outputDir[0], outputFile = args.o)