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
      outputFile = torFile[torFile.rfind('/')+1:-4] + '_NTDAInfo'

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
      
   ntdaInfo = []
   ntdaappend = ntdaInfo.append
   for row in dfntda.itertuples(index=True, name='Pandas'):
      ntdaappend([timegm(time.strptime(getattr(row, "TimeStamp"), '%Y%m%d-%H%M')),getattr(row, "Latitude"),getattr(row, "Longitude")])
   print('Size of data:')
   print(len(dftor))

   torarr = []

   count = 0
   # Loop through the dataframe to download radar data for each DI
   for row in tqdm(dftor.itertuples(index=True, name='Pandas')):      
      # Pull data for the row
      torUnixTime = timegm(time.strptime(getattr(row, "timestamp"), '%Y%m%d-%H%M'))
      lat = getattr(row, 'latitude')
      lon = getattr(row, 'longitude')
      
      for info in ntdaInfo:
         if abs(info[0] - torUnixTime) <= 90:
            #print("timediff = {}".format(abs(info[0] - ntdaUnixTime)))
            #dist = calculateDist(lat, lon, info[1], info[2])
            #print("dist = {}".format(dist))        
            if calculateDist(lat, lon, info[1], info[2]) <= 15.0:
               count += 1
               #print(count)
               tor = 1
               break
            else: tor = 0
         else: tor = 0
       
      torarr.append(tor)
   
   print("number that should be detected = {}".format(count))
   
   dftor["detected"] = torarr

   print("Final size of data:")
   print(len(dftor))            
   # Write out dataframe to csv
   dftor.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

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