import argparse
import pandas as pd
from os import path, system, listdir
from sys import argv
from tqdm import tqdm

#############################################################################
#
# Reads in StormEvent files from NCEI from a specified folder and year range and writes
# a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.
# You can set a time threshold to not include severe reports within a certain time of a tornado.
#
# Example command: python combineCSVs.py /Users/theasandmael/files /Users/theasandmael/folder 
#
# Author:  Thea Sandmael - 20190509
#
#############################################################################

def main(indir, outdir, separator=':', dateColumns = ["Current Time of Detection", "First Time of Detection"]):
   # Make sure output directory exists
   if not path.exists(outdir):
      print("Creating directory {}".format(outdir))
      system("mkdir -p {}".format(outdir))

   files = listdir(indir)
   files.sort()
   files = [file for file in files if "AWIPS.csv" in file]
      
   print("Reading files:")
   dfs = [pd.read_csv("{}/{}".format(indir, file), sep=separator)
             for file in tqdm(files) if file[-4:] == ".csv"]

   print("Writing files:")
   for df, file in zip(tqdm(dfs), files):
      for column in dateColumns:
         temp = [str(x).zfill(6) if not pd.isna(x) else '' for x in df[column]]
         df[column] = temp
      df.to_csv(path_or_buf = str('{}/{}2.csv'.format(outdir, file[:-4])), index = False, sep = separator)

   return 0

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Adds zero padding to date columns to all CSVs in a folder.')
   parser.add_argument('inputDir',  type=str, nargs=1, help='Input directory where the CSVs  are located')
   parser.add_argument('outputDir', type=str, nargs=1, help='Output directory where the output file will be saved')
   parser.add_argument('-d', metavar='dateColumns', type=str, nargs='+', default=["Current Time of Detection", "First Time of Detection"], help='Array with date column names.') 
   parser.add_argument('-s', metavar='separator',   type=str, nargs='?', default=':', help='CSV delimiter.') 
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.inputDir[0]):
      print("Input directory does not exist. Exiting.")
      exit()

   main(args.inputDir[0], args.outputDir[0], separator = args.s, dateColumns = args.d)
   