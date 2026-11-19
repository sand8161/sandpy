import sys, time
from calendar import timegm
from os import path,system,listdir
from sys import argv
from datetime import datetime, timedelta

#############################################################################
#
# Checks if radar data is missing for a certain time and radar from a csv of data points
#
# Example command: python doesNetcdfAndRawMatch.py /localdata/data/radar
#
# Author:  Thea Sandmael - 20190611
#
#############################################################################


def main(inDir):    
    # Obtain the current date and time
    currDateHour = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    # Open a logfile and store the script output
    logfile = open(str('/localdata/data/logfiles/createMissingIndex_{}.txt'.format(currDateHour)),'w')
    sys.stdout = logfile

    dates = listdir(inDir)

    for date in dates:
        radars = listdir("{}/{}".format(inDir,date))
        for radar in radars:
            if radar == "NSE": continue
            
            if not path.exists("{}/{}/{}/netcdf".format(inDir,date,radar)):            
                print("NetCDF folder not found for {}_{}".format(date,radar))
                continue
            
            products = listdir("{}/{}/{}/netcdf".format(inDir,date,radar))
            x = 0
            for product in products:
                if product == "code_index.xml":
                    x = 1
                    continue
            if x == 0:
                print("Index not found for {}_{}".format(date,radar))
                system("makeIndex.pl {}/{}/{}/netcdf code_index.xml".format(inDir,date,radar))
                system("replaceIndex -i \"{}/{}/{}/netcdf/code_index.xml {}/{}/NSE/code_index.xml\" -o {}/{}/{}/netcdf/combinedIndex.xml --verbose=severe".format(inDir,date,radar,inDir,date,inDir,date,radar))
    # Close logfile
    logfile.close()

    return 0

if __name__ == "__main__":

    # If too little input information is given, prompt the user for what is needed.
    if len(argv) < 2:
        print("Usage: {} <path_to_csv> <data_directory>")
        print("Example: {} /data/example.csv /data/radarFiles")
        print("***PLEASE ENTER REQUIRED INPUTS*** Exiting.....")
        exit()

    # Store the input file name and path
    inDir = argv[1] 
    #print("inputFile = {}".format(inputFile))  #TEST OUTPUT
    if not path.exists(inDir):
        print("***INPUT FILE/PATH DOES NOT EXISTS*** Exiting.....")
        exit()



    main(inDir)
