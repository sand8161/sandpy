import argparse, sys
import numpy  as np
import pandas as pd
from math import atan2, cos, radians, sin, sqrt
from os   import makedirs, path 
from tqdm import tqdm

infile = "/Users/thea.sandmael/2011-2018_TornadoesQCd.csv"

infile = "/Users/thea.sandmael/2011-2018_Tornado_Reports_Dual-Pol_Only_QC_inprogress.csv"

dfqc = pd.read_csv(infile, na_values="-99900")

torid = [id if (utctime==spctime and lat==spclat and lon == spclon)
         for id, spctime, spclat, spclon in zip(dfspc["om"], dfspc["utc_timestamp"], dfspc["slat"], dfspc["slon"])
         for utctime, lat, lon in tqdm(zip(df["begin_timestamp"], df["begin_lat"], df["begin_lon"]))]

torid = []

for utctime, lat, lon in tqdm(zip(df["begin_timestamp"], df["begin_lat"], df["begin_lon"])):
   tid = -99900
   for id, spctime, spclat, spclon in zip(dfspc["om"], dfspc["utc_timestamp"], dfspc["slat"], dfspc["slon"]):
      if utctime == spctime and lat == spclat and lon == spclon:
         tid = id
         break
   torid.append(tid)

conttor = []

for torid, starttime, slat, slon in tqdm(zip(df["tornado_ID"], df["begin_timestamp"], df["begin_lat"], df["begin_lon"])):
   id = torid
   if pd.isnull(torid):
      for bid, endtime, elat, elon in zip(df["tornado_ID"], df["end_timestamp"], df["end_lat"], df["end_lon"]):
         if (starttime == endtime):# and lat == spclat and lon == spclon):
            print("{} dist = {}".format(bid, calculateDist(elat,elon,slat,slon)))
            if calculateDist(elat,elon,slat,slon) < 1:
               id = bid
   conttor.append(id)
            


sum(math.isnan(x) for x in conttor)     


qcdlist2 = []

for det, len1, s1 in tqdm(zip(df["details"],df["tornado_length"],df["source"])):
   qcd = 0
   for des, len2, s2 in zip(dfqc["description"],dfqc["tornado_length"],dfqc["source"]):
      if des == det and len1==len2:
         qcd = 1
         break
   qcdlist2.append(qcd)


conttor = []

df.to_csv(path_or_buf="/Users/thea.sandmael/2011-2018_Tornado_Reports_Dual-Pol_Only_QC_inprogress.csv", index=False, na_rep="-99900")

df["tornado_ID"] = conttor     


stids = []

for oldid, lon1, lat1, t1 in tqdm(zip(df2012["stormID"],df2012["longitude"],df2012["latitude"],df2012["timestamp"])):
   stid = oldid
   for id, lon2, lat2, t2 in zip(dfids["Storm_ID"],dfids["longitude"],dfids["latitude"],dfids["Timestamp"]):
      if lon1==lon2 and lat1==lat2 and t1==t2:
         stid = id
         break
   stids.append(stid)

ids = [x.replace("-","-00") if len(x) == 8 else x.replace("-","-0") if len(x) == 9 else x for x in df["stormID"]]

#############################################################################
#
# Adds nearby radars to CSV.
#
# Example command: python addRadars.py -d True Downloads/201201_pre_tornadic_done.csv
#                  Downloads/nexrad_info.csv /Users/theasandmael/test
#
# Author:  Thea Sandmael - 20200402
#
#############################################################################


def main(inFile, radarFilePath, outputDir, dualPol = False, outputFile = '',
         nearestRadar = False, thresholdKm = 300, latName = '', lonName = '', radarName = ''):
   
   if outputFile == '':
      if nearestRadar:
         outputFile = inFile[inFile.rfind('/')+1:-4] + "_nearestradar"
      else:
         outputFile = inFile[inFile.rfind('/')+1:-4] + "_extraradars"
   
   # Read in CSV and store as a dataframe
   try:
      dfi = pd.read_csv(inFile, encoding = "ISO-8859-1", low_memory = False)
   except OSError as err:
      print("Error reading CSV: {}\n{}\nExiting.".format(inFile, err))
      exit()
   
   lats, lons, radars, dates = readRadarCSV(radarFilePath, latName, lonName, radarName)
   
   try:  
      radarInfo = [list([icao, lat, lon, date])
                   for icao, lat, lon, date in zip(radars, lats, lons, dates)]
   except:
      print("Trying to read columns of {}.\nExiting.".format(radarFilePath))
      exit()

   if dualPol:
      try:
         distdiff = [sorted([[calculateDist(lat, lon, info[1], info[2]), info[0]]
                             if ((calculateDist(lat, lon, info[1], info[2]) <= thresholdKm)
                                and (info[3] <= int(timestamp[0:8])))
                             else [99900, "-99900"] for info in radarInfo])
                     for lat, lon, timestamp
                     in zip(tqdm(dfi[dfi.columns[np.where(dfi.columns.str.contains("lat",  case = False))[0][0]]]),
                            dfi[dfi.columns[np.where(dfi.columns.str.contains("lon",       case = False))[0][0]]],
                            dfi[dfi.columns[np.where(dfi.columns.str.contains("timestamp", case = False))[0][0]]])]   
      except OSError as err:
         print("{}.\nExiting.".format(err))
         exit()
   else:
      try:
         distdiff = [sorted([[calculateDist(lat, lon, info[1], info[2]), info[0]]
                             if (calculateDist(lat, lon, info[1], info[2]) <= thresholdKm)
                             else [99900, "-99900"] for info in radarInfo])
                     for lat, lon in zip(tqdm(dfi[dfi.columns[np.where(dfi.columns.str.contains("lat", case = False))[0][0]]]),
                                         dfi[dfi.columns[np.where(dfi.columns.str.contains("lon", case = False))[0][0]]])]   
      except OSError as err:
         print("{}.\nExiting.".format(err))
         exit()
         
   if nearestRadar:      
      radars = [distdiff[i][0][1] for i in range(len(distdiff))]
      dfi["radar"]   = radars
      dfi["rangeKm"] = [distdiff[i][0][0] for i in range(len(distdiff))]
      ind = [i for i in range(len(radars)) if radars[i] == "-99900"]
      dfi.drop(ind, inplace = True)
   else:               
      radars = [[distdiff[i][j][1] for j in range(len(distdiff[i]))
                 if distdiff[i][j][0] != 99900] for i in range(len(distdiff))]
   
      colName = "extraradars"
   
      try: 
         for radar, origRadar in zip(radars, dfi[dfi.columns[np.where(dfi.columns.str.contains("radar", case = False))[0][0]]]):
            if origRadar in radar:
               radar.remove(origRadar)
      except:
         print("No radar column exists in {}".format(inFile))
   
         outputFile = outputFile.replace("extra", '')
         colName = "radars"
   
      dfi[colName] = ["-99900" if not radars[i] else ' '.join(radars[i]) for i in range(len(radars))]
   
   # Write out dataframe to csv
   print("This is the output file name: " + outputFile + ".csv")
   dfi.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir, outputFile)), index = False)

   return 0

def calculateDist(lat1, lon1, lat2, lon2):
   rlat1 = radians(lat1)
   rlon1 = radians(lon1)
   rlat2 = radians(lat2)
   rlon2 = radians(lon2)
   
   dlon = rlon2 - rlon1
   dlat = rlat2 - rlat1
   
   a = sin(0.5 * dlat)**2 + cos(rlat1) * cos(rlat2) * sin(0.5 * dlon)**2
   c = 2 * atan2(sqrt(a), sqrt(1 - a))
   
   distance = 6373.0 * c
   
   return distance

def readRadarCSV(radarFile, latName, lonName, radarName):
   # Read in CSV and store as a dataframe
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
   parser = argparse.ArgumentParser(description="Adds nearby radars to CSV within a set range.")
   parser.add_argument("-d", metavar = "dualPol", type = bool, nargs = '?', default = False,
                       help = "Filters out radars without dual-pol data availiable.")    
   parser.add_argument("-o", metavar = "outputFile", type = str, nargs = '?',
                       default = '', help = "Output file name (default: [inFile]_extraradars.csv)")    
   parser.add_argument("-n", metavar = "nearestRadar", type = bool, nargs = '?',
                       default = False, help = "Add only the nearest radar.")    
   parser.add_argument("-t", metavar = "thresholdKm", type = int, nargs = '?',
                       default = 300, help = "Threshold in km for radars to include. Default = 300.")        
   parser.add_argument("--lt", metavar = "latName", type = str, nargs = '?',
                       default = '', help = "Specify latitude column name for "
                       "list of radars if the column name is not one of the "
                       "following (all upper or lower case): "
                       "lat, lats, latitude, latitudes.")
   parser.add_argument("--ln", metavar = "lonName", type = str, nargs = '?',
                       default = '', help = "Specify longitude column name for "
                       "list of radars if the column name is not one of the "
                       "following (all upper or lower case): "
                       "lon, lons, longitude, longitudes.")
   parser.add_argument("--rn", metavar = "radarName", type = str, nargs = '?',
                       default = '', help = "Specify radar column name for list "
                       "of radars if the column name is not one of the following: "
                       "rda_id, ICAO.")
   parser.add_argument("inFile",  type = str, nargs = 1, help = "Path to CSV with reports.")
   parser.add_argument("radFile", type = str, nargs = 1, help = "Path to CSV with radars.")
   parser.add_argument("outDir",  type = str, nargs = 1, help = "Path to output directory.")
   args = parser.parse_args(sys.argv[1:])
   
   if not path.exists(args.inFile[0]):
      print("Input file {} does not exist.\nExiting.".format(args.inFile[0]))
      exit()
   
   if not path.exists(args.radFile[0]):
      print("Radar file {} does not exist.\nExiting.".format(args.radFile[0]))
      exit()
       
   if not path.exists(args.outDir[0]):
      print("Output directory {} does not exist.".format(args.outDir[0]))
      userInput = input("Do you want to create directory {}? (y/n) ".format(args.outDir[0]))
            
      if (userInput.lower() == 'y') or ("yes" in userInput.lower()):
         print("Creating directory {}".format(args.outDir[0]))
         makedirs(args.outDir[0])
      elif (userInput.lower() == 'n') or ("no" in userInput.lower()):
         print("Not creating directory.\nExiting.")
         exit()
      else:
         print("Cannot interpret input.\nExiting.")
         exit()
       
   main(args.inFile[0], args.radFile[0], args.outDir[0], dualPol = args.d,
        outputFile = args.o, nearestRadar = args.n, thresholdKm = args.t,
        latName = args.lt, lonName = args.ln, radarName = args.rn)
   