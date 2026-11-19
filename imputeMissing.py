#!/anaconda3/bin/python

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


def main(inFile, imputeFile, outputDir, outputFile = ''):
   if outputFile == '':
      outputFile = inFile[inFile.rfind('/')+1:-4] + '_imputed'

   print('This is the output file name: ' + outputFile)
   
   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inFile,encoding='ISO-8859-1')
   except OSError as err:
      print('***ERROR READING STORM REPORT CSV FILE***: {}\n{}\nEXITING......'.format(inFile,err))
      exit()
   
   # Read in CSV and store as a dataframe
   try:
      dfimpute = pd.read_csv(imputeFile,encoding='ISO-8859-1')
   except OSError as err:
      print("***ERROR READING IMPUTATION CSV FILE***: {}\n{}\nEXITING......".format(imputeFile,err))
      exit()

   for name in tqdm(dfimpute.columns):
      if name in dfi.columns:
         print("name = {}, val = {}".format(name,dfimpute[name][0]))
         dfi[name].replace(to_replace=-99900,value=dfimpute[name][0],inplace=True)

   # Write out dataframe to csv
   dfi.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Imputes -99900 with means from training set.')
   parser.add_argument('-o', metavar='outputFile', type=str,  nargs='?', default='',    help='Output file name (default: [inFile]_imputed.csv)')    
   parser.add_argument('inFile', type=str, nargs=1,   help='Storm report csv')
   parser.add_argument('imputationFile',  type=str, nargs=1,   help='Imputation values csv')
   parser.add_argument('outputDir', type=str, nargs=1,   help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.inFile[0]):
      print("***inFile DOES NOT EXISTS*** Exiting.....")
      exit()    # Check if required input paths are valid
   if not path.exists(args.imputationFile[0]):
      print("***imputationFile DOES NOT EXISTS*** Exiting.....")
      exit()

   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
      
   main(args.inFile[0], args.imputationFile[0], args.outputDir[0], outputFile = args.o)