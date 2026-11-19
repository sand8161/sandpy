#! /bin/bash

import argparse, shapefile, sys
import pandas as pd
from os import path
from shapely.geometry import shape, Point
from sys import argv
from tqdm import tqdm

#############################################################################
#
# Reads in StormEvent files from NCEI from a specified folder and year range and writes
# a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.
# You can set a time threshold to not include severe reports within a certain time of a tornado.
#
# Example command: python expandReports.py /Users/theasandmael/2011_Severe_Storm_Reports_Dual-pol_Only.csv /Users/theasandmael/Documents/nexrad-stations.csv /Users/theasandmael
#
# Author:  Thea Sandmael - 20190514
#
#############################################################################


def main(inFile, radarFilePath, outputDir, outputFile = ''):
   if outputFile == '':
       outputFile = inFile[inFile.rfind('/')+1:-4] + '_region_season_seasonalpeak'

   print('This is the output file name: ' + outputFile)
   
   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inFile,encoding='ISO-8859-1',low_memory=False)
   except OSError as err:
      print('***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......'.format(inFile,err))
      exit()
   
   print("Reading radar info:")

   
   # Read in CSV and store as a dataframe
   try:
      dfr = pd.read_csv(radarFilePath,encoding='ISO-8859-1')
   except OSError as err:
      print("***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......".format(radarFilePath,err))
      exit()
      
   radarInfo = [list([x, y]) for x, y in zip(tqdm(dfr['ICAO']), dfr['REGION'])]

   print("Calculating new columns:")

   mamshape = shapefile.Reader("Documents/ShapeFiles/MAM.shp")
   jjashape = shapefile.Reader("Documents/ShapeFiles/JJA.shp")
   sonshape = shapefile.Reader("Documents/ShapeFiles/SON.shp")
   djfshape = shapefile.Reader("Documents/ShapeFiles/DJF.shp")
   poly = {"MAM" : shape(mamshape.shapeRecords()[0].shape.__geo_interface__), "JJA" : shape(jjashape.shapeRecords()[0].shape.__geo_interface__),
           "SON" : shape(sonshape.shapeRecords()[0].shape.__geo_interface__), "DJF" : shape(djfshape.shapeRecords()[0].shape.__geo_interface__)}

   dfi.insert(10, 'severe_type', ["tornado" if tornado else "hail" if hail else "wind" for tornado, hail in zip(dfi['tornado'],dfi['hail'])])
   dfi.insert(11, 'type',  ["Non-Severe"               if (type == "None")
                            else "Tornado"             if (type == "Tornado" and mag == "U") 
                            else "Tornado"             if (type == "Tornado" and float(mag) < 2) 
                            else "Significant Tornado" if (type == "Tornado" and float(mag) > 1)
                            else "Severe Non-Tornadic" if ((type == "Hail" and float(mag) < 2) or (type == "Wind" and float(mag) < 65))
                            else "Significant Severe Non-Tornadic"
                            for type, mag in zip(dfi["severe_type"], dfi["magnitude"])])
   dfi.insert(16, "season", ['MAM' if month in range(3,6) else 'JJA' if month in range(6,9) else 'SON' if month in range(9,12) else 'DJF' for month in tqdm(dfi['month'])])
   dfi.insert(17, "region", [item[1] for radar in tqdm(dfi['radar']) for item in radarInfo if radar in item[0]])
   dfi["in_peak_area?"]   = ["Yes" if Point(lon, lat).within(poly[season]) else "No" for lat, lon, season in zip(tqdm(dfi['lat']),dfi['lon'],dfi['season'])]
   dfi["in_peak_season?"] = ["Yes" if month in range(3,10) else "No" for month in tqdm(dfi["month"])]
   dfi["in_peak_area_and_season?"] = ["Yes" if (area == "Yes" and season == "Yes") else "No" for area, season in zip(tqdm(dfi["in_peak_area?"]),dfi["in_peak_season?"])]
   dfi["peak_status"]     = ["Peak Area = 1, Peak Season = 1" if (area == "Yes" and season == "Yes") else "Peak Area = 1, Peak Season = 0" if (area == "Yes" and season == "No") else "Peak Area = 0, Peak Season = 1" if (area == "No" and season == "Yes") else "Peak Area = 0, Peak Season = 0" for area, season in zip(tqdm(dfi["in_peak_area?"]),dfi["in_peak_season?"])]

   print("Done calculating. Creating csv...")

   # Write out dataframe to csv
   dfi.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Reads in filtered storm reports and adds climate region.')
   parser.add_argument('-o', metavar='outputFile', type=str,  nargs='?', default='',    help='Output file name (default: [inFile]_region.csv)')    
   parser.add_argument('inFile',        type=str, nargs=1,   help='Storm report csv')
   parser.add_argument('radarFilePath', type=str, nargs=1,   help='List of NEXRAD radars csv')
   parser.add_argument('outputDir',     type=str, nargs=1,   help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.inFile[0]):
      print("***inFile DOES NOT EXISTS*** Exiting.....")
      exit()

   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
      
   main(args.inFile[0], args.radarFilePath[0], args.outputDir[0], outputFile = args.o)