#! /bin/bash

from osgeo import ogr
import sys, argparse
import pandas as pd
from os import path
from sys import argv
from tqdm import tqdm
from lxml import etree

from ShapeFile.py import ShapeFilter

#############################################################################
#
# Reads in .tree files from specified folder and makes an XML containing all the files
#
# Example command: python makeTorShps.py /Users/theasandmael/Downloads/1950-2017-torn-aspath/1950-2017-torn-aspath.shp /Users/theasandmael/Downloads/tor_shapefiles
#
# Author:  Thea Sandmael - 20190828
#
#############################################################################


def main(infile, outdir):

   create_all_shapefiles('date', infile)

   # Read in CSV and store as a dataframe
   try:
      shape = shapefile.Reader(infile)
   except OSError as err:
      print("***ERROR READING SHAPEFILE***: {}\n{}\nEXITING......".format(infile,err))
      exit()
      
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

def create_filtered_shapefile(value, filter_field, in_shapefile):
    input_layer = ogr.Open(in_shapefile).GetLayer()
    out_shapefile = 'out_shapefile.shp'
    # Filter by our query
    query_str = '"{}" = "{}"'.format(filter_field, value)
    input_layer.SetAttributeFilter(query_str)
    # Copy Filtered Layer and Output File
    driver = ogr.GetDriverByName('ESRI Shapefile')
    out_ds = driver.CreateDataSource(out_shapefile)
    out_layer = out_ds.CopyLayer(input_layer, str(value))
    del input_layer, out_layer, out_ds
    return out_shapefile

def get_unique_values(filter_field, in_shapefile):
    """ Return unique values of filter from source shapefile.
    """
    sql = 'SELECT DISTINCT "{}" FROM {}'.format(
        filter_field, in_shapefile)
    layer = ogr.Open(in_shapefile).ExecuteSQL(sql)
    values = []
    # Unfortunately, you have to loop
    # over every feature to get the values. 
    # This seems common in dealing w/ Shapefiles
    for feature in layer:
        values.append(feature.GetField(0))
    return values

def create_all_shapefiles(filter_field, in_shapefile):
    """ Returns list of new shapefiles
        Creates shapefiles for filtered data
    """
    out_files = []
    values = get_unique_values(filter_field, in_shapefile)
    for val in values:
        out_file = '{}.shp'.format(val)
        if os.path.isfile(out_file):
            # Don't overwrite existing files
            pass
        else:
            out_file = create_filtered_shapefile(val, filter_field, in_shapefile)
        out_files.append(out_file)
    return out_files

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Reads in shapefile and separates the shapes by dates and saves each date as new file.')
   parser.add_argument('inFile', type=str, nargs=1, help='Path to shapefile')
   parser.add_argument('outputDir',  type=str, nargs=1, help='Output directory where the output will be saved')
   args = parser.parse_args(argv[1:])
   
   # Check if required input paths are valid
   if not path.exists(args.inFile[0]):
      print("***INPUT FILE DOES NOT EXISTS*** Exiting.....")
      exit()
      
   if not path.exists(args.outputDir[0]):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()

   main(args.inFile[0], args.outputDir[0])