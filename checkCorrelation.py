#! /bin/bash

import argparse, glob, scipy.stats, sys
import numpy as np
import pandas as pd
from os import path
from sys import argv
from tqdm import tqdm 

#############################################################################
#
#
# Example command: python checkCorrelation.py "/Users/theasandmael/Documents/2011-2018_Severe_Storm_Reports_Dual-pol_Only_Expanded_radar_RF_10000_extravals_varselect.csv"
#
# Author:  Thea Sandmael - 20191206
#
#############################################################################

def main(inFile, type = "pearsonr"):   
   if ".csv" not in inFile:
      files = sorted(glob.glob(f"{inFile}/*.csv"))
      print("Reading in files {}:".format(", ".join(files)))
      df = pd.DataFrame()
      for f in tqdm(files):
         try:
            r = pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False)
            df = pd.concat([df, r])
         except OSError as err:
            print("Error reading file {}:\n{}\nExiting.".format(f, err))
            exit()
      outname = "{}/noncor.csv".format(inFile)
   else:
      # Read in CSV and store as a dataframe
      try:
         df = pd.read_csv(inFile, encoding='ISO-8859-1', low_memory=False, na_values=-99900)
      except OSError as err:
         print('***ERROR READING RADAR CSV FILE***: {}\n{}\nEXITING......'.format(inFile,err))
         exit()
      outname = "{}_noncor.csv".format(inFile[inFile.rfind('/')+1:-4])

   
   predictors=['elevationExtractCenter','AzShear_max', 'AzShear_min', 'AzShear_25th_percentile', 'AzShear_median', 'AzShear_75th_percentile', 'DivShear_max', 'DivShear_min', 'DivShear_25th_percentile', 'DivShear_median', 'DivShear_75th_percentile', 'PhiDP_AzGradient_max', 'PhiDP_AzGradient_min', 'PhiDP_AzGradient_25th_percentile', 'PhiDP_AzGradient_median', 'PhiDP_AzGradient_75th_percentile', 'PhiDP_RanGradient_max', 'PhiDP_RanGradient_min', 'PhiDP_RanGradient_25th_percentile', 'PhiDP_RanGradient_median', 'PhiDP_RanGradient_75th_percentile', 'PhiDP_Gradient_max', 'PhiDP_Gradient_min', 'PhiDP_Gradient_25th_percentile', 'PhiDP_Gradient_median', 'PhiDP_Gradient_75th_percentile', 'PhiDP_MedianFiltered_max', 'PhiDP_MedianFiltered_min', 'PhiDP_MedianFiltered_25th_percentile', 'PhiDP_MedianFiltered_median', 'PhiDP_MedianFiltered_75th_percentile', 'Reflectivity_AzGradient_max', 'Reflectivity_AzGradient_min', 'Reflectivity_AzGradient_25th_percentile', 'Reflectivity_AzGradient_median', 'Reflectivity_AzGradient_75th_percentile', 'Reflectivity_RanGradient_max', 'Reflectivity_RanGradient_min', 'Reflectivity_RanGradient_25th_percentile', 'Reflectivity_RanGradient_median', 'Reflectivity_RanGradient_75th_percentile', 'Reflectivity_Gradient_max', 'Reflectivity_Gradient_min', 'Reflectivity_Gradient_25th_percentile', 'Reflectivity_Gradient_median', 'Reflectivity_Gradient_75th_percentile', 'Reflectivity_MedianFiltered_max', 'Reflectivity_MedianFiltered_min', 'Reflectivity_MedianFiltered_25th_percentile', 'Reflectivity_MedianFiltered_median', 'Reflectivity_MedianFiltered_75th_percentile', 'RhoHV_AzGradient_max', 'RhoHV_AzGradient_min', 'RhoHV_AzGradient_25th_percentile', 'RhoHV_AzGradient_median', 'RhoHV_AzGradient_75th_percentile', 'RhoHV_RanGradient_max', 'RhoHV_RanGradient_min', 'RhoHV_RanGradient_25th_percentile', 'RhoHV_RanGradient_median', 'RhoHV_RanGradient_75th_percentile', 'RhoHV_Gradient_max', 'RhoHV_Gradient_min', 'RhoHV_Gradient_25th_percentile', 'RhoHV_Gradient_median', 'RhoHV_Gradient_75th_percentile', 'RhoHV_MedianFiltered_max', 'RhoHV_MedianFiltered_min', 'RhoHV_MedianFiltered_25th_percentile', 'RhoHV_MedianFiltered_median', 'RhoHV_MedianFiltered_75th_percentile', 'SpectrumWidth_AzGradient_max', 'SpectrumWidth_AzGradient_min', 'SpectrumWidth_AzGradient_25th_percentile', 'SpectrumWidth_AzGradient_median', 'SpectrumWidth_AzGradient_75th_percentile', 'SpectrumWidth_RanGradient_max', 'SpectrumWidth_RanGradient_min', 'SpectrumWidth_RanGradient_25th_percentile', 'SpectrumWidth_RanGradient_median', 'SpectrumWidth_RanGradient_75th_percentile', 'SpectrumWidth_Gradient_max', 'SpectrumWidth_Gradient_min', 'SpectrumWidth_Gradient_25th_percentile', 'SpectrumWidth_Gradient_median', 'SpectrumWidth_Gradient_75th_percentile', 'SpectrumWidth_MedianFiltered_max', 'SpectrumWidth_MedianFiltered_min', 'SpectrumWidth_MedianFiltered_25th_percentile', 'SpectrumWidth_MedianFiltered_median', 'SpectrumWidth_MedianFiltered_75th_percentile', 'Velocity_Gradient_max', 'Velocity_Gradient_min', 'Velocity_Gradient_25th_percentile', 'Velocity_Gradient_median', 'Velocity_Gradient_75th_percentile', 'V_rot', 'V_rotDistance', 'Velocity_MedianFiltered_max', 'Velocity_MedianFiltered_min', 'Velocity_MedianFiltered_25th_percentile', 'Velocity_MedianFiltered_median', 'Velocity_MedianFiltered_75th_percentile', 'Zdr_AzGradient_max', 'Zdr_AzGradient_min', 'Zdr_AzGradient_25th_percentile', 'Zdr_AzGradient_median', 'Zdr_AzGradient_75th_percentile', 'Zdr_RanGradient_max', 'Zdr_RanGradient_min', 'Zdr_RanGradient_25th_percentile', 'Zdr_RanGradient_median', 'Zdr_RanGradient_75th_percentile', 'Zdr_Gradient_max', 'Zdr_Gradient_min', 'Zdr_Gradient_25th_percentile', 'Zdr_Gradient_median', 'Zdr_Gradient_75th_percentile', 'Zdr_MedianFiltered_max', 'Zdr_MedianFiltered_min', 'Zdr_MedianFiltered_25th_percentile', 'Zdr_MedianFiltered_median', 'Zdr_MedianFiltered_75th_percentile', 'populationDensity_15_min', 'populationDensity_2pt5_min', 'populationDensity_30_sec', 'RangeInterval']
   df = df.dropna(subset=predictors)

   numCorr = 10000
   
   # Loop through the dataframe to download radar data for each DI
   while numCorr != 0:
      if numCorr != 10000:
         dropping = d if (d := name[np.argmax(numCorrForEachVar)]) != "AzShear_max" else name[np.argsort(numCorrForEachVar)[-2]]
         print("**************")
         print("Dropping {}".format(dropping))
         print("**************")
      
         predictors.remove(dropping)

         print("New round:")
      
      numCorr = 0
      
      # headerstemp = predictors
      
      # headers = [header for header in headerstemp if "Average" not in header]
      
      print("_____________")
      
      numCorrForEachVar = []
      name = []
      
      for col in tqdm(predictors):
         if type == "pearsonr":
            covarray = [[h, scipy.stats.pearsonr(df[col],df[h])[0]] for h in predictors if (scipy.stats.pearsonr(df[col],df[h])[0] >= 0.7) and not (h == col)] 
         else:
            covarray = [[h, scipy.stats.spearmanr(df[col],df[h])[0]] for h in predictors if (scipy.stats.spearmanr(df[col],df[h])[0] >= 0.7) and not (h == col)] 
   
         print("{} is correlated with {} other variables.".format(col,len(covarray)))
         
         for cov in covarray:
            print(cov[0])
            
         if len(covarray) > 0:
            numCorr += 1
            numCorrForEachVar.append(len(covarray))
            name.append(col)
         
         print("_____________")
         
      #exit()
   
   print("Final list of variables that are not correlated > 0.7 (total of {}):".format(len(predictors)))
   
   for header in predictors:
      print("{}".format(header))
   
   df.to_csv(path_or_buf = outname, index=False)
                
   return 0
   
if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Prints covariance greater than 0.7.')
   parser.add_argument('inFile', type=str, nargs=1, help='Storm report csv')
   parser.add_argument('-t',     metavar='type', type=str, nargs='?', default='pearsonr', help='Type of correlation coefficient')    
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.inFile[0]):
      print("***inFile DOES NOT EXISTS*** Exiting.....")
      exit()
       
   main(args.inFile[0], type = args.t)