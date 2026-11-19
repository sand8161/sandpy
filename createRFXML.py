#! /bin/bash

import sys, argparse
import pandas as pd
from os import path
from sys import argv
from tqdm import tqdm
from lxml import etree

#############################################################################
#
# Reads in .tree files from specified folder and makes an XML containing all the files
#
# Example command: python createTreeXML.py /Users/theasandmael/trees /Users/theasandmael/trees
#
# Author:  Thea Sandmael - 20190826
#
#############################################################################


def main(pickleFile, outdir):

   # Read in CSV and store as a dataframe
   try:
      rf = pd.read_pickle(pickleFile)
   except OSError as err:
      print("***ERROR READING PICKLE FILE***: {}\n{}\nEXITING......".format(pickleFile,err))
      exit()  
   
   lookupTable = ["AzShear_mean_positive","AzShear_min","DivShear_mean_positive","DivShear_min",\
                  "PhiDP_AzGradient_mean_positive","PhiDP_AzGradient_mean_negative","PhiDP_Gradient_min",\
                  "PhiDP_MedianFiltered_mean","PhiDP_MedianFiltered_max","RhoHV_AzGradient_mean_positive",\
                  "RhoHV_Gradient_min","RhoHV_MedianFiltered_max","SpectrumWidth_AzGradient_mean_positive",\
                  "SpectrumWidth_AzGradient_mean_negative","SpectrumWidth_DivGradient_mean_positive",\
                  "SpectrumWidth_DivGradient_mean_negative","SpectrumWidth_Gradient_min",\
                  "SpectrumWidth_MedianFiltered_mean","SpectrumWidth_MedianFiltered_min","Velocity_Gradient_min",\
                  "Velocity_MedianFiltered_absmean","Zdr_AzGradient_mean_positive","Zdr_Gradient_min",\
                  "Zdr_MedianFiltered_mean","Zdr_MedianFiltered_max","Zdr_MedianFiltered_min","rngint"]
   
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
    
   return 0

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Reads in random forest pickle file, and makes an XML-file.')
   parser.add_argument('pickleFile', type=str, nargs=1, help='Path to random forest pickle file')
   parser.add_argument('outputDir',  type=str, nargs=1, help='Output directory where the output XML-file will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.pickleFile[0]):
      print("***INPUT FILE DOES NOT EXISTS*** Exiting.....")
      exit()
      
   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()

   main(args.pickleFile[0], args.outputDir[0])