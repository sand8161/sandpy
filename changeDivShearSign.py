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

def main(indir):

   files = listdir(indir)
   files.sort()
   
   for case in tqdm(files):      
      for file in listdir("{}/{}/NTDA".format(indir, case)):
         if file[-4:] == ".csv":
            # Read in CSV and store as a dataframe
            try:
               df = pd.read_csv("{}/{}/NTDA/{}".format(indir, case, file), sep=":", encoding='ISO-8859-1')
            except OSError as err:
               print("***ERROR READING CSV FILE***: {}\n{}\nEXITING......".format(file, err))
               exit()
         
            df["DivShear Min"].replace(regex=True,to_replace="\+$",value="plustoreplace", inplace=True)
            df["DivShear Min"].replace(regex=True,to_replace="-$",value="minustoreplace", inplace=True)
            df["DivShear Min"].replace(regex=True,to_replace="minustoreplace",value="+", inplace=True)
            df["DivShear Min"].replace(regex=True,to_replace="plustoreplace",value="-", inplace=True)
      
            df.to_csv(path_or_buf = str("{}/{}/NTDA/{}".format(indir, case, file)), index=False)

   return 0

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Combines CSVs in a folder into one and removes duplicate rows.')
   parser.add_argument('inputDir', type=str, nargs=1, help='Input directory where the CSVs to be combined are located')
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.inputDir[0]):
      print("***INPUT DIRECTORY DOES NOT EXIST*** Exiting.")
      exit()

   main(args.inputDir[0])
   