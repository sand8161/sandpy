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
    jjashape = shapefile.Reader("Documents/ShapeFiles/JJA.shp")
    sonshape = shapefile.Reader("Documents/ShapeFiles/SON.shp")
    djfshape = shapefile.Reader("Documents/ShapeFiles/DJF.shp")
    poly = {"MAM" : shape(mamshape.shapeRecords()[0].shape.__geo_interface__), "JJA" : shape(jjashape.shapeRecords()[0].shape.__geo_interface__),
            "SON" : shape(sonshape.shapeRecords()[0].shape.__geo_interface__), "DJF" : shape(djfshape.shapeRecords()[0].shape.__geo_interface__)}
    
    # Loop through the dataframe to download radar data for each DI
    #for lat, lon, month, season in tqdm(zip(dfi['lat'],dfi['lon'],dfi['month'],dfi['season'])):                
    #    point = Point(lon, lat)
    #    if point.within(poly[season]): peakarea.append("Yes")
    #    else: peakarea.append("No")
    #    
    #    if month in range(3,10):
    #       peak.append("Yes")
    #       if point.within(poly[season]): peakstatus.append('Peak Area = 1, Peak Season = 1')
    #       else: peakstatus.append('Peak Area = 0, Peak Season = 1')
    #    else:
    #       peak.append("No")
    #       if point.within(poly[season]): peakstatus.append('Peak Area = 1, Peak Season = 0')
    #       else: peakstatus.append('Peak Area = 0, Peak Season = 0')    
    #    
    #    if point.within(poly[season]) and month in range(3,10): peak_peakarea.append("Yes")
    #    else: peak_peakarea.append("No")
        
    dfi["in_peak_area?"]   = ["Yes" if Point(lon, lat).within(poly[season]) else "No" for lat, lon, season in tqdm(zip(dfi['lat'],dfi['lon'],dfi['season']))]
    dfi["in_peak_season?"] = ["Yes" if month in range(3,10) else "No" for month in tqdm(dfi["month"])]
    dfi["in_peak_area_and_season?"] = ["Yes" if (area == "Yes" and season == "Yes") else "No" for area, season in tqdm(zip(dfi["in_peak_area?"],dfi["in_peak_season?"]))]
    dfi["peak_status"]     = ["Peak Area = 1, Peak Season = 1" if (area == "Yes" and season == "Yes") else "Peak Area = 1, Peak Season = 0" if (area == "Yes" and season == "No") else "Peak Area = 0, Peak Season = 1" if (area == "No" and season == "Yes") else "Peak Area = 0, Peak Season = 0" for area, season in tqdm(zip(dfi["in_peak_area?"],dfi["in_peak_season?"]))]
               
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