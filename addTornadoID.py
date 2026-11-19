#############################################################################
#
# Description: 
#
# Example command: python addTornadoID.py -h
#
# Author:    Thea Sandmael - 20190514
# Last edit: Thea Sandmael - 20250206
#
#############################################################################

import argparse, re, time
import pandas as pd
import numpy as np
from calendar import timegm
from os import listdir, path
from math import sin, cos, sqrt, atan2, radians
from sys import argv
from tqdm import tqdm

def main(inDirInFile, outputDir, outputFile = '', tornadoFile = ''):
   
   if tornadoFile:
      try:
         dftor = pd.read_csv(tornadoFile, encoding="ISO-8859-1")
      except OSError as err:
         print("***ERROR READING TORNADO CSV FILE***: {}\n{}\nEXITING......".format(tornadoFile, err))
         exit()
   
   if path.isdir(inDirInFile):
      if outputFile == '':
         outputFile = inDirInFile[inDirInFile.rfind('/')+1:-9] + "_pretornadic_IDs"
   
      files = listdir(inDirInFile)
      
      if ".DS_Store" in files: files.remove(".DS_Store")
      
      files.sort()
   
      df = pd.DataFrame()
   
      dfs = [pd.read_csv("{}/{}".format(inDirInFile, file), encoding='utf8')
          for file in files if file[-4:] == ".csv"]
      
      for dfc in dfs:
         dfc.dropna(axis = 0, how = 'all', inplace = True)
         dfc.rename(columns=lambda x: re.sub(r'.*lat.*', 'latitude', x, flags=re.IGNORECASE), inplace = True)
         dfc.rename(columns=lambda x: re.sub(r'.*lon.*', 'longitude', x, flags=re.IGNORECASE), inplace = True)
         dfc.rename(columns=lambda x: re.sub(r'.*time.*', 'timestamp', x, flags=re.IGNORECASE), inplace = True)
         dfc.rename(columns=lambda x: re.sub(r'.*type.*', 'stormType', x, flags=re.IGNORECASE), inplace = True)
         dfc.rename(columns=lambda x: re.sub(r'.*mode.*', 'stormType', x, flags=re.IGNORECASE), inplace = True)
         dfc.rename(columns=lambda x: re.sub(r'.*pre.*', 'minPreTornado', x, flags=re.IGNORECASE), inplace = True)
         dfc.rename(columns=lambda x: re.sub(r'.*until.*', 'minPreTornado', x, flags=re.IGNORECASE), inplace = True)
         dfc.rename(columns=lambda x: re.sub(r'.*post.*', 'minPostTornado', x, flags=re.IGNORECASE), inplace = True)
         dfc.rename(columns=lambda x: re.sub(r'.*storm.*ID.*', 'stormID', x, flags=re.IGNORECASE), inplace = True)
         dfc.rename(columns=lambda x: re.sub(r'.*produce.*', 'previousTornado', x, flags=re.IGNORECASE), inplace = True)
         if "radar" in dfc.columns:
            dfc.drop(labels=["radar","rangeKm"],axis=1,inplace=True)
         if "stormID" not in dfc.columns:
            dfc["stormID"] = [np.nan for x in dfc["timestamp"]]
         else:   
            tim = dfc["timestamp"].max()[:6]
            ids = ["{}-{}".format(tim, str(id).zfill(3)) if len(str(id)) != 10 else id for id in dfc["stormID"]]
            dfc["stormID"] = ids
      
      df = pd.concat(dfs, ignore_index=True)
      #df.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir,outputFile[:-4])), index=False)
   else:
      try:
         df = pd.read_csv(inDirInFile, encoding="ISO-8859-1", na_values=[-99900,"-99900"])
      except OSError as err:
         print("***ERROR READING PRE-TORNADIC CSV FILE***: {}\n{}\nEXITING......".format(tornadoFile, err))
         exit()
         
      df.dropna(axis = 0, how = 'all', inplace = True)
         
      if outputFile == '':
         outputFile = inDirInFile[inDirInFile.rfind('/')+1:inDirInFile.rfind('.')] + "_IDs"

   df["minPreTornado"]  = [minPreTornado if np.isnan(minPreTornado) else int(minPreTornado) for minPreTornado in df["minPreTornado"]]
   df["minPostTornado"] = [minPostTornado if np.isnan(minPostTornado) else int(minPostTornado) for minPostTornado in df["minPostTornado"]]
   df["unixTime"]       = [timegm(time.strptime(t, "%Y%m%d-%H%M")) for t in df["timestamp"]]
   df["year"]      = [t[:4] for t in df["timestamp"]]
   df["month"]     = [t[4:6] for t in df["timestamp"]]
   df["day"]       = [t[6:8] for t in df["timestamp"]]
   df["time"]      = [t[-4:] for t in df["timestamp"]]
    
   #df.sort_values(['stormID', 'timestamp'], ascending=[1, 1], inplace=True, ignore_index=True)
   
   torIDs     = []
   postTorIDs = []
   minPreTor  = []
   minPostTor = []
   
   for i in tqdm(range(len(df["timestamp"]))):
      ts = df["timestamp"][i]
      t = df["unixTime"][i]
      m = df["minPreTornado"][i]
      mp = df["minPostTornado"][i]
      lat = df["latitude"][i]
      lon = df["longitude"][i]
      prevtor = df["previousTornado"][i]
      tornadoID = np.nan
      postTornadoID = np.nan
      minDist = 99900
      minDistPost = 99900
      for torID, torlat, torlon, tortime in zip(dftor["oneTorID"], dftor["beginLatitude"], dftor["beginLongitude"], dftor["beginTimestamp"]):
         if abs(int(ts[:8]) - int(tortime[:8])) > 2: continue 
         timediff = timegm(time.strptime(tortime, '%Y%m%d-%H%M')) - t
         if timediff < 0 or timediff != m*60: continue
         dist = calculateDist(lat, lon, torlat, torlon)
         tl = 20 if 3*m < 20 else 3*m
         #print("{} - tl = {} - dist = {}".format(ts, tl, dist))
         if (dist <= tl) and (dist < minDist):
            minDist = dist
            tornadoID = torID
      
      if np.isnan(tornadoID):
         for torID, torlat, torlon, tortime in zip(dftor["oneTorID"], dftor["beginLatitude"], dftor["beginLongitude"], dftor["beginTimestamp"]):
            if abs(int(ts[:8]) - int(tortime[:8])) > 2: continue 
            timediff = timegm(time.strptime(tortime, '%Y%m%d-%H%M')) - t
            if timediff < 0 or (timediff != ((m*60) + 60) and timediff != ((m*60) - 60)): continue
            dist = calculateDist(lat, lon, torlat, torlon)
            tl = 20 if 3*(m+1) < 20 else 3*(m+1)
            #print("{} - tl = {} - dist = {}".format(ts, tl, dist))
            if (dist <= tl) and (dist < minDist):
               minDist = dist
               tornadoID = torID
      
      if np.isnan(tornadoID):
         for torID, torlat, torlon, tortime in zip(dftor["oneTorID"], dftor["beginLatitude"], dftor["beginLongitude"], dftor["beginTimestamp"]):
            if abs(int(ts[:8]) - int(tortime[:8])) > 2: continue 
            timediff = timegm(time.strptime(tortime, '%Y%m%d-%H%M')) - t
            if timediff < 0 or (timediff != ((m*60) + 120) and timediff != ((m*60) - 120)): continue
            dist = calculateDist(lat, lon, torlat, torlon)
            tl = 20 if 3*(m+2) < 20 else 3*(m+2)
            #print("{} - tl = {} - dist = {}".format(ts, tl, dist))
            if (dist <= tl) and (dist < minDist):
               minDist = dist
               tornadoID = torID
      
      if np.isnan(tornadoID) and df["stormID"][i-1] == df["stormID"][i] and not np.isnan(torIDs[-1]):
         print(dftor[dftor["stormEventsReportID"] == torIDs[-1]]["beginTimestamp"].values[0])
         timediff = timegm(time.strptime(dftor[dftor["stormEventsReportID"] == torIDs[-1]]["beginTimestamp"].values[0], '%Y%m%d-%H%M')) - t
         print(timediff)
         if timediff == m*60:
            tornadoID = torIDs[-1]
            print("Got torID from previous entry.")
            
      if np.isnan(tornadoID):
         print("Tornado ID not found for \n{}".format(df.iloc[i]))
         minPreTor.append(m)
      else:
         minPreTor.append(int((timegm(time.strptime(dftor[dftor["oneTorID"] == tornadoID]["beginTimestamp"].values[0], '%Y%m%d-%H%M')) - t)/60))

      if prevtor == 1:
         for torID, torlat, torlon, tortime in zip(dftor["oneTorID"], dftor["endLatitude"], dftor["endLongitude"], dftor["endTimestamp"]):
            if abs(int(ts[:8]) - int(tortime[:8])) > 2: continue
            timediff = t - timegm(time.strptime(tortime, '%Y%m%d-%H%M'))
            if timediff != (mp*60) or timediff < 0: continue
            dist = calculateDist(lat, lon, torlat, torlon)
            tl = 20 if 3*mp < 20 else 3*mp
            if (dist <= tl) and (dist < minDistPost):
               minDistPost = dist
               postTornadoID = torID
         
         if np.isnan(postTornadoID):
            for torID, torlat, torlon, tortime in zip(dftor["oneTorID"], dftor["endLatitude"], dftor["endLongitude"], dftor["endTimestamp"]):
               if abs(int(ts[:8]) - int(tortime[:8])) > 2: continue
               timediff = t - timegm(time.strptime(tortime, '%Y%m%d-%H%M'))
               if (timediff != ((mp*60) + 60) and timediff != ((mp*60) - 60)) or timediff < 0: continue
               dist = calculateDist(lat, lon, torlat, torlon)
               tl = 20 if 3*(mp+1) < 20 else 3*(mp+1)
               if (dist <= tl) and (dist < minDistPost):
                  minDistPost = dist
                  postTornadoID = torID
          
         if np.isnan(postTornadoID):
            for torID, torlat, torlon, tortime in zip(dftor["oneTorID"], dftor["endLatitude"], dftor["endLongitude"], dftor["endTimestamp"]):
               if abs(int(ts[:8]) - int(tortime[:8])) > 2: continue
               timediff = t - timegm(time.strptime(tortime, '%Y%m%d-%H%M'))
               if (timediff != ((mp*60) + 120) and timediff != ((mp*60) - 120)) or timediff < 0: continue
               dist = calculateDist(lat, lon, torlat, torlon)
               tl = 20 if 3*(mp+2) < 20 else 3*(mp+2)
               if (dist <= tl) and (dist < minDistPost):
                  minDistPost = dist
                  postTornadoID = torID
         
         if np.isnan(postTornadoID):
            print("Post tornado ID not found for \n{}".format(df.iloc[i]))
      
      if np.isnan(postTornadoID):
         minPostTor.append(mp)
      else:
         minPostTor.append(int((t - timegm(time.strptime(dftor[dftor["oneTorID"] == postTornadoID]["endTimestamp"].values[0], '%Y%m%d-%H%M')))/60))
         
      torIDs.append(tornadoID)
      postTorIDs.append(postTornadoID)
   
   df["tornadoID"] = torIDs
   df["minPreTornado"] = minPreTor
   df["postTornadoID"] = postTorIDs
   df["minPostTornado"] = minPostTor
   
   df.fillna(value=-99900, inplace=True)
   #df.sort_values(['stormID', 'timestamp'], ascending=[1, 1], inplace=True, ignore_index=True)
   df = df[["timestamp","year","month","day","time","longitude","latitude","stormID","tornadoID","stormType","minPreTornado","previousTornado","postTornadoID","minPostTornado"]]
   print("Final size of data:")
   print(len(df))  
   # Write out dataframe to csv
   df.to_csv(path_or_buf = str("{}/{}.csv".format(outputDir,outputFile)), index=False,na_rep=-99900)

   return 0   

def calculateDist(lat1, lon1, lat2, lon2):
   R = 6373.0
   
   rlat1 = radians(lat1)
   rlon1 = radians(lon1)
   rlat2 = radians(lat2)
   rlon2 = radians(lon2)
   
   dlon = rlon2 - rlon1
   dlat = rlat2 - rlat1
   
   a = sin(dlat / 2)**2 + cos(rlat1) * cos(rlat2) * sin(dlon / 2)**2
   c = 2 * atan2(sqrt(a), sqrt(1 - a))
   
   distance = R * c
   
   return distance

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in filtered storm reports and expands them in time.\
   \n Usage: {} <path_to_storm_reports_csv> <path_to_radar_csv> <output_directory>")
   parser.add_argument("-o",  metavar="outputFile",    type=str, nargs="?", default='', help="Output file name (default: [inFile]_IDs.csv)")    
   parser.add_argument("-t",  metavar="tornadoFile",   type=str, nargs="?", default='/Users/thea.sandmael/2011-2022_Tornado_Reports_QCd.csv', help="(Non-expanded) File with tornado reports.")    
   parser.add_argument("inDirInFile",   type=str, nargs=1,   help="Directory or file with pre-tornadic csvs")
   parser.add_argument("outputDir",     type=str, nargs=1,   help="Output directory where the output file will be saved")
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.inDirInFile[0]):
      print("***inDirInFile DOES NOT EXISTS*** Exiting.....")
      exit()

   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
      
   main(args.inDirInFile[0], args.outputDir[0], outputFile = args.o, tornadoFile = args.t)