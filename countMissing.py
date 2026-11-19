#! /bin/bash

import sys, argparse
import numpy as np
import pandas as pd
from os import path
from sys import argv

#############################################################################
#
# Reads in StormEvent files from NCEI from a specified folder and year range and writes
# a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.
# You can set a time threshold to not include severe reports within a certain time of a tornado.
#
# Example command: python expandReports.py /Users/theasandmael/2011_Severe_Storm_Reports_Dual-pol_Only.csv /Users/theasandmael/Documents/nexrad-stations.csv /Users/theasandmael
#
# Author:  Thea Sandmael - 20190822
#
#############################################################################


def main(inFile, outputDir, outputFile = ''):
    if outputFile == '':
        outputFile = inFile[inFile.rfind('/')+1:-4] + '_countmiss'

    print('This is the output file name: ' + outputFile)
    
    # Read in CSV and store as a dataframe
    try:
        dfi = pd.read_csv(inFile,encoding='ISO-8859-1',low_memory=False)
    except OSError as err:
        print('***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......'.format(inFile,err))
        exit()

    print('Total number of lines:')
    print(len(dfi))
        
    df = dfi.loc[:, "AzShear_max":"Zdr_MedianFiltered_ratio_gates_below_training_mean_min"]
    
    dfi["count_missing"] = df.isin({-99900}).sum(1)
      
    # Write out dataframe to csv
    dfi.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

    return 0

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Reads in filtered storm reports and adds season.')
    parser.add_argument('-o', metavar='outputFile', type=str,  nargs='?', default='',    help='Output file name (default: [inFile]_region.csv)')    
    parser.add_argument('inFile',        type=str, nargs=1,   help='Storm report csv')
    parser.add_argument('outputDir',     type=str, nargs=1,   help='Output directory where the output file will be saved')
    args = parser.parse_args(argv[1:])
    
    # Check if required input paths are valid
    if not path.exists(args.inFile[0]):
        print("***inFile DOES NOT EXISTS*** Exiting.....")
        exit()

    if not path.exists(args.outputDir[0]):
        print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
        exit()
        
    main(args.inFile[0], args.outputDir[0], outputFile = args.o)