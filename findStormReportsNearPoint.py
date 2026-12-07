#! /bin/bash

import sys, time, argparse, re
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


def main(reportFile, point, outputDir, outputFile = 'stormReportsNearX', distanceThreshold = 1.5):
   outputFile = re.sub(r'[X]', point, outputFile)
   point = re.sub(r'[^0-9+\-*/.,]', '', point)
   lat, lon = point.split(',')
   lat = float(lat)
   lon = float(lon)
   # Read in CSV and store as a dataframe
   try:
      reports = pd.read_csv(reportFile,encoding='ISO-8859-1')
   except OSError as err:
      print('***ERROR READING CSV FILE***: {}\n{}\nEXITING......'.format(reportFile,err))
      exit()
   
   fileInfo = [{"id" : entryid, "lat" : entrylat, "lon" : entrylon} for entrylat, entrylon, entryid in zip(reports["latitude"], reports["longitude"], reports["stormEventsReportID"])]
   
   print('Size of data:')
   print(len(reports))

   df = pd.DataFrame()
   ids = []
   #count = 0
   # Loop through the dataframe to download radar data for each DI
   for entry in tqdm(fileInfo):
      if calculateDist(entry["lat"], entry["lon"], lat, lon) <= distanceThreshold:
         ids.append(entry["id"])
   
   #torids   = list(set([id for id, pretor in zip(df["ID_date"], pretorcol) if pretor]))   
   ids = list(set(ids))

   df["timestamp (UTC)"]  = [reports[reports['stormEventsReportID'] == id]["timestamp"].iloc[0] for id in ids]
   df["eventID"]          = ids
   df["eventDescription"] = [reports[reports['stormEventsReportID'] == id]["details"].iloc[0] for id in ids]
   df["reportType"]       = [reports[reports['stormEventsReportID'] == id]["severeType"].iloc[0] for id in ids]
   df["magnitude"]        = [reports[reports['stormEventsReportID'] == id]["magnitude"].iloc[0] for id in ids]
   df["unit"]             = ["inch" if rep == "Hail" else "mph" if rep == "Wind" else "EF" if rep == "Tornado" else "N/A" for rep in df["reportType"]]
   print("Final size of data:")
   print(len(df))            
   # Write out dataframe to csv
   df.sort_values(by='timestamp (UTC)', inplace=True)
   df.reset_index(drop=True, inplace=True)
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
   parser = argparse.ArgumentParser(description='Creates a csv with storm reports within X km of a given location.')
   parser.add_argument('-o', metavar='outputFile', type=str,  nargs='?', default='stormReportsNearX', help='Output file name (default: stormReportsNearX.csv)')    
   parser.add_argument('-t', metavar='distanceThreshold', type=str,  nargs='?', default=1.5, help='Distance threshold in km.')    
   parser.add_argument('point',      type=str, nargs=1, help='latitude,longitude point')
   parser.add_argument('reportFile', type=str, nargs=1, help='Input csv')
   parser.add_argument('outputDir',  type=str, nargs=1, help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.reportFile[0]):
      print("{} does not exist. Please restart with valid data.".format(args.entryFile[0]))
      exit()
   if not path.exists(args.outputDir[0]):
      print("Creating {}.".format(args.outputDir[0]))
      print("mkdir {}".format(args.outputDir[0]))
      
   main(args.reportFile[0], args.point[0], args.outputDir[0], outputFile = args.o, distanceThreshold = args.t)

   #kelsi: 35.332673838701936,-97.44996004676442
