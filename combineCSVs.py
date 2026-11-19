#############################################################################
#
# Description:
#
# Example command: python combineCSVs.py /Users/theasandmael/files /Users/theasandmael/folder 
#
# Author:    Thea Sandmael - 20190509
# Last edit: Thea Sandmael - 20250317
#
#############################################################################

import argparse, re
import numpy as np
import pandas as pd
from datetime import timedelta
from glob import glob
from io import StringIO
from os import listdir, makedirs, path
from math import atan2, cos, radians, sin, sqrt
from sys import argv
from tqdm import tqdm

def main(indir, outdir, fileName = '', sep=',', subPath = '', torp = False, spc = False):
   files = listdir(indir)
   files.sort()
   
   df = pd.DataFrame()
   
   if subPath:
      dateformat  = re.compile("^\d{4}(0[1-9]|1[0-2])(0[1-9]|1[0-9]|2[0-9]|3[0-1])$")
      radarformat = re.compile("^[K|P|T][A-Z]{3}$")
      if fileName == '':
         fileName = "combinedTracks"
      if "*" in subPath:
         files = list(glob("{}/{}/*tracks.csv".format(indir, subPath)))
         print(len(files))
         dfs = [pd.read_csv("{}".format(file), encoding='utf8', delimiter=sep)
               for file in tqdm(files)]
      else:
         dfs = [pd.read_csv("{}/{}/{}/{}/{}".format(indir, yyyymmdd, radar, subPath, file), encoding='utf8', delimiter=sep)
               for yyyymmdd in tqdm(files) if dateformat.match(yyyymmdd)
               for radar in listdir("{}/{}".format(indir, yyyymmdd)) if radarformat.match(radar)
               for file in listdir("{}/{}/{}/{}".format(indir, yyyymmdd, radar, subPath)) if file.endswith(".csv")]
                     
      df = pd.concat(dfs)
      if "StartTimeUnix" and "TimeUnix" in df.columns:
         df.sort_values(by = ["StartTimeUnix", "TimeUnix"], inplace=True)
   else:
      if spc:
         try:
            dfs = [splitAndLabelCsv("{}/{}".format(indir, file))
               for file in files if file.endswith(".csv")]
         except:
            dfs = []
            for file in files:
               if not file.endswith(".csv"):
                  continue
               try:
                  df = splitAndLabelCsv("{}/{}".format(indir, file))
                  dfs.append(df)
               except Exception as e:
                  print(f"Failed to read {file}: {e}")
                  exit()
      else:
         dfs = [pd.read_csv("{}/{}".format(indir, file), encoding='utf8')
               for file in files if file.endswith(".csv")]
         for x in dfs:
            x.rename(columns={"rangethresh": "range_filter", 
                        "qcflag": "near_radar_filter",
                        "aggressivefilter" : "aggressive_filter"}, inplace=True)
      df = pd.concat([d for d in dfs if not d.empty], ignore_index=True)
       
   df = df.drop_duplicates()
   if torp:
      df.dropna(inplace = True, thresh=20)
      if df.empty:
         print("No detections found. Not creating file.")
         return 0
      idColName = "id"
      probColName = "probability"
      if idColName not in df.columns.str.lower():
         print("TORP ID column not found. Please ensure '{}' is in the csv files.".format(idColName))
         exit()
      elif idColName not in df.columns:
         idColName = "ID"
      if probColName not in df.columns.str.lower():
         print("TORP probability column not found. Please ensure '{}' is in the csv files.".format(probColName))
         exit()
      elif probColName not in df.columns:
         probColName = "Probability"
         df["FracAggressiveFilter"] = df["NumAggressiveFilter"]/df["NumTrack"]
      else:
         df["frac_aggressive_filter"] = df["num_aggressive_filter"]/df["num_track"]
      df = df.sort_values(by=idColName)
      # print(df.columns)
      # print(idColName)
      if "Lat" in df.columns:
         track_dist = df.groupby(idColName).apply(calculate_total_distance_UC).reset_index(name='TrackDist').copy()
      else:
         track_dist = df.groupby(idColName).apply(calculate_total_distance).reset_index(name='track_dist').copy()
      df = df.merge(track_dist, on=idColName, how='left')
      df = df.sort_values(by=idColName, key=lambda x: x.str.split('_').str[1].astype(int))
      #df["track_dist"] = total_distances.reset_index(name='total_distance')
   # Write out dataframe to csv
   if fileName == '':
      fileName = "tracks"
      
   df.to_csv(path_or_buf = str('{}/{}.csv'.format(outdir, fileName)), index = False, na_rep = -99900)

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

def calculate_total_distance(group):
   total_distance = 0
   for i in range(len(group) - 1):
      total_distance += calculateDist(group["lat"].iloc[i], group["lon"].iloc[i],
                                      group["lat"].iloc[i + 1], group["lon"].iloc[i + 1])
   return total_distance

def calculate_total_distance_UC(group):
   total_distance = 0
   for i in range(len(group) - 1):
      total_distance += calculateDist(group["Lat"].iloc[i], group["Lon"].iloc[i],
                                      group["Lat"].iloc[i + 1], group["Lon"].iloc[i + 1])
   return total_distance

def splitAndLabelCsv(filePath):
   dataframes = []
   current_block = []
   current_type = None

   # Extract date from filename, assuming it starts the filename (e.g., "240101_rpts.csv")
   filename = path.basename(filePath)
   date_match = re.match(r'(\d{6})', filename)
   file_date = parseCustomyyMMdd(date_match.group(1)) if date_match else None
   type_map = {
      "F_Scale": ("Tornado", "F_Scale"),
      "F-Scale": ("Tornado", "F-Scale"),
      "Speed": ("Wind", "Speed"),
      "Size": ("Hail", "Size")
   }
   with open(filePath, 'r', encoding='utf8') as f:
      for line in f:
         stripped = line.strip()
         if not stripped:
            continue
         if stripped.startswith("Time"):
            if current_block:
               block_str = '\n'.join(current_block)
               df = pd.read_csv(StringIO(block_str))
               if current_type:
                  df["severeType"] = current_type
                  df["magnitude"] = pd.to_numeric(df[magnitude_col], errors='coerce')
                  for _, col in type_map.values():
                     if col in df.columns:
                        df.drop(columns=col, inplace=True)
                  # Add date column here
                  df["Time"] = df["Time"].astype(str).str.zfill(4)
                  df["timestamp"] = ["{}-{}".format(file_date, t) for t in df["Time"]]
                  df["year"] = file_date[:4]
                  df["month"] = file_date[4:6]
                  df["day"] = file_date[6:]
                  if current_type == "Tornado":
                     df["spout"] = [1 if "spout" in c.lower() else 0 for c in df["Comments"]]
                     df["tornado"] = 1
                     df["anticyclonic"] = [1 if "anticyclon" in c.lower() else 0 for c in df["Comments"]]
                     df["hail"] = 0
                     df["wind"] = 0
                     df["type"] = ["Landspout" if "landspout" in c.lower() or "land spout" in c.lower() else 
                                   "Waterspout" if "waterspout" in c.lower() or "water spout" in c.lower() else 
                                   "Significant Tornado" if pd.notnull(m) and m >= 2 else "Tornado" for m, c in zip(df["magnitude"], df["Comments"])]
                  else:
                     df["spout"] = None
                     df["anticyclonic"] = None
                     df["tornado"] = 0
                     if current_type == "Hail":
                        df["hail"] = 1
                        df["wind"] = 0
                        df["magnitude"] = [round(m * 0.01, 2) if pd.notnull(m) else np.nan for m in df["magnitude"]]
                        df["type"] = ["Significant Severe Non-Tornadic" if pd.notnull(m) and m >= 2 else "Severe Non-Tornadic" for m in df["magnitude"]]
                     else:
                        df["hail"] = 0
                        df["wind"] = 1
                        df["magnitude"] = [round(m * 0.8689762427) if pd.notnull(m) else np.nan for m in df["magnitude"]]
                        df["type"] = ["Significant Severe Non-Tornadic" if pd.notnull(m) and m >= 65 else "Severe Non-Tornadic" for m in df["magnitude"]]
               dataframes.append(df)
               current_block = []
            header_cols = stripped.split(',')
            current_type = None
            magnitude_col = None
            for key, (typ, mag_col) in type_map.items():
               if key in header_cols:
                  current_type = typ
                  magnitude_col = mag_col
                  break
            current_block.append(stripped)
         else:
            current_block.append(stripped)
   # Save last block
   if current_block:
      block_str = '\n'.join(current_block)
      df = pd.read_csv(StringIO(block_str))
      if current_type:
         df["severeType"] = current_type
         df["magnitude"] = pd.to_numeric(df[magnitude_col], errors='coerce')
         for _, col in type_map.values():
            if col in df.columns:
               df.drop(columns=col, inplace=True)
         df["Time"] = df["Time"].astype(str).str.zfill(4)
         df["timestamp"] = ["{}-{}".format(file_date, t) for t in df["Time"]]
         df["year"] = file_date[:4]
         df["month"] = file_date[4:6]
         df["day"] = file_date[6:]
         if current_type == "Tornado":
            df["spout"] = [1 if "spout" in c.lower() else 0 for c in df["Comments"]]
            df["tornado"] = 1
            df["anticyclonic"] = [1 if "anticyclon" in c.lower() else 0 for c in df["Comments"]]
            df["hail"] = 0
            df["wind"] = 0
            df["type"] = ["Landspout" if "landspout" in c.lower() or "land spout" in c.lower() else 
                          "Waterspout" if "waterspout" in c.lower() or "water spout" in c.lower() else 
                          "Significant Tornado" if pd.notnull(m) and m >= 2 else "Tornado" for m, c in zip(df["magnitude"], df["Comments"])]
         else:
            df["spout"] = None
            df["anticyclonic"] = None
            df["tornado"] = 0
            if current_type == "Hail":
               df["hail"] = 1
               df["wind"] = 0
               df["magnitude"] = [round(m * 0.01, 2) if pd.notnull(m) else np.nan for m in df["magnitude"]]
               df["type"] = ["Significant Severe Non-Tornadic" if pd.notnull(m) and m >= 2 else "Severe Non-Tornadic" for m in df["magnitude"]]
            else:
               df["hail"] = 0
               df["wind"] = 1
               df["magnitude"] = [round(m * 0.8689762427) if pd.notnull(m) else np.nan for m in df["magnitude"]]
               df["type"] = ["Significant Severe Non-Tornadic" if pd.notnull(m) and m >= 65 else "Severe Non-Tornadic" for m in df["magnitude"]]
      dataframes.append(df)
   non_empty_dfs = [df for df in dataframes if not df.empty and not df.isna().all(axis=None)]
   if non_empty_dfs:
      combined_df = pd.concat(non_empty_dfs, ignore_index=True)
      allcols = ["timestamp", "year", "month", "day", "Time", "Lat", "Lon", "tornado", "spout", "anticyclonic", "hail", "wind", "severeType", "type", "magnitude", "Location", "County", "State", "Comments"]
      cols = [c for c in allcols if c in df.columns]
      combined_df = combined_df[cols]
      combined_df.rename(columns={"Time": "time", "Lat": "latitude", "Lon": "longitude", "County": "county", "State": "state", "Location": "location", "Comments": "comments"}, inplace=True)
      combined_df['timestamp_dt'] = pd.to_datetime(combined_df['timestamp'], format='%Y%m%d-%H%M', errors = 'coerce')
      bad_rows = combined_df[combined_df['timestamp_dt'].isna()]
      if not bad_rows.empty:
         print(filename)
         print("Dropped rows:")
         print(bad_rows)
      combined_df = combined_df.dropna(subset=['timestamp_dt'])
      combined_df.loc[combined_df['timestamp_dt'].dt.hour < 12, 'timestamp_dt'] += timedelta(days=1)
      combined_df['timestamp'] = combined_df['timestamp_dt'].dt.strftime('%Y%m%d-%H%M')
      combined_df['year']  = combined_df['timestamp_dt'].dt.strftime('%Y')
      combined_df['month'] = combined_df['timestamp_dt'].dt.strftime('%m')
      combined_df['day']   = combined_df['timestamp_dt'].dt.strftime('%d')
      combined_df.drop(columns='timestamp_dt', inplace=True)
      combined_df.sort_values(['timestamp'], inplace=True, ignore_index=True)
      if int(combined_df["year"].values[0]) < 2005:
         combined_df["latitude"]  = [round(l * 0.01, 2) if l > 1000 else l for l in combined_df["latitude"]]
         combined_df["longitude"] = [round(l * -0.01, 2) if l > 1000 else l for l in combined_df["longitude"]]

      return combined_df
   return pd.DataFrame()

def parseCustomyyMMdd(datestr):
   # datestr expected in "YYMMDD"
   yy = int(datestr[:2])
   mm = int(datestr[2:4])
   dd = int(datestr[4:6])
   if yy >= 50:
      year = 1900 + yy
   else:
      year = 2000 + yy
   return "{}{}{}".format(year, str(mm).zfill(2), str(dd).zfill(2))

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Combines CSVs in a folder into one and removes duplicate rows.')
   parser.add_argument('inputDir',  type=str, nargs=1, help='Input directory where the CSVs to be combined are located')
   parser.add_argument('outputDir', type=str, nargs=1, help='Output directory where the output file will be saved')
   parser.add_argument('-d', metavar='sep',      type=str, nargs='?', default=',', help='CSV delimiter.') 
   parser.add_argument('-f', metavar='fileName', type=str, nargs='?', default='',  help='Output file name (default: [tracks].csv)') 
   parser.add_argument('-p', metavar='SPCreports', type=bool, nargs='?', default=False,  help='Set if SPC reports.') 
   parser.add_argument('-t', metavar='TORPtracks', type=bool, nargs='?', default=False,  help='Add number of detections and track + max probability and remove (almost) empty lines present when TORP does not have any objects in a scan.') 
   parser.add_argument('-s', metavar='subPath',  type=str, nargs='?', default='',  help='Subfolder path to get CSVs from.') 
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.inputDir[0]):
      print("Input directory {} does not exist. Exiting.".format(args.inputDir[0]))
      exit()

   # Check if the directory exists
   if not path.exists(args.outputDir[0]):
      # Ask the user if they want to create the directory
      create_dir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.outputDir[0])).strip().lower()
      
      if create_dir == 'y':
         try:
            makedirs(args.outputDir[0])
            print("Directory {} created successfully.".format(args.outputDir[0]))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()

   main(args.inputDir[0], args.outputDir[0], fileName = args.f, sep = args.d, subPath = args.s, torp = args.t, spc = args.p)