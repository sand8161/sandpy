#! /bin/bash

import sys, argparse
import shapefile
import pandas as pd
from calendar import timegm
from os import path
from sys import argv
from tqdm import tqdm
from shapely.geometry import shape, Point, Polygon, MultiPolygon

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
        outputFile = inFile[inFile.rfind('/')+1:-4] + '_seasonalpeak'

    print('This is the output file name: ' + outputFile)
    
    # Read in CSV and store as a dataframe
    try:
        dfi = pd.read_csv(inFile,encoding='ISO-8859-1',low_memory=False)
    except OSError as err:
        print('***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......'.format(inFile,err))
        exit()

    print('Total number of lines:')
    print(len(dfi))

    peak = []
    peakarea = []
    peakstatus = []
    peak_peakarea = []
    mamshape = shapefile.Reader("Documents/ShapeFiles/MAM.shp")
    mampoly  = shape(mamshape.shapeRecords()[0].shape.__geo_interface__)
    jjashape = shapefile.Reader("Documents/ShapeFiles/JJA.shp")
    jjapoly  = shape(jjashape.shapeRecords()[0].shape.__geo_interface__)
    sonshape = shapefile.Reader("Documents/ShapeFiles/SON.shp")
    sonpoly  = shape(sonshape.shapeRecords()[0].shape.__geo_interface__)
    djfshape = shapefile.Reader("Documents/ShapeFiles/DJF.shp")
    djfpoly  = shape(djfshape.shapeRecords()[0].shape.__geo_interface__)
    
    # Loop through the dataframe to download radar data for each DI
    for row in tqdm(dfi.itertuples(index=True, name='Pandas')):      
        month = getattr(row, 'month')
        season = getattr(row, 'season')
        
        if season == "MAM":   poly = mampoly
        elif season == "JJA": poly = jjapoly
        elif season == "SON": poly = sonpoly
        elif season == "DJF": poly = djfpoly
        
        point = Point(getattr(row, 'lon'), getattr(row, 'lat'))
        if point.within(poly): peakarea.append("Yes")
        else: peakarea.append("No")
        
        if month in range(3,10):
           peak.append("Yes")
           if point.within(poly): peakstatus.append('Peak Area = 1, Peak Season = 1')
           else: peakstatus.append('Peak Area = 0, Peak Season = 1')
        else:
           peak.append("No")
           if point.within(poly): peakstatus.append('Peak Area = 1, Peak Season = 0')
           else: peakstatus.append('Peak Area = 0, Peak Season = 0')    
        
        if point.within(poly) and month in range(3,10): peak_peakarea.append("Yes")
        else: peak_peakarea.append("No")
        
    dfi["in_peak_season?"] = peak
    dfi["in_peak_area?"]   = peakarea
    dfi["peak_status"]     = peakstatus
    dfi["in_peak_season_and_area?"] = peak_peakarea
               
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