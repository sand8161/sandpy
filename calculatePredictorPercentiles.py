#############################################################################
#
#
#
# Example command: python 
#
# Author:    Thea Sandmael - 20250821
# Last edit: Thea Sandmael - 20260112
#
#############################################################################

import argparse, glob, re, time
import matplotlib.pyplot as plt
import geopandas as gpd
import numpy as np
import pandas as pd
import seaborn as sns
from calendar import timegm
from frechetdist import frdist
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, BoundaryNorm
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
from os import makedirs, path
from scipy.interpolate import interp1d
from scipy.spatial.distance import cdist
from shapely import wkt
from shapely.geometry import Point, LineString
from sklearn.cluster import DBSCAN
from sklearn.metrics import confusion_matrix
from sklearn.neighbors import NearestNeighbors
from statsmodels.distributions.empirical_distribution import ECDF
from sys import argv
from tqdm import tqdm

def main(reports, outputFolder = "/Users/thea.sandmael/data"):
   if ".csv" not in reports:
      reports = sorted(glob.glob("{}/*nodup.csv".format(reports)))
   else:
      reports = [reports]
   dfreps = []
   print("Reading in files {}:".format(", ".join(reports)))
   for f in tqdm(reports):
      try:
         dfreps.append(pd.read_csv(f, encoding="utf8", na_values=[-99900, "-99900"], low_memory=False))
      except OSError as err:
         print("Error reading file {}:\n{}\nExiting.".format(f, err))
         exit()   
   dfrep = pd.concat(dfreps, ignore_index=True)
   print(len(dfrep))
   dfrep = dfrep.dropna(subset=["severeType"])
   keep = ["RangeInterval", "AzShear_max", "AzShear_mean", "AzShear_min", "AzShear_25th_percentile", "AzShear_median", "AzShear_75th_percentile", "DivShear_max", "DivShear_mean", "DivShear_min", "DivShear_25th_percentile", "DivShear_median", "DivShear_75th_percentile", "PhiDP_AzGradient_max", "PhiDP_AzGradient_mean", "PhiDP_AzGradient_min", "PhiDP_AzGradient_25th_percentile", "PhiDP_AzGradient_median", "PhiDP_AzGradient_75th_percentile", "PhiDP_Gradient_max", "PhiDP_Gradient_mean", "PhiDP_Gradient_min", "PhiDP_Gradient_25th_percentile", "PhiDP_Gradient_median", "PhiDP_Gradient_75th_percentile", "PhiDP_MedianFiltered_max", "PhiDP_MedianFiltered_mean", "PhiDP_MedianFiltered_min", "PhiDP_MedianFiltered_25th_percentile", "PhiDP_MedianFiltered_median", "PhiDP_MedianFiltered_75th_percentile", "PhiDP_RanGradient_max", "PhiDP_RanGradient_mean", "PhiDP_RanGradient_min", "PhiDP_RanGradient_25th_percentile", "PhiDP_RanGradient_median", "PhiDP_RanGradient_75th_percentile", "Reflectivity_AzGradient_max", "Reflectivity_AzGradient_mean", "Reflectivity_AzGradient_min", "Reflectivity_AzGradient_25th_percentile", "Reflectivity_AzGradient_median", "Reflectivity_AzGradient_75th_percentile", "Reflectivity_Gradient_max", "Reflectivity_Gradient_mean", "Reflectivity_Gradient_min", "Reflectivity_Gradient_25th_percentile", "Reflectivity_Gradient_median", "Reflectivity_Gradient_75th_percentile", "Reflectivity_MedianFiltered_max", "Reflectivity_MedianFiltered_mean", "Reflectivity_MedianFiltered_min", "Reflectivity_MedianFiltered_25th_percentile", "Reflectivity_MedianFiltered_median", "Reflectivity_MedianFiltered_75th_percentile", "Reflectivity_RanGradient_max", "Reflectivity_RanGradient_mean", "Reflectivity_RanGradient_min", "Reflectivity_RanGradient_25th_percentile", "Reflectivity_RanGradient_median", "Reflectivity_RanGradient_75th_percentile", "RhoHV_AzGradient_max", "RhoHV_AzGradient_mean", "RhoHV_AzGradient_min", "RhoHV_AzGradient_25th_percentile", "RhoHV_AzGradient_median", "RhoHV_AzGradient_75th_percentile", "RhoHV_Gradient_max", "RhoHV_Gradient_mean", "RhoHV_Gradient_min", "RhoHV_Gradient_25th_percentile", "RhoHV_Gradient_median", "RhoHV_Gradient_75th_percentile", "RhoHV_MedianFiltered_max", "RhoHV_MedianFiltered_mean", "RhoHV_MedianFiltered_min", "RhoHV_MedianFiltered_25th_percentile", "RhoHV_MedianFiltered_median", "RhoHV_MedianFiltered_75th_percentile", "RhoHV_RanGradient_max", "RhoHV_RanGradient_mean", "RhoHV_RanGradient_min", "RhoHV_RanGradient_25th_percentile", "RhoHV_RanGradient_median", "RhoHV_RanGradient_75th_percentile", "SpectrumWidth_AzGradient_max", "SpectrumWidth_AzGradient_mean", "SpectrumWidth_AzGradient_min", "SpectrumWidth_AzGradient_25th_percentile", "SpectrumWidth_AzGradient_median", "SpectrumWidth_AzGradient_75th_percentile", "SpectrumWidth_Gradient_max", "SpectrumWidth_Gradient_mean", "SpectrumWidth_Gradient_min", "SpectrumWidth_Gradient_25th_percentile", "SpectrumWidth_Gradient_median", "SpectrumWidth_Gradient_75th_percentile", "SpectrumWidth_MedianFiltered_max", "SpectrumWidth_MedianFiltered_mean", "SpectrumWidth_MedianFiltered_min", "SpectrumWidth_MedianFiltered_25th_percentile", "SpectrumWidth_MedianFiltered_median", "SpectrumWidth_MedianFiltered_75th_percentile", "SpectrumWidth_RanGradient_max", "SpectrumWidth_RanGradient_mean", "SpectrumWidth_RanGradient_min", "SpectrumWidth_RanGradient_25th_percentile", "SpectrumWidth_RanGradient_median", "SpectrumWidth_RanGradient_75th_percentile", "V_rot", "V_rotDistance", "Velocity_Gradient_max", "Velocity_Gradient_mean", "Velocity_Gradient_min", "Velocity_Gradient_25th_percentile", "Velocity_Gradient_median", "Velocity_Gradient_75th_percentile", "Velocity_MedianFiltered_max", "Velocity_MedianFiltered_mean", "Velocity_MedianFiltered_min", "Velocity_MedianFiltered_25th_percentile", "Velocity_MedianFiltered_median", "Velocity_MedianFiltered_75th_percentile", "Zdr_AzGradient_max", "Zdr_AzGradient_mean", "Zdr_AzGradient_min", "Zdr_AzGradient_25th_percentile", "Zdr_AzGradient_median", "Zdr_AzGradient_75th_percentile", "Zdr_Gradient_max", "Zdr_Gradient_mean", "Zdr_Gradient_min", "Zdr_Gradient_25th_percentile", "Zdr_Gradient_median", "Zdr_Gradient_75th_percentile", "Zdr_MedianFiltered_max", "Zdr_MedianFiltered_mean", "Zdr_MedianFiltered_min", "Zdr_MedianFiltered_25th_percentile", "Zdr_MedianFiltered_median", "Zdr_MedianFiltered_75th_percentile", "Zdr_RanGradient_max", "Zdr_RanGradient_mean", "Zdr_RanGradient_min", "Zdr_RanGradient_25th_percentile", "Zdr_RanGradient_median", "Zdr_RanGradient_75th_percentile"]
   dfrep = dfrep[keep]
   print(len(dfrep))
   percentiles = np.arange(0, 1.01, 0.01)   # 0%, 1%, ..., 100%
   dfo = dfrep.quantile(percentiles)
   dfo.index = (dfo.index * 100).astype(int)
   dfo.index.name = "percentile"
   print("Writing file: {}/predictorPercentiles.csv".format(outputFolder))
   dfo.to_csv("{}/predictorPercentiles.csv".format(outputFolder), na_rep=-99900)

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='....')
   parser.add_argument('-out', metavar='outputFolder',    type=str,  nargs='?', default='/Users/thea.sandmael/data', help='...')  
   parser.add_argument("reports", type=str, nargs=1, help="Years to include in analysis.")
   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.reports[0]):
      print("{} does not exist. Please restart with valid data.".format(args.dataset[0]))
      exit()

   # Check if the directory exists
   if not path.exists(args.out):
      # Ask the user if they want to create the directory
      createDir = input("The directory {} does not exist. Would you like to create it? (y/n): ".format(args.out)).strip().lower()

      if createDir == 'y':
         try:
            makedirs(args.out)
            print("Directory {} created successfully.".format(args.out))
         except Exception as e:
            print("An error occurred while creating the directory: {}".format(e))
            exit()
      else:
         print("Directory creation was canceled. Restart with valid output directory. Exiting.")
         exit()
       
   main(args.reports[0], outputFolder = args.out)