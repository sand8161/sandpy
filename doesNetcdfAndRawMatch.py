import sys, time
from calendar import timegm
from os import path,system,listdir
from sys import argv
from datetime import datetime, timedelta

#############################################################################
#
# Checks if radar data is missing for a certain time and radar from a csv of data points
#
# Example command: python doesNetcdfAndRawMatch.py /localdata/data/radar "VD_over_SD"
#
# Author:  Thea Sandmael - 20190611
#
#############################################################################


def main(inDir, testProduct):    
    # Obtain the current date and time
    currDateHour = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    # Open a logfile and store the script output
    logfile = open(str('/localdata/data/logfiles/doesNetcdfAndRawMatch_{}_{}.txt'.format(testProduct,currDateHour)),'w')
    sys.stdout = logfile

    # Get list of directories in radar folder (dates)
    dates = listdir(inDir)

    # Go through each date
    for date in dates:
        # Get list of radars in each date folder
        radars = listdir("{}/{}".format(inDir,date))
        # Go through all radar folders and skip the environmental data (NSE) folder
        for radar in radars:
            if radar == "NSE": continue
            
            ## Check if a netcdf folder exists in the radar folder, skip
            ## and print statement in log if it doesn't (this means that data is missing)
            if not path.exists("{}/{}/{}/netcdf".format(inDir,date,radar)):            
                print("NetCDF folder not found for {}_{}".format(date,radar))
                continue
            
            ## Get list of ldm files in the raw folder and check if each time step has a 
            ## matching netcdf file in the 00.50 folder for the specified radar product
            raw = listdir("{}/{}/{}/raw".format(inDir,date,radar))

            products = listdir("{}/{}/{}/netcdf".format(inDir,date,radar))
            x = 0
            
            # Loop through products in netcdf folder, set counter if the product exists
            for product in products:
                if product == testProduct:
                    x = 1
                    if not path.exists("{}/{}/{}/netcdf/{}/00.50".format(inDir,date,radar,testProduct)):            
                        print("00.50 folder not found for {}_{}".format(date,radar))
                        continue
                    netcdf = listdir("{}/{}/{}/netcdf/{}/00.50".format(inDir,date,radar,testProduct))
                    for rawtime in raw:
                        rawTimeEpoch = timegm(time.strptime(rawtime[4:19], "%Y%m%d_%H%M%S"))
                        timeDiff = []
                        for netcdftime in netcdf: timeDiff.append(abs(rawTimeEpoch - timegm(time.strptime(netcdftime[0:15], "%Y%m%d-%H%M%S"))))
                        if min(timeDiff) > 300:
                            print("Data missing for date={} and radar={} and time={}\n".format(date,radar,rawtime))
                    continue
            if x == 0:
                print("{} not found for {}_{}".format(testProduct,date,radar))

    # Close logfile
    logfile.close()

    return 0

if __name__ == "__main__":

    # If too little input information is given, prompt the user for what is needed.
    if len(argv) < 3:
        print("Usage: {} <path_to_radar_data_directory> <product>")
        print("Example: {} /data/radar \"ReflectivityQC\"")
        print("***PLEASE ENTER REQUIRED INPUTS*** Exiting.....")
        exit()

    # Store the input file name and path
    inDir = argv[1] 
    
    # Exit if input path does not exist
    if not path.exists(inDir):
        print("***INPUT FILE/PATH DOES NOT EXISTS*** Exiting.....")
        exit()

    # Store the product name
    product = argv[2] 

    main(inDir, product)
