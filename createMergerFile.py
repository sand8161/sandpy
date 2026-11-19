#! /bin/bash

import sys, time, argparse
import pandas as pd
from os import path, system, listdir
from sys import argv
from tqdm import tqdm

#############################################################################
#
# Creates csv with merger flags based on radar data folder.
#
# Example command: python createReportFile.py /Users/theasandmael/radar /Users/theasandmael/Documents/nexrad-stations.csv /Users/theasandmael
#
# Author:  Thea Sandmael - 20220214
#
#############################################################################


def main(inputDir, radarFilePath, outputDir, inputFile = '', outputFile = '', dateFormat = "%Y%m%d"):
   # Check if new output file name is specified. If not, create one based on the data and options
   if outputFile == '':
      outputFile = 'MergerDomains'

   print("This is the output file name: " + outputFile)

   # Read in CSV and store as a dataframe
   try:
      dfr = pd.read_csv(radarFilePath,encoding='utf8')
   except OSError as err:
      print("***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......".format(radarFilePath,err))
      exit()
   
   dates = [dateFolder for dateFolder in sorted(listdir(inputDir)) if validDate(dateFolder, dateFormat)]
   
   if inputFile:
      try:
         dfi = pd.read_csv(inputFile,encoding='utf8')
      except OSError as err:
         print("***ERROR READING CSV FILE***: {}\n{}\nEXITING......".format(inputFile,err))
         exit()
      
      indates = [x[:8] for x in dfi["timestamp"]]
      nodates = set(dates)-set(indates)
      if not nodates:
         print("List of dates with no folder:")
         for d in nodates:
            print(d)
      dates = list(set(dates) & set(indates))
   
   lats = [[dfr[dfr["ICAO"]==radar]["LAT"].values[0]
           for radar in listdir(inputDir + '/' + dateFolder)
           if validRadar(radar)]
           for dateFolder in tqdm(dates)]
   
   lons = [[dfr[dfr["ICAO"]==radar]["LON"].values[0]
           for radar in listdir(inputDir + '/' + dateFolder)
           if validRadar(radar)]
           for dateFolder in tqdm(dates)]
   
   missingInd = [i for i, x in enumerate(lons) if not x]
   
   if len(missingInd) > 0:
      for ind in missingInd:
         print("Folder {} is missing radar data.".format(dates[ind]))
         del dates[ind]
         del lats[ind]
         del lons[ind]

   df = pd.DataFrame()

   df["date"] = dates
   
   df["t"] = ["{} {} 1".format(round(max(lat)+3,4), round(min(lon)-4,4)) for lat, lon in zip(lats,lons)]
   df["b"] = ["{} {}  0.500".format(round(min(lat)-3,4), round(max(lon)+4,4)) for lat, lon in zip(lats,lons)]
   
   df.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

   return 0

def validDate(date, dateFormat):
   try:
      time.strptime(date, dateFormat)
      return True
   except:
      return False
   
def validRadar(radar):
   if (len(radar) == 4) and ((radar[0] == 'K') or (radar[0] == 'P') or 
       (radar[0] == 'T')) and radar.isupper():
      return True
   else:
      return False

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Creates csv with merger flags based on radar data folders.')
   parser.add_argument('-d', metavar='dateFormat', type=str, nargs='?', default='%d-%m-%y', help='Time format of date folders.')    
   parser.add_argument('-i', metavar='inputFile',  type=str, nargs='?', default='',         help='Input file to limit dates by.')    
   parser.add_argument('-o', metavar='outputFile', type=str, nargs='?', default='',         help='Output file name (default: MergerDomain.csv)')    
   parser.add_argument('inputDir',      type=str, nargs=1, help='Directory where data is located.')
   parser.add_argument('outputDir',     type=str, nargs=1, help='Output directory where the output file will be saved.')
   parser.add_argument('radarFilePath', type=str, nargs=1, help='Path to list of radar info.')
   args = parser.parse_args(argv[1:])
   
   if not path.exists(args.radarFilePath[0]):
      print("***RADAR FILE/PATH DOES NOT EXISTS*** Exiting.....")
      exit()
       
   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
      
   if not path.exists(args.inputDir[0]):
      print("***INPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()

   main(args.inputDir[0], args.radarFilePath[0], args.outputDir[0], inputFile = args.i, outputFile = args.o, dateFormat = args.d)