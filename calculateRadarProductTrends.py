#! /bin/bash

import sys, argparse
import numpy as np
import pandas as pd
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


def main(infile, outputDir, outputFile = '', window = 3):
   if outputFile == '':
      outputFile = infile[infile.rfind('/')+1:-4] + '_trends'

   print('This is the output file name: ' + outputFile)
   
   # Read in CSV and store as a dataframe
   try:
      df = pd.read_csv(infile,encoding='ISO-8859-1')
   except OSError as err:
      print('***ERROR READING CSV FILE***: {}\n{}\nEXITING......'.format(entryFile,err))
      exit()

   vars = ["AzShear", "DivShear", "PhiDP", "Reflectivity", "RhoHV", "SpectrumWidth", "Velocity", "Zdr"]

   products = [col for col in df.columns for var in vars if col.startswith(var)]

   print("Calculating trends:")
   for prod in tqdm(products):      
      prodname = prod + "_trend"
      df[prodname] = (df[prod].diff()/df["unixTime"].diff())*60.0
      mask = df.tornadoID != df.tornadoID.shift(1)
      df[prodname][mask] = -99900
      df[df["tornadoID"] == -99900][prodname] = -99900
   
   df = df.replace(-99900,np.NaN)
      
   print("Calculating rolling mean of trends:")
   for prod in tqdm(products):      
      prodname = prod + "_trend"
      meanname = prodname + "_rollingmean" + str(window)
      df[meanname] = df.groupby("tornadoID")[prodname].rolling(window, min_periods=1).mean().reset_index().set_index("level_1").sort_index()[prodname]
      df[df["tornadoID"] == -99900][meanname] = -99900
   
   df = df.replace(np.NaN, -99900)
   print("Final size of data:")
   print(len(df))            
   # Write out dataframe to csv
   df.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Links pretor locations to data points.')
   parser.add_argument('-o', metavar='outputFile', type=str, nargs='?', default='',  help='Output file name (default: [inFile]_trends.csv)')    
   parser.add_argument('-w', metavar='window',     type=int, nargs='?', default = 3, help='Rolling mean window')
   parser.add_argument('infile',    type=str, nargs=1, help='Input csv')
   parser.add_argument('outputDir', type=str, nargs=1, help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.infile[0]):
      print("***entryFile DOES NOT EXISTS*** Exiting.....")
      exit()    # Check if required input paths are valid

   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
      
   main(args.infile[0], args.outputDir[0], outputFile = args.o, window = args.w)