#############################################################################
#
# Reads in StormEvent files from NCEI from a specified folder and year range and writes
# a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.
# You can set a time threshold to not include severe reports within a certain time of a tornado.
#
# Example command: python expandReports.py /Users/theasandmael/2011_Severe_Storm_Reports_Dual-pol_Only.csv /Users/theasandmael/Documents/nexrad-stations.csv /Users/theasandmael
#
# Author:    Thea Sandmael - 20190514
# Last edit: Thea Sandmael - 20250626
#
#############################################################################

import argparse
import pandas as pd
from os import makedirs, path
from sys import argv
from tqdm import tqdm

def main(inFile, imputeFile, outputDir, outputFile = ''):
   if outputFile == '':
      outputFile = inFile[inFile.rfind('/')+1:-4]
      outputFile = outputFile.replace("_imputed",'')

   print("This is the output file name: " + outputFile)
   
   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inFile,encoding="ISO-8859-1")
   except OSError as err:
      print("Error reading file {}:\n{}\nExiting.".format(inFile, err))
      exit()
   # Read in CSV and store as a dataframe
   try:
      dfimpute = pd.read_csv(imputeFile,encoding="ISO-8859-1")
   except OSError as err:
      print("Error reading file {}:\n{}\nExiting.".format(imputeFile, err))
      exit()

   for name in tqdm(dfimpute.columns):
      if name in dfi.columns:
         print("name = {}, val = {}".format(name,dfimpute[name][0]))
         dfi[name].replace(to_replace=dfimpute[name][0],value=-99900,inplace=True)

   # Write out dataframe to csv
   dfi.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir,outputFile)), index=False)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Puts back -99900 where means were imputed before.")
   parser.add_argument("-o", metavar="outputFile", type=str,  nargs='?', default='', help="Output file name (default: [inFile][-_imputed].csv)")    
   parser.add_argument("inFile",         type=str, nargs=1, help="Storm report csv")
   parser.add_argument("imputationFile", type=str, nargs=1, help="Imputation values csv")
   parser.add_argument("outputDir",      type=str, nargs=1, help="Output directory where the output file will be saved")
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.inFile[0]):
      print("Input file {} does not exist.\nExiting.".format(args.inFile[0]))
      exit()
   
   if not path.exists(args.imputationFile[0]):
      print("Imputation file {} does not exist.\nExiting.".format(args.imputationFile[0]))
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
      
   main(args.inFile[0], args.imputationFile[0], args.outputDir[0], outputFile = args.o)