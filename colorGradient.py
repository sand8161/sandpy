import argparse
from sys import argv

#############################################################################
#
# Creates a color gradient between two hex colors (format: 000000 or #000000).
# Specify number of colors you want in gradient.
# The script will print in colormap format.
#
# Example command: python colorGradient.py 123456 123456 2
#
# Author:  Thea Sandmael - 20190614
#
#############################################################################

# ------------------
#
# Function:
#    hexToRgb
# Inputs:
#    color - Hex color (e.g., ffffff)
# Description:
#    Converts a color in hex format to RGB format
#
#-------------------
def hexToRgb(color):
    color = color.lstrip('#')
    lv = len(color)
    return tuple(int(color[i:i + lv // 3], 16) for i in range(0, lv, lv // 3))

# ------------------
#
# Function:
#    interpolateColor
# Inputs:
#    rgb1  - r, g, or b from first rgb color (int)
#    rgb2  - r, g, or b from second rgb color (int)
#    i     - Current step
#    steps - Total number of colors - 1
# Description:
#    Interpolates between two values and gets value at step i
#
#-------------------
def interpolateColor(rgb1, rgb2, i, steps):
    if rgb1 < rgb2:
        return int(((rgb2 - rgb1) * (i / steps)) + rgb1)
    else:
        return int(((rgb1 - rgb2) * (1 - (i / steps))) + rgb2)

# ------------------
#
# Function:
#    rgbToHex
# Inputs:
#    r - Red part of rgb (int)
#    g - Green part of rgb (int)
#    b - Blue part of rgb (int)
# Description:
#    Converts a color in RGB format to hex
#
#-------------------
def rgbToHex(r, g, b):
    return '%02x%02x%02x' % (r, g, b)

# ------------------
#
# Function:
#    main
# Inputs:
#    color1 - Hex color (e.g., ffffff)
#    color2 - Hex color (e.g., ffffff)
#    steps  - Number of colors - 1
# Description:
#    Creates a gradient between color1 and color2 with steps-1 number of colors, and prints a colormap-friendly colors
#
#-------------------
def main(color1, color2, steps):        
    
    rgb1 = hexToRgb(color1)
    rgb2 = hexToRgb(color2)
    
    for i in range(steps):
        r = interpolateColor(rgb1[0], rgb2[0], i, steps)
        g = interpolateColor(rgb1[1], rgb2[1], i, steps)
        b = interpolateColor(rgb1[2], rgb2[2], i, steps)
        
        hex = rgbToHex(r,g,b)
    
        print("    <color r=\"0x{}\" g=\"0x{}\" b=\"0x{}\" a=\"0xff\"></color>".format(hex[0:2],hex[2:4],hex[4:6]))
    
    hex = rgbToHex(rgb2[0],rgb2[1],rgb2[2])
    print("    <color r=\"0x{}\" g=\"0x{}\" b=\"0x{}\" a=\"0xff\"></color>".format(hex[0:2],hex[2:4],hex[4:6]))
        
    return 0

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Creates a color gradient between two hex colors.')
    parser.add_argument('color1',   type=str, nargs=1, help='First color in hex (format: #ffffff or ffffff)')
    parser.add_argument('color2',   type=str, nargs=1, help='Second color in hex (format: #ffffff or ffffff)')
    parser.add_argument('numColor', type=int, nargs=1, help='Number of colors in gradient (a number greater than 2)')
    args = parser.parse_args(argv[1:])
        
    main(args.color1[0], args.color2[0], args.numColor[0]-1)

