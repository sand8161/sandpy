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


def main(ntdaFile, outputDir, outputFile = ''):
   if outputFile == '':
      outputFile = ntdaFile[ntdaFile.rfind('/')+1:-4] + '_PreTor'

   print('This is the output file name: ' + outputFile)
   
   # Read in CSV and store as a dataframe
   try:
      dfntda = pd.read_csv(ntdaFile,encoding='ISO-8859-1')
   except OSError as err:
      print('***ERROR READING NTDA CSV FILE***: {}\n{}\nEXITING......'.format(ntdaFile,err))
      exit()

   ids = dfntda["ID"].unique()
   ptorarr = dfntda["tornado"].to_list()

   # Loop through the dataframe to download radar data for each DI
   for id in tqdm(ids):      
      # Pull data for the row
      indices = np.where(dfntda["ID"] == id)
      if 1 in dfntda["tornado"][indices[0][:]].to_list():
         for index in indices[0]:
            ptorarr[index] = 1
   
   dfntda["tornado/pretor"] = ptorarr

   print("Final size of data:")
   print(len(dfntda))            
   # Write out dataframe to csv
   dfntda.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Counts pretornadic tracks as tornadic.')
   parser.add_argument('-o', metavar='outputFile', type=str,  nargs='?', default='',    help='Output file name (default: [inFile]_PreTor.csv)')    
   parser.add_argument('ntdaFile', type=str, nargs=1,   help='NTDA csv')
   parser.add_argument('outputDir', type=str, nargs=1,   help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.ntdaFile[0]):
      print("***ntdaFile DOES NOT EXISTS*** Exiting.....")
      exit()    # Check if required input paths are valid

   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
      
   main(args.ntdaFile[0], args.outputDir[0], outputFile = args.o)