from sys import argv

#############################################################################
#
# Checks if radar data is missing for a certain time and radar from a csv of data points
#
# Example command: python doesNetcdfAndRawMatch.py /localdata/data/radar "code_index.fam"
#
# Author:  Thea Sandmael - 20240510
#
#############################################################################


def main(inText):
   #print(inText)   
   # Extract RGB values from the input string
   r_start = inText.find('r = "') + 5
   r_end = inText.find('"', r_start)
   r = float(inText[r_start:r_end])

   g_start = inText.find('g = "') + 5
   g_end = inText.find('"', g_start)
   g = float(inText[g_start:g_end])

   b_start = inText.find('b = "') + 5
   b_end = inText.find('"', b_start)
   b = float(inText[b_start:b_end])
   
   hexColor = "#{:02x}{:02x}{:02x}".format(int(r * 255), int(g * 255), int(b * 255))
   
   print('<ColorMapEntry color="{}" quantity="" label=""/>'.format(hexColor))

   return 0

if __name__ == "__main__":
   inText = argv[1] 

   main(inText)
