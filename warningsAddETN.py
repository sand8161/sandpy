#############################################################################
#
# Description: 
#
# Example command: python
#
# Author:    Thea Sandmael - 20251016
# Last edit: Thea Sandmael - 20251024
#
#############################################################################

import argparse
import pandas as pd
from os import path
from sys import argv

def main(warningsFile):
   dfwarn = pd.read_csv(warningsFile, encoding="utf8", na_values=["-99900", -99900, "---"])

   # if dfwarn["ETN"].notnull().sum() != 0:
   #    print("Number of missing ETNs {}/{}".format(dfwarn["ETN"].isnull().sum(), len(dfwarn)))
   #    # if dfwarn["ID"].str.contains('---', na=False).sum() > 0:
   #    #    print("Replacing IDs")
   #    #    dfwarn["ID"] = ["{}-{}{}-{}".format(b[:4], p, w, str(e).zfill(4)) for b, w, e, p in zip(dfwarn["BEGIN_TIME"], dfwarn["WFO"], dfwarn["ETN"], dfwarn["PRODUCT"])]
   #    #    dfwarn.to_csv("{}".format(warningsFile), index = False, na_rep=-99900)
   #    return 0
   # print("All missing ETNs")   
   dfwarn = dfwarn.sort_values(by=['PRODUCT', 'WFO', 'BEGIN_UNIX'])
   dfwarn['ETN'] = dfwarn.groupby(['PRODUCT', 'WFO']).cumcount() + 1
   dfwarn["ID"] = ["{}-{}{}-{}".format(b[:4], p, w, str(e).zfill(4)) for b, w, e, p in zip(dfwarn["BEGIN_TIME"], dfwarn["WFO"], dfwarn["ETN"], dfwarn["PRODUCT"])]
   dfwarn = dfwarn.sort_values(by=['BEGIN_UNIX'])
   dfwarn.to_csv("{}".format(warningsFile), index = False, na_rep=-99900)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description="Reads in warning csv and adds ETN and fixes IDs.\
   \n Usage: {} <path_to_csv>")
   parser.add_argument("warningsFile", type=str, nargs=1, help="File with warnings.")
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.warningsFile[0]):
      print("Input directory {} does not exist. Exiting.".format(args.warningsFile[0]))
      exit()   
   main(args.warningsFile[0])