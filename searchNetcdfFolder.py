import sys, time
from calendar import timegm
from os import path,system,listdir
from sys import argv
from datetime import datetime, timedelta

#############################################################################
#
# Checks if radar data is missing for a certain time and radar from a csv of data points
#
# Example command: python doesNetcdfAndRawMatch.py /localdata/data/radar "code_index.fam"
#
# Author:  Thea Sandmael - 20190611
#
#############################################################################


def main(inDir,search):    
    # Obtain the current date and time
    currDateHour = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    # Open a logfile and store the script output
    logfile = open(str('/localdata/data/logfiles/searchNetcdfFolder_{}_{}.txt'.format(search,currDateHour)),'w')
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
            for product in products:
                if product == search:
                    print("{} found for {}_{}".format(search,date,radar))
                    continue
    # Close logfile
    logfile.close()

    return 0

if __name__ == "__main__":

    # If too little input information is given, prompt the user for what is needed.
    if len(argv) < 3:
        print("Usage: {} <path_radar_data_directory> <search_term>")
        print("Example: {} /data/radar \"code_index.fam\"")
        print("***PLEASE ENTER REQUIRED INPUTS*** Exiting.....")
        exit()

    # Store the input file name and path
    inDir = argv[1] 
    if not path.exists(inDir):
        print("***INPUT FILE/PATH DOES NOT EXISTS*** Exiting.....")
        exit()

    inDir = argv[1] 

    search = argv[2]

    main(inDir, search)
