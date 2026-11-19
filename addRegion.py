#! /bin/bash

import sys, argparse
import pandas as pd
import geopandas as gpd
from calendar import timegm
from os import path
from sys import argv
from tqdm import tqdm
from shapely.geometry import shape, Point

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


def main(inFile, radarFilePath, outputDir, outputFile = '',
         cofile = "/Users/thea.sandmael/telework_code/python/shapefiles_for_locations/cb_2018_us_county_5m/cb_2018_us_county_5m.shp",
         cwafile = "/Users/thea.sandmael/telework_code/python/shapefiles_for_locations/w_10nv20/w_10nv20.shp",
         mzfile = "/Users/thea.sandmael/telework_code/python/shapefiles_for_locations/mz30mr21/mz30mr21.shp",
         stfile = "/Users/thea.sandmael/telework_code/python/shapefiles_for_locations/cb_2018_us_state_500k/cb_2018_us_state_500k.shp"):
   if outputFile == '':
       outputFile = inFile[inFile.rfind('/')+1:-4] + '_region'

   print('This is the output file name: ' + outputFile)
   
   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inFile,encoding='ISO-8859-1',low_memory=False, index_col=False)
   except OSError as err:
      print('***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......'.format(inFile,err))
      exit()
   
   climateRegion = {"Alabama" : "Southeast", "Alaska" : "Alaska", "Arizona" : "Southwest",
                    "Arkansas" : "South", "California" : "West", "Colorado" : "Southwest",
                    "Connecticut" : "Northeast", "Delaware" : "Northeast",
                    "District of Columbia" : "Northeast", "Florida" : "Southeast",
                    "Georgia" : "Southeast", "Guam" : "Guam", "Hawaii" : "Hawaii",
                    "Idaho" : "Northwest", "Illinois" : "Central", "Indiana" : "Central",
                    "Iowa" : "East North Central", "Kansas" : "South", "Kentucky" : "Central",
                    "Louisiana" : "South", "Maine" : "Northeast", "Maryland" : "Northeast",
                    "Massachusetts" : "Northeast", "Michigan" : "East North Central",
                    "Minnesota" : "East North Central", "Mississippi" : "South",
                    "Missouri" : "Central", "Montana" : "West North Central",
                    "Nebraska" : "West North Central", "Nevada" : "West",
                    "New Hampshire" : "Northeast", "New Jersey" : "Northeast",
                    "New Mexico" : "Southwest", "New York" : "Northeast",
                    "North Carolina" : "Southeast", "North Dakota" : "West North Central",
                    "Ohio" : "Central", "Oklahoma" : "South", "Oregon" : "Northwest",
                    "Pennsylvania" : "Northeast", "Puerto Rico" : "Puerto Rico",
                    "Rhode Island" : "Northeast", "South Carolina" : "Southeast",
                    "South Dakota" : "West North Central", "Tennessee" : "Central",
                    "Texas" : "South", "Utah" : "Southwest", "Vermont" : "Northeast",
                    "Virginia" : "Southeast", "Washington" : "Northwest",
                    "West Virginia" : "Central", "Wisconsin" : "East North Central",
                    "Wyoming" : "West North Central"}
   
   print('Total number of lines:')
   print(len(dfi))

   cwash = gpd.read_file(cwafile)
   stsh = gpd.read_file(stfile)
   cosh = gpd.read_file(cofile)
   mzsh = gpd.read_file(mzfile)
   
   points = [Point(lon, lat)) for lon, lat in zip(dfi["longitude"], dfi["latitude"])]
   cwapolys = cwash["geometry"]
   stpolys = stsh["geometry"]
   copolys = cosh["geometry"]
   mzpolys = mzsh["geometry"]
   
   states = []
   counties = []
   cwas = []
   nwsregions = []
   
   print("Calculating location information:")
   for p in tqdm(points):
      for i in stpolys.index:
         if stpolys[i].contains(p):
            statestemp = stsh["NAME"][i]
            for j in cosh[cosh["STATEFP"] == stsh["STATEFP"][i]].index:
               if copolys[j].contains(p):
                  countiestemp = cosh["NAME"][j]
                  break
               if j == copolys.index.stop-1:
                  countiestemp = "County not found"
            break
         if i == stpolys.index.stop-1:
            for j in mzpolys.index:
               if mzpolys[j].contains(p):
                  statestemp = "Body of water"
                  countiestemp = mzsh["NAME"][j]
                  cwatemp = mzsh["WFO"][j]
                  regi = cwash[cwash["CWA"] == mzsh["WFO"][j]].index
                  nwsregionstemp = cwash["Region"][regi[0]]
                  break
               if j == mzpolys.index.stop-1:
                  statestemp = -99900
                  countiestemp = -99900
                  cwatemp = -99900
                  nwsregionstemp = -99900
      for c in cwapolys.index:
         if cwapolys[c].contains(p):
            cwatemp = cwash["CWA"][c]
            nwsregionstemp = cwash["Region"][c]
            break
      states.append(statestemp)
      counties.append(countiestemp)
      cwas.append(cwatemp)
      nwsregions.append(nwsregionstemp)
   
   dfi["CWA"] = cwas
   dfi["NWSregion"]  = nwsregions
   dfi["county"]  = counties
   dfi["state"]  = states

 
   dfi["climateRegion"]      = [climateRegion[c] if c != -99900 else -99900 for c in dfi["state"]]
              
   # Write out dataframe to csv
   dfi.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), index=False)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Reads in filtered storm reports and adds climate region.')
   parser.add_argument('-o', metavar='outputFile', type=str,  nargs='?', default='',    help='Output file name (default: [inFile]_region.csv)')
   parser.add_argument("-co", metavar="cofile",      type=str, nargs="?", default="/Users/thea.sandmael/telework_code/python/shapefiles_for_locations/cb_2018_us_county_5m/cb_2018_us_county_5m.shp", help="County shapefile name.")    
   parser.add_argument("-cw", metavar="cwafile",     type=str, nargs="?", default="/Users/thea.sandmael/telework_code/python/shapefiles_for_locations/w_10nv20/w_10nv20.shp", help="CWA shapefile name.")    
   parser.add_argument("-mz", metavar="mzfile",      type=str, nargs="?", default="/Users/thea.sandmael/telework_code/python/shapefiles_for_locations/mz30mr21/mz30mr21.shp", help="Marine zone shapefile name.")    
   parser.add_argument("-st", metavar="stfile",      type=str, nargs="?", default="/Users/thea.sandmael/telework_code/python/shapefiles_for_locations/cb_2018_us_state_500k/cb_2018_us_state_500k.shp", help="State shapefile name.")       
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
      
   main(args.inFile[0], args.radarFilePath[0], args.outputDir[0], outputFile = args.o,
        cofile = args.co, cwafile = args.cw, mzfile = args.mz, stfile = args.st)