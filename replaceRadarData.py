#############################################################################
#
# Description:     
#
# Example command: python 
#
# Author:    Thea Sandmael - 20250804
# Last edit: Thea Sandmael - 20250804
#
#############################################################################

import argparse, sys
import pandas as pd
from os import makedirs, path 

def main(inFile, inFileRad, outputDir, outputFile = ''):
   if outputFile == '':
      outputFile = inFile[inFile.rfind('/')+1:-4]

   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inFile, encoding = "utf8", low_memory = False, na_values=[-99900, "-99900"])
   except OSError as err:
      print("Error reading CSV: {}\n{}\nExiting.".format(inFile, err))
      exit()

   if "radarTimestamp" not in dfi:
      print("Input file {} does not have radar data. Please specify file with radar data.".format(inFile))
      exit()

   try:
      dfrad = pd.read_csv(inFileRad, encoding = "utf8", low_memory = False, na_values=[-99900, "-99900"])
   except OSError as err:
      print("Error reading CSV: {}\n{}\nExiting.".format(inFileRad, err))
      exit()
   
   if "TCname" in dfrad.columns and "TCname" not in dfi.columns:
      dfrad["hail"] = 0
      dfrad["wind"] = 0
      dfrad["magnitudeType"] = "-99900"
   if "closestTorPointsInTime" in dfi.columns and "closestTorPointsInTime" not in dfrad.columns:
      dfrad["closestTorPointsInTime"]     = "-99900"
      dfrad["tornadoesWithin100kmAnd2hr"] = "-99900"
      dfrad["closestTorPointsInSpace"]    = "-99900"

   if set(dfi.columns) != set(dfrad.columns):
      print("Columns don't match.")
      print("Columns in dfrad but not in dfi:", sorted(set(dfrad.columns) - set(dfi.columns)))
      if set(dfi.columns) - set(dfrad.columns):
         print("Columns in dfi but not in dfrad:", set(dfi.columns) - set(dfrad.columns))
         exit()
   
   dfrad = dfrad[dfi.columns]

   reportIDs = dfrad["stormEventsReportID"].unique()

   dfi = dfi[~dfi["stormEventsReportID"].isin(reportIDs)]

   dfo = pd.concat([dfi, dfrad], ignore_index=True)
   dfo.sort_values(by=["timestamp"], ascending=[1], inplace=True, ignore_index=True)  

   # Write out dataframe to csv
   print("This is the output file name: " + outputFile + ".csv")
   dfo.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir, outputFile)), index = False, na_rep=-99900)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Replace radar data.")
   parser.add_argument("-o", metavar = "outputFile", type = str, nargs = '?',
                       default = '', help = "Output file name (default: [inFile]_nodup.csv)")  
   parser.add_argument("inFile",    type = str, nargs = 1, help = "Path to CSV with reports with old radar data.")
   parser.add_argument("inFileRad", type = str, nargs = 1, help = "Path to CSV with reports with new radar data.")
   parser.add_argument("outDir",    type = str, nargs = 1, help = "Path to output directory.")
   args = parser.parse_args(sys.argv[1:])
   
   if not path.exists(args.inFile[0]):
      print("Input file {} does not exist.\nExiting.".format(args.inFile[0]))
      exit()

   if not path.exists(args.inFileRad[0]):
      print("Input file {} does not exist.\nExiting.".format(args.inFileRad[0]))
      exit()
       
   if not path.exists(args.outDir[0]):
      print("Output directory {} does not exist.".format(args.outDir[0]))
      userInput = input("Do you want to create directory {}? (y/n) ".format(args.outDir[0]))
            
      if (userInput.lower() == 'y') or ("yes" in userInput.lower()):
         print("Creating directory {}".format(args.outDir[0]))
         makedirs(args.outDir[0])
      elif (userInput.lower() == 'n') or ("no" in userInput.lower()):
         print("Not creating directory.\nExiting.")
         exit()
      else:
         print("Cannot interpret input.\nExiting.")
         exit()
       
   main(args.inFile[0], args.inFileRad[0], args.outDir[0], outputFile = args.o)