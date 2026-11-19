import argparse, re
import shapefile
import pandas as pd
from os import listdir, path, system, walk
from sys import argv
from tqdm import tqdm

#############################################################################
#
# Reads in StormEvent files from NCEI from a specified folder and year range and writes
# a comma separated .csv file to specified output directory of tornado, severe hail and severe thunderstorm wind.
# You can set a time threshold to not include severe reports within a certain time of a tornado.
#
# Example command: python combineCSVs.py /Users/theasandmael/files /Users/theasandmael/folder 
#
# Author:  Thea Sandmael - 20190509
#
#############################################################################

def main(indir, outdir, outputFileName = ''):

   if not outputFileName:
      outputFileName = "warnings"

   warningformat = re.compile("^\w{6}\.wan\d{10}")
   CWAformat = re.compile("^\w{6}\.wan\d{10}")

   files = listdir(indir)
   files.sort()
   
   w = shapefile.Writer("{}/{}".format(outdir, outputFileName))
   w.field('Date', 'C', size = 6)
   w.field('Issue Time', 'C', size = 4)
   w.field('Type', 'C', size = 3)
   w.field('CWA', 'C', size = 3)
   w.field('Forecaster', 'C')
   w.field('Tornado Possible', 'L')
   
   for root, dirs, files in walk(indir):      
      print(root)
      print(dirs)
            
      didfile = False
      
      for file in tqdm(files):         
         if not warningformat.match(file):
            continue
         
         if not didfile:
            forecaster = "week"
      
            try:
               forecaster += re.search("week\d{1,}", root, re.IGNORECASE).group()[4:]
            except:
               forecaster += 'unknown'
               
            forecaster += "_forecaster"
            
            try:
               forecaster += re.search("forecaster\d{1,}", root, re.IGNORECASE).group()[10:]
            except:
               forecaster += 'unknown'

            system("cp /Users/thea.sandmael/Downloads/forecasterwarnings.qml {}/{}_{}_{}.qml".format(outdir, outputFileName, file[3:6], forecaster))
            system("cp /Users/thea.sandmael/shapefiles/20210504/forecaster_warnings_LIX_week2_forecasterunknown.prj {}/{}_{}_{}.prj".format(outdir, outputFileName, file[3:6], forecaster))
            wf = shapefile.Writer("{}/{}_{}_{}".format(outdir, outputFileName, file[3:6], forecaster))
            wf.field('Date', 'C', size = 6)
            wf.field('Issue Time', 'C', size = 4)
            wf.field('Type', 'C', size = 3)
            wf.field('CWA', 'C', size = 3)
            wf.field('Forecaster', 'C')
            
            didfile = True

         print("{}/{}".format(root, file))
         
         makeshape("{}/{}".format(root, file), w)
         makeshape("{}/{}".format(root, file), wf)
         
      if didfile:
         wf.close()
      
   w.close()

   return 0

def makeshape(filepath, w):
   timeformat = re.compile("LOC \d{4}Z")
   dateformat = re.compile("[1-2]\d{5}T\d{4}Z")
   
   with open(filepath, 'r') as f2:
      data = f2.read()
   
   try:
      warningtime = re.search(timeformat, data).group(0)[4:-1]
   except:
      print("Something is wrong with the warning text format for file \"{}\"".format(filepath))
      return
   
   try:
      date = re.search(dateformat, data).group(0)[:6]
   except:
      print("Something is wrong with the warning text format for file \"{}\"".format(filepath))
      return
   
   forecaster = data[data.rfind("$$")+2:].replace("\n", '')
   
   if not forecaster:
      forecaster = "week"
      
      try:
         forecaster += re.search("week\d{1,}", filepath, re.IGNORECASE).group()[4:]
      except:
         forecaster += 'unknown'
         
      forecaster += "_forecaster"
      
      try:
         forecaster += re.search("forecaster\d{1,}", filepath, re.IGNORECASE).group()[10:]
      except:
         forecaster += 'unknown'
         
   latlonlist = list(map(float, ' '.join(data[data.find("LAT...LON") + 9:data.find("LAT...LON") + data[data.find("LAT...LON"):].find("TIME...MOT...LOC")].replace("\n", '').split(' ')).split()))

   latlonlist = [float("{:.2f}".format(i * 0.01)) for i in latlonlist]
   
   latlonlist = [latlonlist[i] if i % 2 == 0 else -latlonlist[i] for i in range(0, len(latlonlist))]
   
   latlonlist = [(latlonlist[i:i + 2])[::-1] for i in range(0, len(latlonlist), 2)]
   
   #print(latlonlist)
   
   w.poly([latlonlist])
   
   file = filepath[filepath.rfind('/')+1:]
   
   if "TORNADO...POSSIBLE" in data:
      w.record(date, warningtime, 'STP', file[3:6], forecaster)
   else:
      w.record(date, warningtime, file[:3], file[3:6], forecaster)
   
   return 0 

if __name__ == "__main__":    
   parser = argparse.ArgumentParser(description='Combines CSVs in a folder into one and removes duplicate rows.')
   parser.add_argument('inputDir',  type=str, nargs=1, help='Input directory where the text warning files are located.')
   parser.add_argument('outputDir', type=str, nargs=1, help='Output directory where the shapefiles will be saved.')
   parser.add_argument('-o', metavar='outputFileName', type=str, nargs='?', default='', help='Output file name (default: [warnings])') 

   args = parser.parse_args(argv[1:])
   
   # Check if required input path is valid
   if not path.exists(args.inputDir[0]):
      print("***INPUT DIRECTORY DOES NOT EXIST*** Exiting.")
      exit()

   main(args.inputDir[0], args.outputDir[0], outputFileName = args.o)
   