#! /bin/bash

import sys, time, argparse, glob
import pandas as pd
from calendar import timegm
from os import path, system, listdir
from sys import argv
from math import sin, cos, sqrt, atan2, radians
from tqdm import tqdm

#############################################################################
#
# Reads in StormEvent files from NCEI from a specified folder and year range and writes
# a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.
# You can set a time threshold to not include severe reports within a certain time of a tornado.
#
# Example command: python createReportFile.py -d True /Users/theasandmael /Users/theasandmael/Documents/nexrad-stations.csv /Users/theasandmael/Downloads/StormEvents 2013
#
# Author:  Thea Sandmael - 20190716
#
#############################################################################


def main(infile, outputDir):
    
    # Read in CSV and store as a dataframe
    try:
        df = pd.read_csv(infile,encoding='ISO-8859-1')
    except OSError as err:
        print("***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......".format(infile,err))
        exit()
        
    for year in df['year'].unique():
        dfyear = df[df['year'] == year]
        
        for month in dfyear['month'].unique():
            outputFile = infile[infile.rfind('/')+1:-4] + '_' + str(year) + "_{:02d}".format(month) + ".csv"
            dfyear[dfyear['month'] == month].to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

    return 0

if __name__ == "__main__":    
    parser = argparse.ArgumentParser(description='Reads in file with reports and creates separate files for each month.')
    parser.add_argument('infile',    type=str, nargs=1, help='Input file to filter')
    parser.add_argument('outputDir', type=str, nargs=1, help='Output directory where the output file will be saved')
    args = parser.parse_args(argv[1:])
    
    # Check if required input paths are valid
    if not path.exists(args.infile[0]):
        print("***INPUT FILE DOES NOT EXIST*** Exiting.....")
        exit()
        
    if not path.exists(args.outputDir[0]):
        print("***OUTPUT DIRECTORY DOES NOT EXIST*** Exiting.....")
        exit()

    main(args.infile[0], args.outputDir[0])