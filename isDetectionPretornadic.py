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


def main(infile, pretorfile, outputDir, outputFile = ''):
   if outputFile == '':
      outputFile = infile[infile.rfind('/')+1:-4] + '_PretorInfo'

   print('This is the output file name: ' + outputFile)
   
   # Read in CSV and store as a dataframe
   try:
      df = pd.read_csv(infile,encoding='ISO-8859-1')
   except OSError as err:
      print('***ERROR READING CSV FILE***: {}\n{}\nEXITING......'.format(infile,err))
      exit()
   
   # Read in CSV and store as a dataframe
   try:
      dfpretor = pd.read_csv(pretorfile,encoding='ISO-8859-1')
   except OSError as err:
      print("***ERROR READING PRETORNADO CSV FILE***: {}\n{}\nEXITING......".format(pretorfile,err))
      exit()
   
   #pretor = [1 if (abs(timegm(time.strptime(pretortime, '%Y%m%d-%H%M')) - entrytime) <= 90) and (calculateDist(lat, lon, pretorlat, pretorlon) <= 15.0) else 0
   #         for lat, lon, entrytime in tqdm(zip(df["lat"], df["lon"], df["time"]))
   #         for pretorlat, pretorlon, pretortime in zip(dfpretor["lat"], dfpretor["lon"], dfpretor["timestamp"])]
   
   #pretorInfo = [{"time" : timegm(time.strptime(pretortime, '%Y%m%d-%H%M')), "lat" : pretorlat, "lon" : pretorlon} for pretorlat, pretorlon, pretortime in zip(dfpretor["lat"], dfpretor["lon"], dfpretor["timestamp"])]
   pretorInfo = [{"time" : timegm(time.strptime(pretortime, '%Y%m%d-%H%M')), "lat" : pretorlat, "lon" : pretorlon, "min" : pretormin} for pretorlat, pretorlon, pretortime, pretormin in zip(dfpretor["latitude"], dfpretor["longitude"], dfpretor["timestamp"],dfpretor["minPreTornado"])]
   
   #fileInfo = [{"time" : entrytime, "lat" : entrylat, "lon" : entrylon} for entrylat, entrylon, entrytime in zip(df["Lat"], df["Lon"], df["Time"])]
   fileInfo = [{"time" : timegm(time.strptime(entrytime, '%Y%m%d-%H%M')), "lat" : entrylat, "lon" : entrylon, "tor" : entrytor} for entrylat, entrylon, entrytime, entrytor in zip(df["latitude"], df["longitude"], df["timestamp"],df["tornado"])]
   
   print('Size of data:')
   print(len(df))

   pretorcol = []
   minutes = []

   #count = 0
   # Loop through the dataframe to download radar data for each DI
   for entry in tqdm(fileInfo):      
      if entry["tor"] == 1:
         pretorcol.append(-99900)
         minutes.append(-99900)
         continue
      for pretor in pretorInfo:
         if abs(pretor["time"] - entry["time"]) <= 300:
            #print("timediff = {}".format(abs(info[0] - entryUnixTime)))
            #dist = calculateDist(lat, lon, info[1], info[2])
            #print("dist = {}".format(dist))        
            if calculateDist(entry["lat"], entry["lon"], pretor["lat"], pretor["lon"]) <= 15.0:
               #count += 1
               #print(count)
               col = 1
               minute = pretor["min"]
               break
            else:
               col = 0
               minute = -99900
         else:
            col = 0
            minute = -99900       
      pretorcol.append(col)
      minutes.append(minute)
   
   #torids   = list(set([id for id, pretor in zip(df["ID_date"], pretorcol) if pretor]))   
   #tornadic = [1 if id in torids else 0 for id in df["ID_date"]]
      
   #print("number that should be pretor = {}".format(count))
   
   df["pretornadic"]   = pretorcol
   df["minutesPretornadic"]   = minutes
   #df["Tornadic"]  = tornadic
   #df["Timestamp"] = [datetime.datetime.utcfromtimestamp(entry["time"]).strftime('%Y%m%d-%H%M') for entry in fileInfo]
   #df["Year"]      = [timestamp[0:4]  for timestamp in df["Timestamp"]]
   #df["Month"]     = [timestamp[4:6]  for timestamp in df["Timestamp"]]
   #df["Day"]       = [timestamp[6:8]  for timestamp in df["Timestamp"]]
   #df["TimeHHMM"]  = [timestamp[9:13] for timestamp in df["Timestamp"]]

   print("Final size of data:")
   print(len(df))            
   # Write out dataframe to csv
   df.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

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
   parser = argparse.ArgumentParser(description='Links pretor locations to data points.')
   parser.add_argument('-o', metavar='outputFile', type=str,  nargs='?', default='',    help='Output file name (default: [inFile]_PretorInfo.csv)')    
   parser.add_argument('infile', type=str, nargs=1,   help='Input csv')
   parser.add_argument('pretorFile',  type=str, nargs=1,   help='Pretornado csv')
   parser.add_argument('outputDir', type=str, nargs=1,   help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.infile[0]):
      print("***entryFile DOES NOT EXISTS*** Exiting.....")
      exit()    # Check if required input paths are valid
   if not path.exists(args.pretorFile[0]):
      print("***torFile DOES NOT EXISTS*** Exiting.....")
      exit()

   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
      
   main(args.infile[0], args.pretorFile[0], args.outputDir[0], outputFile = args.o)