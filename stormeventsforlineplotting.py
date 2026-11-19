#! /bin/bash

import sys, time, argparse
import pandas as pd
import numpy as np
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


def main(inFile, outputDir, outputFile = ''):
   if outputFile == '':
      outputFile = inFile[inFile.rfind('/')+1:-4] + '_Lines'

   print('This is the output file name: ' + outputFile)

   if 'Dual-pol' in inFile: dualpol = 1
   else: dualpol = 0

   
   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inFile,encoding='ISO-8859-1')
   except OSError as err:
      print('***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......'.format(inFile,err))
      exit()
   
   dfo = pd.DataFrame(np.repeat(dfi.values, 2, axis = 0))

   dfo.columns = dfi.columns

   dfo["LAT"]      = [lat[i % 2] for i, lat in enumerate(zip(dfo["BEGIN_LAT"], dfo["END_LAT"]))]
   dfo["LON"]      = [lon[i % 2] for i, lon in enumerate(zip(dfo["BEGIN_LON"], dfo["END_LON"]))]
   dfo["TIME_UTC"] = [tim[i % 2] for i, tim in enumerate(zip(dfo["BEGIN_DATE_TIME_UTC"], dfo["END_DATE_TIME_UTC"]))]
   
   # Write out dataframe to csv
   dfo.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Reads in filtered storm reports and expands them in time.\
   \n Usage: {} <path_to_storm_reports_csv> <output_directory>')
   parser.add_argument('-o', metavar='outputFile', type=str,  nargs='?', default='',    help='Output file name (default: [inFile]_Expanded.csv)')    
   parser.add_argument('inFile',        type=str, nargs=1,   help='Storm report csv')
   parser.add_argument('outputDir',     type=str, nargs=1,   help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.inFile[0]):
      print("***inFile DOES NOT EXISTS*** Exiting.....")
      exit()

   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
      
   main(args.inFile[0], args.outputDir[0], outputFile = args.o)