#############################################################################
#
# Reads in .pkl file and makes a csv
#
# Example command: python pickleConverter.py /Users/theasandmael/trees /Users/theasandmael/trees
#
# Author:    Thea Sandmael - 20190826
# Last Edit: Thea Sandmael - 20260220
#
#############################################################################

import sys, argparse
import pandas as pd
from os import makedirs, path
from sys import argv
from tqdm import tqdm
from lxml import etree

def main(pickleFile, outdir, fileType = "csv"):

   # Read in pickle and store as a dataframe
   try:
      rf = pd.read_pickle(pickleFile)
   except OSError as err:
      print("***ERROR READING PICKLE FILE***: {}\n{}\nEXITING......".format(pickleFile,err))
      exit()  
      
   try:
      lookupTable = rf.feature_names_
   except AttributeError:
      lookupTable = ["RangeInterval","AzShear_max","AzShear_min","AzShear_25th_percentile", \
                     "AzShear_median","DivShear_max","DivShear_min","DivShear_median", \
                     "DivShear_75th_percentile","PhiDP_AzGradient_median", \
                     "PhiDP_RanGradient_min","PhiDP_RanGradient_25th_percentile", \
                     "PhiDP_RanGradient_median","PhiDP_RanGradient_75th_percentile", \
                     "PhiDP_Gradient_max","PhiDP_Gradient_min","PhiDP_Gradient_median", \
                     "PhiDP_MedianFiltered_max","PhiDP_MedianFiltered_min", \
                     "Reflectivity_AzGradient_max","Reflectivity_AzGradient_min", \
                     "Reflectivity_AzGradient_median","Reflectivity_RanGradient_min", \
                     "Reflectivity_RanGradient_median","Reflectivity_Gradient_max", \
                     "Reflectivity_Gradient_min","Reflectivity_MedianFiltered_max", \
                     "Reflectivity_MedianFiltered_min","RhoHV_AzGradient_25th_percentile", \
                     "RhoHV_AzGradient_median","RhoHV_AzGradient_75th_percentile", \
                     "RhoHV_RanGradient_median","RhoHV_Gradient_max","RhoHV_Gradient_min", \
                     "RhoHV_MedianFiltered_max","RhoHV_MedianFiltered_min", \
                     "RhoHV_MedianFiltered_median","SpectrumWidth_AzGradient_min", \
                     "SpectrumWidth_AzGradient_25th_percentile","SpectrumWidth_AzGradient_median", \
                     "SpectrumWidth_AzGradient_75th_percentile","SpectrumWidth_RanGradient_min", \
                     "SpectrumWidth_RanGradient_25th_percentile","SpectrumWidth_RanGradient_median", \
                     "SpectrumWidth_RanGradient_75th_percentile","SpectrumWidth_Gradient_min", \
                     "SpectrumWidth_MedianFiltered_max","SpectrumWidth_MedianFiltered_min", \
                     "Velocity_Gradient_min","Velocity_Gradient_25th_percentile", \
                     "Velocity_MedianFiltered_absmax","Velocity_MedianFiltered_absmin", \
                     "Velocity_MedianFiltered_median","Zdr_AzGradient_median", \
                     "Zdr_RanGradient_min","Zdr_RanGradient_25th_percentile", \
                     "Zdr_RanGradient_median","Zdr_RanGradient_75th_percentile", \
                     "Zdr_Gradient_min","Zdr_MedianFiltered_max","Zdr_MedianFiltered_min", \
                     "Zdr_MedianFiltered_median"]
         #lookupTable = ["AzShear_mean_positive","AzShear_min","DivShear_mean_positive","DivShear_min",\
         #               "PhiDP_AzGradient_mean_positive","PhiDP_AzGradient_mean_negative","PhiDP_Gradient_min",\
         #               "PhiDP_MedianFiltered_mean","PhiDP_MedianFiltered_max","RhoHV_AzGradient_mean_positive",\
         #               "RhoHV_Gradient_min","RhoHV_MedianFiltered_max","SpectrumWidth_AzGradient_mean_positive",\
         #               "SpectrumWidth_AzGradient_mean_negative","SpectrumWidth_RanGradient_mean_positive",\
         #               "SpectrumWidth_RanGradient_mean_negative","SpectrumWidth_Gradient_min",\
         #               "SpectrumWidth_MedianFiltered_mean","SpectrumWidth_MedianFiltered_min","Velocity_Gradient_min",\
         #               "Velocity_MedianFiltered_absmean","Zdr_AzGradient_mean_positive","Zdr_Gradient_min",\
         #               "Zdr_MedianFiltered_mean","Zdr_MedianFiltered_max","Zdr_MedianFiltered_min","rngint"]

   
   if fileType == "xml":
      table = etree.Element("table")
      product = etree.SubElement(table, "product")
      product.set("name", "ProbabilityTornado")
      data = etree.SubElement(table, "data")
         
      for tree in tqdm(range(rf.n_estimators)):
         for node in range(rf[tree].tree_.node_count):
            prob = rf[tree].tree_.value[node][0][1]/rf[tree].tree_.weighted_n_node_samples[node]
   
            item = etree.SubElement(data, "item")
            item.set("tableNumber", "{}".format(tree))
            item.set("node",        "{}".format(node))
            if rf[tree].tree_.feature[node] == -2: 
               item.set("featureName", "leaf")
            else:
               item.set("featureName", "{}".format(lookupTable[rf[tree].tree_.feature[node]]))
            item.set("leftChild",   "{}".format(rf[tree].tree_.children_left[node]))
            item.set("rightChild",  "{}".format(rf[tree].tree_.children_right[node]))
            item.set("threshold",   "{}".format(rf[tree].tree_.threshold[node]))
            item.set("probability", "{}".format(prob))
      
      et = etree.ElementTree(table)
      et.write(outdir + "/RandomForest_NTDA.xml", pretty_print=True, xml_declaration=True)
   
   elif fileType == "csv":
      probs   = [rf[tree].tree_.value[node][0][1]/rf[tree].tree_.weighted_n_node_samples[node] for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      treeNum = [tree for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      nodeNum = [node for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      feature = ["leaf" if rf[tree].tree_.feature[node] == -2 else lookupTable[rf[tree].tree_.feature[node]] for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      left    = [rf[tree].tree_.children_left[node] for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      right   = [rf[tree].tree_.children_right[node] for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      thresh  = [rf[tree].tree_.threshold[node] for tree in range(rf.n_estimators) for node in range(rf[tree].tree_.node_count)]
      
      df = pd.DataFrame({'tableNumber':treeNum, 'node':nodeNum, 'featureName':feature, 'leftChild':left, 'rightChild':right, 'threshold':thresh, 'probability':probs})
      df.to_csv(path_or_buf = str('{}/RandomForest_NTDA.csv'.format(outdir)), index=False)
   
   return 0

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Reads in random forest pickle file, and makes an XML or CSV file.')
   parser.add_argument('-f', metavar='fileType', type=str, nargs='?', default="csv", help='Specify output file type.')
   parser.add_argument('pickleFile', type=str, nargs=1, help='Path to random forest pickle file')
   parser.add_argument('outputDir',  type=str, nargs=1, help='Output directory where the output file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.pickleFile[0]):
      print("{} does not exist. Please restart with valid data.".format(args.pickleFile[0]))
      exit()
  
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

   main(args.pickleFile[0], args.outputDir[0], fileType = args.f)