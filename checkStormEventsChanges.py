#############################################################################
#
# Reads in StormEvent files from NCEI from a specified folder and year range and writes
# a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.
# You can set a time threshold to not include severe reports within a certain time of a tornado.
#
# Example command: python createReportFile.py -d True /Users/theasandmael /Users/theasandmael/Documents/nexrad-stations.csv /Users/theasandmael/Downloads/StormEvents 2013
#
# Author:    Thea Sandmael - 20230322
# Last edit: Thea Sandmael - 20250204
#
#############################################################################

import argparse, glob
import numpy as np
import pandas as pd
from os import makedirs, path
from sys import argv
from tqdm import tqdm


def _read_storm_csv(csv_path):
   read_kwargs = dict(encoding='ISO-8859-1', na_values=-99900)

   # Fast path when pyarrow is available; fallback to default C engine.
   try:
      return pd.read_csv(csv_path, engine='pyarrow', **read_kwargs)
   except (ImportError, ValueError):
      return pd.read_csv(csv_path, memory_map=True, low_memory=False, **read_kwargs)

def main(years, oldStormDataDir, newStormDataDir, outputDir, endYear = None, stormDataPrefix = '', torOnly = False):
   # Check if new output file name is specified. If not, create one based on the data and options
   outputFile = ''
   if isinstance(years, (list, tuple)):
      years = [y for y in years if y is not None]
   else:
      years = [years] if years is not None else []
   
   if endYear and endYear > 0 and years:
      years = list(range(min(years), endYear + 1))
   
   if not years:
      outputFile = 'Storm_Reports' if not stormDataPrefix else stormDataPrefix + '_Reports'
   elif len(years) > 1:
      if sorted(years) == list(range(min(years), max(years)+1)): outputFile += str(min(years)) + '-' + str(max(years)) + '_'
      else:
         for year in years: outputFile += str(year) + '_'  
   else: 
      outputFile += str(years[0]) + '_'
   if torOnly: outputFile += 'Tornado_Reports'
   else: outputFile += 'Storm_Reports'
   outputFile += '_updates'

   print("This is the output file name: " + outputFile)

   keep_event_types = {'Tornado'} if torOnly else {'Tornado', 'Waterspout', 'Hail', 'Thunderstorm Wind'}

   old_frames = []
   new_frames = []
   
   print("Reading in files:")
   for year in tqdm(years):
      try:
         if stormDataPrefix == '':
            stormDataFileOld = glob.glob(oldStormDataDir + '/StormEvents_details-ftp_v1.0_d' + str(year) + '*')[0]
            stormDataFileNew = glob.glob(newStormDataDir + '/StormEvents_details-ftp_v1.0_d' + str(year) + '*')[0]
         else:
            stormDataFileOld = glob.glob(oldStormDataDir + '/' + stormDataPrefix + str(year) + '*')[0]
            stormDataFileNew = glob.glob(newStormDataDir + '/' + stormDataPrefix + str(year) + '*')[0]
      except OSError as err:
         print("***Could not find file for year {}. File must be renamed.***: {}\n{}\n{}\nTrying a different path...".format(year,stormDataFileOld, stormDataFileNew,err))
         try:
            stormDataFileOld = glob.glob(oldStormDataDir + '/*' + year + '*')[0]
            stormDataFileNew = glob.glob(newStormDataDir + '/*' + year + '*')[0]
         except OSError as err:
            print("***Could not find any file for year {}.***: {}\n{}\n{}\nExiting...".format(year,stormDataFileOld, stormDataFileNew,err))
            exit()
      # Read in CSV and store as a dataframe
      try:
         dfsAddOld = _read_storm_csv(stormDataFileOld)
         dfsAddNew = _read_storm_csv(stormDataFileNew)
      except OSError as err:
         print("***ERROR READING STORM EVENT CSV FILE***: {}\n{}\nEXITING......".format(stormDataFileOld, err))
         exit()

      # Filter early to keep memory footprint lower.
      dfsAddOld = dfsAddOld[dfsAddOld['EVENT_TYPE'].isin(keep_event_types)]
      dfsAddNew = dfsAddNew[dfsAddNew['EVENT_TYPE'].isin(keep_event_types)]

      old_frames.append(dfsAddOld)
      new_frames.append(dfsAddNew)

   dfOld = pd.concat(old_frames, ignore_index=True)
   dfNew = pd.concat(new_frames, ignore_index=True)
   
   print("Number of reports before filters:")
   print(len(dfOld))
   print(len(dfNew))

   # Already filtered by EVENT_TYPE while reading each file.
   dfOld = dfOld.reset_index(drop=True)
   dfNew = dfNew.reset_index(drop=True)

   print("Number of reports after storm/tornado report filter:")
   print(len(dfOld))
   print(len(dfNew))
   
   cols_to_show = list(dfOld.columns)
   
   dfOld['event_ind'] = dfOld['EVENT_ID']
   dfNew['event_ind'] = dfNew['EVENT_ID']
      
   dfOld['version'] = 'old'
   dfNew['version'] = 'new'
   
   dfFull = pd.concat([dfOld, dfNew])

   changes = dfFull.drop_duplicates(subset=cols_to_show,keep='last').copy()
   changes.sort_values(['EVENT_ID'], ascending=[1], inplace=True, ignore_index=True)
      
   dupe_names = changes.set_index('event_ind').index[changes.set_index('event_ind').index.duplicated()].unique()

   dupes = changes[changes['event_ind'].isin(dupe_names)]
   
   change_new = dupes[(dupes['version'] == 'new')]
   change_old = dupes[(dupes['version'] == 'old')]

   change_new = change_new.drop(['version'], axis=1)
   change_old = change_old.drop(['version'], axis=1)
   
   change_new.set_index('event_ind', inplace=True)
   change_old.set_index('event_ind', inplace=True)

   # Build diffs column-by-column to avoid huge temporary flattened arrays.
   # Allow mixed value types (e.g., numeric unchanged + "old--->new" strings) without dtype warnings.
   diff_output = change_old.copy().astype(object)
   change_mask_df = pd.DataFrame(False, index=change_old.index, columns=change_old.columns)
   for col in change_old.columns:
      old_col = change_old[col]
      new_col = change_new[col]
      old_str = old_col.astype(str).str.strip()
      new_str = new_col.astype(str).str.strip()
      old_num = pd.to_numeric(old_col, errors='coerce')
      new_num = pd.to_numeric(new_col, errors='coerce')

      same_value = (old_col.eq(new_col)
                  | (old_col.isna() & new_col.isna())
                  | old_str.eq(new_str)
                  | ((old_num.notna() & new_num.notna()) & old_num.eq(new_num)))
      changed_mask = ~same_value
      if changed_mask.any():
         diff_output.loc[changed_mask, col] = (old_col[changed_mask].astype(str) + '--->' + new_col[changed_mask].astype(str))
         change_mask_df.loc[changed_mask, col] = True

   diff_output['changed_columns'] = change_mask_df.apply(
      lambda row: ','.join(row.index[row.values]), axis=1
   )
   diff_output = diff_output[diff_output['changed_columns'] != '']

   changes['duplicate'] = changes['event_ind'].isin(dupe_names)
   removed_names = changes.loc[(changes['duplicate'] == False) & (changes['version'] == 'old')].copy()
   removed_names.set_index('event_ind', inplace=True)
   removed_names = removed_names.assign(changed_columns='')
   
   new_name_set = dfFull.drop_duplicates(subset=cols_to_show).copy()
   
   new_name_set['duplicate'] = new_name_set['event_ind'].isin(dupe_names)
   
   added_names = new_name_set.loc[(new_name_set['duplicate'] == False) & (new_name_set['version'] == 'new')].copy()
   added_names.set_index('event_ind', inplace=True)
   added_names = added_names.assign(changed_columns='')

   df = pd.concat([diff_output, removed_names, added_names], keys=('changed', 'removed', 'added'))
   df.index = df.index.droplevel(1)
   df.index.name = 'status'
   df.drop(columns=['duplicate'], inplace=True)
   df = df[['changed_columns'] + [col for col in df.columns if col != 'changed_columns']]
   
   if len(df) > 0:
      # Write out dataframe to csv
      df.to_csv(path_or_buf = str('{}/{}.csv'.format(outputDir,outputFile)), na_rep = -99900)
   else:
      print("No changes to file(s).")

   return 0

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Reads in StormEvent files from NCEI from a specified folder and year range and writes a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.')
   parser.add_argument("-e", metavar="endYear",         type=int,  nargs="?", default=-1,    help="Specify end year for year range. Start year will be waht you specify in the required input.")    
   parser.add_argument('-o', metavar='outputFile',      type=str,  nargs='?', default='',    help='Output file name (default: [years]_Severe_Storm_Reports.csv)')    
   parser.add_argument('-s', metavar='stormDataPrefix', type=str,  nargs='?', default='',    help='Everything in the file name before the year (default: StormEvents_details-ftp_v1.0_d)')    
   parser.add_argument('-t', metavar='torOnly',         type=bool, nargs='?', default=False, help='Only create tornado reports.')    
   parser.add_argument('outputDir',     type=str, nargs=1,   help='Output directory where the output file will be saved')
   parser.add_argument('oldStormDataDir',  type=str, nargs=1,   help='Directory where old storm reports are located')
   parser.add_argument('newStormDataDir',  type=str, nargs=1,   help='Directory where new storm reports are located')
   parser.add_argument('years',         type=int, nargs='+', help='Years to include for storm reports')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.oldStormDataDir[0]):
      print("Input directory with old Storm Events Database file(s) {} does not exist. Exiting.".format(args.oldStormDataDir[0]))
      exit()
   if not path.exists(args.newStormDataDir[0]):
      print("Input directory with new Storm Events Database file(s) {} does not exist. Exiting.".format(args.newStormDataDir[0]))
      exit()
 
       
   # Check if the output directory exists
   if not path.exists(args.outputDir[0]):
      # Ask the user if they want to create the directory
      createDir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.outputDir[0])).strip().lower()
      
      if createDir == 'y':
         try:
            makedirs(args.outputDir[0])
            print("Directory '{args.outputDir[0]}' created successfully.".format(args.outputDir[0]))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()

   main(args.years, args.oldStormDataDir[0], args.newStormDataDir[0], args.outputDir[0], endYear = args.e, stormDataPrefix = args.s, torOnly = args.t)