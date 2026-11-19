import argparse, glob, time
from shapely.wkt import loads
import numpy as np
import pandas as pd
from calendar import timegm
from os import path
from shapely.geometry import Point
from sys import argv
from tqdm import tqdm

#############################################################################
#
# Adds warning information to point data.
#
# Example command: python3 convertGRtoCSV.py /Users/thea.sandmael/data/supercell_tracking/20220519-all-tracks-GR2placefile.txt /Users/thea.sandmael/data/supercell_tracking
#
# Author:  Thea Sandmael - 20240721
#
#############################################################################


def main(inFile, outputDir): 

   # Example usage:
   df = text_to_dataframe(inFile)

   print("Number of unique meso IDs:")
   print(len(list(set(df["ID"]))))
   
   for id in list(set(df["ID"])):
      df[df['ID'] == id].to_csv(path_or_buf = str('{}/{}_{:06}.csv'.format(outputDir, inFile[inFile.rfind('/') + 1:inFile.rfind('.')], int(id[5:]))), index=False)

   #df.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir, inFile[inFile.rfind('/') + 1:inFile.rfind('.')])), index=False)

   return 0

def text_to_dataframe(input_file):
   # Initialize an empty list to collect data rows
   data = []
   
   # Open the text file for reading
   with open(input_file, 'r') as file:
      lines = file.readlines()
   
   # Initialize variables to store current record data
   current_id = ''
   current_date = ''
   current_timerange = ''
   
   # Process each line in the text file
   index = 0
   while index < len(lines):
      line = lines[index].strip()
      
      if line.startswith('Line:'):
         title_parts = line.split(' ')
         if len(title_parts) == 7:
            current_date = title_parts[3].strip('"')
            current_timerange = title_parts[4].strip()
            current_id = title_parts[6].strip('"')
         else:
            print("Line format is unexpected: {}".format(title_parts))
            index += 1
            continue
         
         index += 1
         while index < len(lines) and not lines[index].strip().startswith('End'):
            if ',' in lines[index].strip():
               latitude, longitude = lines[index].strip().split(', ')
               data.append({
                  'ID': current_id,
                  'date': current_date,
                  'timerange': current_timerange,
                  'longitude': float(longitude),
                  'latitude': float(latitude),
                  'label1': current_id,
                  'label2': current_timerange,
               })
            index += 1
      
      index += 1
   
   # Create a pandas DataFrame
   df = pd.DataFrame(data)
   
   return df

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Reads in AzShear tracks and outputs CSVs.')
   parser.add_argument('inFile',         type=str, nargs=1, help='Storm report csv')
   parser.add_argument('outputDir',      type=str, nargs=1, help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.inFile[0]):
      print("{} does not exist. Please restart with report file.".format(args.inFile[0]))
      exit()
   if not path.exists(args.outputDir[0]):
      print("{} does not exist. Please restart with valid folder.".format(args.outputDir[0]))
      exit()
   main(args.inFile[0], args.outputDir[0])