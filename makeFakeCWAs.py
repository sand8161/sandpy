#! /bin/bash

import sys, argparse
import pandas as pd
from shapely.geometry import LineString
from shapely.ops import cascaded_union
from os import path
from osgeo import ogr
from sys import argv

#############################################################################
#
# Make fake CWA shapefiles from csvs.
#
# Example command: python makeFakeCWAs.py -f filename /Users/theasandmael /Users/theasandmael/KOE.csv /Users/theasandmael/KOW.csv
#
# Author:  Thea Sandmael - 20200123
#
#############################################################################


def main(infiles, outdir, filename = 'CWA.shp'):   
   if not path.exists(outdir):
      print("***OUTPUT DIRECTORY DOES NOT EXISTS*** Exiting.....")
      exit()
   
   polygons = []
   
   # Read in CSV and store as a dataframe
   for infile in infiles:
      try:
         df = pd.read_csv(infile, encoding='ISO-8859-1')
      except OSError as err:
         print('***ERROR READING CSV FILE***: {}\n{}\nEXITING......'.format(infile,err))
         exit()
      
      data = [(lon, lat) for lat, lon in zip(df.latitude, df.longitude)]
      
      polygon = LineString(data)
            
      polygons.append(polygon)
      
   
   if len(polygons) > 1:
      newpoly = cascaded_union(polygons)
   else: newpoly = polygon
   
   if outdir[-1] == "/":
      outpath = outdir + filename
   else:
      outpath = "{}/{}".format(outdir, filename)
   
   driver = ogr.GetDriverByName('Esri Shapefile')
   ds = driver.CreateDataSource(outpath)
   layer = ds.CreateLayer('', None, ogr.wkbLineString)
   
   layer.CreateField(ogr.FieldDefn('id', ogr.OFTInteger))
   defn = layer.GetLayerDefn()
      
   # Create a new feature (attribute and geometry)
   feat = ogr.Feature(defn)
   feat.SetField('id', 123)
   
   # Make a geometry, from Shapely object
   geom = ogr.CreateGeometryFromWkb(newpoly.wkb)
   feat.SetGeometry(geom)
   
   layer.CreateFeature(feat)
   
   # Save and close everything
   ds = layer = feat = geom = None
   
   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Creates shapefile from csvs.')
   parser.add_argument('-f', metavar='fileName',   type=str,  nargs='?', default='CWA.shp', help='File name.')      
   parser.add_argument('outdir',  type=str, nargs=1,   help='Path to output directory where the shapefile will be saved.')
   parser.add_argument('infiles', type=str, nargs='+', help='String to csv path(s). If more than one, separate the paths with spaces.')
   args = parser.parse_args(argv[1:])
   
       
   main(args.infiles, args.outdir[0], filename = args.f)