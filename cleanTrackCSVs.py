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

def main(indir, subPath):

   files = listdir(indir)
   files.sort()
      
   dateformat  = re.compile("^\d{4}(0[1-9]|1[0-2])(0[1-9]|1[0-9]|2[0-9]|3[0-1])$")
   radarformat = re.compile("^[K|P|T][A-Z]{3}$")
   
   for yyyymmdd in tqdm(files):
      if not dateformat.match(yyyymmdd): continue
      
      for radar in listdir("{}/{}".format(indir, yyyymmdd)):
         if not radarformat.match(radar): continue
         
         for file in listdir("{}/{}/{}/{}".format(indir, yyyymmdd, radar, subPath)):
            if file[-4:] == ".csv":
               # Read in CSV and store as a dataframe
               try:
                  df = pd.read_csv("{}/{}/{}/{}/{}".format(indir, yyyymmdd, radar, subPath, file), encoding='ISO-8859-1')
               except OSError as err:
                  print("***ERROR READING CSV FILE***: {}\n{}\nEXITING......".format(file, err))
                  exit()
            
               df.dropna(inplace = True, thresh=30)

               df = df.drop_duplicates()
      
               df.to_csv(path_or_buf = str("{}/{}/{}/{}/{}".format(indir, yyyymmdd, radar, subPath, file)), index=False)

   return 0

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Combines CSVs in a folder into one and removes duplicate rows.')
   parser.add_argument('inputDir', type=str, nargs=1, help='Input directory where the CSVs to be combined are located')
   parser.add_argument('subPath', type=str,  nargs=1, help='Subfolder path to get CSVs from.') 
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.inputDir[0]):
      print("***INPUT DIRECTORY DOES NOT EXIST*** Exiting.")
      exit()

   main(args.inputDir[0], args.subPath[0])
   