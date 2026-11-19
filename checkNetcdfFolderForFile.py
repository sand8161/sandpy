import argparse, re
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

def main(indir, var):
   dates = listdir(indir)
   dates.sort()
   
   dateformat  = re.compile("^\d{4}(0[1-9]|1[0-2])(0[1-9]|1[0-9]|2[0-9]|3[0-1])$")
   radarformat = re.compile("^[K|P|T][A-Z]{3}$")
   
   for yyyymmdd in tqdm(dates):
      if not dateformat.match(yyyymmdd): continue
      
      for radar in listdir("{}/{}".format(indir, yyyymmdd)):
         if not radarformat.match(radar): continue
         
         if not path.exists("{}/{}/{}/netcdf/{}".format(indir, yyyymmdd, radar, var)):
            print("{}/{}/{}/netcdf/{}".format(indir, yyyymmdd, radar, var), flush = True)

   return 0

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Looks for file/folder in netcdf directories.')
   parser.add_argument('inputDir',  type=str, nargs=1, help='Input directory where the CSVs to be combined are located.')
   parser.add_argument('varToFind',  type=str, nargs=1, help='Search variable.')
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.inputDir[0]):
      print("Input directory does not exist. Exiting.")
      exit()

   main(args.inputDir[0], args.varToFind[0])
   