#! /bin/bash

import aiohttp, argparse, asyncio, glob, sys, requests, re, time
import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry.polygon import Polygon
from shapely.geometry import Point
from calendar import timegm
from os import path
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


def main(warningsFolder):
   paths  = sorted(glob.glob(warningsFolder + "/*/*.csv", recursive=True))
   paths = [x for x in paths if "withText_tags_edit.csv" in x]
   print("Reading warning files:")
   warnshps = {p[:p.rfind('.')]: pd.read_csv(p) for p in tqdm(paths)}
   for path, df in tqdm(warnshps.items()):
      duplicates = df[df.duplicated(subset=['geometry', 'WRN_TXT'], keep=False)]
      
      cleaned_rows = pd.DataFrame()
      cols = duplicates.columns.tolist()
      for geometry, group_df in duplicates.groupby('WRN_TXT'):
         overlaps = pd.DataFrame()
         overlaps_found = False
         for i, row in group_df.iterrows():
            overlap_start = row['UNIX_ISS']
            overlap_end = row['UNIX_EXP']
            interval1 = pd.Interval(row['UNIX_ISS'], row['UNIX_EXP'])
            for j, other_row in group_df.iterrows():
               if i == j:
                  continue
               interval2 = pd.Interval(other_row['UNIX_ISS'], other_row['UNIX_EXP']) 
               if (interval1.overlaps(interval2)):
                  overlaps_found = True
                  overlap_start = min(overlap_start, other_row['UNIX_ISS'])
                  overlap_end = max(overlap_end, other_row['UNIX_EXP'])
                  group_df.drop(j, inplace=True)
         if overlaps_found:
            row['UNIX_ISS'] = overlap_start
            row['UNIX_EXP'] = overlap_end
            overlaps = overlaps.append(row, ignore_index=True)
         group_df = group_df.append(overlaps, ignore_index=True)
         cleaned_rows = cleaned_rows.append(group_df, ignore_index=True)
      
      cleaned_rows = cleaned_rows[cols]
      df.drop_duplicates(subset=['geometry', 'WRN_TXT'], keep=False, inplace=True)
      df = df.append(cleaned_rows, ignore_index=True)
      df.sort_values(['UNIX_ISS', 'UNIX_EXP'], ascending=[1, 1], inplace=True, ignore_index=True)

      print("Writing file: {}".format(path))
      #file.to_file("{}_tags.shp".format(path))
      df.to_csv("{}_nodups.csv".format(path), index = False, na_rep=-99900)
      #except:
      #   print("Something went wrong with {}.\nSkipping.".format(path))
      
      df = df[((df["TORNTAG"] != "-99900") | (df["PHENOM"] == "TO")) & (df["DUALPOL"] == 1)]
      df.to_csv("{}_nodups_dualpol_torfiltered.csv".format(path), index = False, na_rep=-99900)
   return 0

def readRadarCSV(radarFile, latName, lonName, radarName):
   try:
      rdf = pd.read_csv(radarFile, encoding = "ISO-8859-1")
   except OSError as err:
      print("Unable to read {}.".format(radarFile,err))
      sys.exit(1)
   if (latName != '') and (latName in rdf):
      lats = rdf[latName]
   elif "lat" in rdf:
      lats = rdf["lat"]
   elif "LAT" in rdf:
      lats = rdf["LAT"]
   elif "latitude" in rdf:
      lats = rdf["latitude"]
   elif "LATITUDE" in rdf:
      lats = rdf["LATITUDE"]
   elif "lats" in rdf:
      lats = rdf["lats"]
   elif "LATS" in rdf:
      lats = rdf["LATS"]
   elif "latitudes" in rdf:
      lats = rdf["latitudes"]
   elif "LATITUDES" in rdf:
      lats = rdf["LATITUDES"]
   else:
      print("Latitude column not found in {}.".format(radarFile))
      sys.exit(1)
   if (lonName != '') and (lonName in rdf):
      lons = rdf[lonName]
   elif "lon" in rdf:
      lons = rdf["lon"]
   elif "LON" in rdf:
      lons = rdf["LON"]
   elif "longitude" in rdf:
      lons = rdf["longitude"]
   elif "LONGITUDE" in rdf:
      lons = rdf["LONGITUDE"]
   elif "lons" in rdf:
      lons = rdf["lons"]
   elif "LATS" in rdf:
      lons = rdf["LATS"]
   elif "longitudes" in rdf:
      lons = rdf["longitudes"]
   elif "LONGITUDES" in rdf:
      lons = rdf["LONGITUDES"]
   else:
      print("Longitude column not found in {}.".format(radarFile))
      sys.exit(1)
   if (radarName != '') and (radarName in rdf):
      rads = rdf[radarName]
   elif "rda_id" in rdf:
      rads = rdf["rda_id"]
   elif "ICAO" in rdf:
      rads = rdf["ICAO"]
   else:
      print("Radar ID column not found in {}.".format(radarFile))
      sys.exit(1)
   try:
      dates = rdf["DUALPOL_DATE"]
   except:
      print("Cannot find DUALPOL_DATE in columns in {}.\nExiting.".format(radarFile))
      exit()
   return lats, lons, rads, dates


if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in filtered storm reports and expands them in time.\
   \n Usage: {} <path_to_storm_reports_csv> <path_to_radar_csv> <output_directory>")
   parser.add_argument("warningsFolder", type=str, nargs=1, help="Folder to warning shapefiles")
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.warningsFolder[0]):
      print("***warningsFolder DOES NOT EXISTS*** Exiting.....")
      exit()
      
   main(args.warningsFolder[0])#, args.outputDir[0])