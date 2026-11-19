#! /bin/bash

import sys, argparse
from os import path, system, listdir
from sys import argv
from tqdm import tqdm

#############################################################################
#
# Runs NTDA on all cases in folder.
#
# Example command: python runNTDA3.py -d True /Users/theasandmael/files
#
# Author:  Thea Sandmael - 20190910
#
#############################################################################


def main(indir):
   dates = listdir(indir)
      
   for date in tqdm(dates):
      radars = listdir("{}/{}".format(indir,date))
      
      for radar in radars:
         if radar[0] != "K" and radar[0] != "P" and radar[0] != "T": continue
         
         netcdfFolder = "{}/{}/{}/netcdf".format(indir, date, radar)
         try:
            print("ntda3 -i {}/combinedIndex.xml -o {}/ntda3 -rad {} --verbose=severe".format(netcdfFolder, netcdfFolder, radar))            
            system("ntda3 -i {}/combinedIndex.xml -o {}/ntda3 -rad {} --verbose=severe".format(netcdfFolder, netcdfFolder, radar))
         except OSError as err:
            print("***ERROR RUNNING NTDA***: {}\n{}\n".format(file,err))
            continue
         try:
            system("python /localdata/code/python/combineCSVs.py {}/{}/{}/netcdf/ntda3/csv {}/{}/{}/netcdf/ntda3".format(indir, date, radar, indir, date, radar))
         except OSError as err:
            print("***ERROR COMBINING CSVS***: {}\n{}\n".format(file,err))
            continue

   return 0

if __name__ == "__main__":    
    parser = argparse.ArgumentParser(description='Runs NTDA on all cases in a data folder arranged like this: <inputDir>/<date>/<radarname>/<netcdf>.')
    parser.add_argument('inputDir', type=str, nargs=1, help='Input directory where the CSVs to be combined are located')
    args = parser.parse_args(argv[1:])
    
    # Check if required input path is valid
    if not path.exists(args.inputDir[0]):
        print("***INPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
        exit()

    main(args.inputDir[0])