#############################################################################
#
# Projects motion vectors from tracking data and intersects them with WKT CSVs
#
# Example command: python warningsAddEndIntersectionPoint.py dataset.csv $PWD -c geometry
#
# Author:    Thea Sandmael - 20260604
# Last Edit: Thea Sandmael - 20260604
#
#############################################################################

import argparse, os, sys, math
import numpy as np
import pandas as pd
from shapely.wkt import loads
from shapely.geometry import LineString, Point
from tqdm import tqdm

def main(dataset, outputDir, outputFile = ''):
   if outputFile == '':
      outputFile = os.path.join(outputDir, os.path.splitext(os.path.basename(dataset))[0] + '_endProjections.csv')
   
   print('This is the output file name: ' + outputFile, flush=True)
   
   # Read in CSV and store as a dataframe
   try:
      df = pd.read_csv(dataset, low_memory=False)
   except OSError as err:
      print(f"Error reading file {dataset}:\n{err}\nExiting.")
      exit()
      
   print("Read in file successfully.", flush=True)

   # Ensure essential headers exist
   required_cols = ['SPEED', 'DIRECTION', 'LOCATIONS', 'geometry']
   miss_cols = set(required_cols) - set(df.columns)
   if miss_cols:
      print(f"Missing required columns: {miss_cols}. Exiting.")
      exit()

   # Skip rows with multiple points in LOCATIONS
   all_points = df['LOCATIONS'].str.extractall(r'\(\s*([-\d.]+)\s+([-\d.]+)\s*\)')
   point_counts = all_points.groupby(level=0).size()
   df['_multi_loc'] = point_counts.reindex(df.index).gt(1)

   # Pre-compute location for single-point rows only
   single_point = all_points.groupby(level=0).first()
   df['_lat'] = single_point[0].reindex(df.index).astype(float)
   df['_lon'] = single_point[1].reindex(df.index).astype(float)

   # Convert geographic bearing (0° North, clockwise) to Cartesian radians (0° East, counter-clockwise)
   angle_rad = np.radians(90 - df['DIRECTION'].astype(float) + 180)
   df['_dx'] = np.cos(angle_rad)
   df['_dy'] = np.sin(angle_rad)

   # Pre-parse all WKT polygons
   polygons = df['geometry'].map(loads)

   # Pre-compute projection lengths from each polygon's bounding box
   bounds = polygons.map(lambda p: p.bounds)  # (minx, miny, maxx, maxy)
   projection_lengths = bounds.map(lambda b: max((math.sqrt((b[2]-b[0])**2 + (b[3]-b[1])**2) * 2), 1.0))

   # Pre-create all vector lines (Shapely uses X=Lon, Y=Lat)
   end_lons = df['_lon'] + df['_dx'] * projection_lengths
   end_lats = df['_lat'] + df['_dy'] * projection_lengths
   vector_lines = pd.Series([
      LineString([(x0, y0), (x1, y1)])
      for x0, y0, x1, y1 in zip(df['_lon'], df['_lat'], end_lons, end_lats)
   ])

   # Initialize results with skip markers
   intersection_results = ["-99900" if ml else None for ml in df['_multi_loc']]
   
   # Get numpy arrays for faster iteration (avoids pandas overhead)
   lats = df['_lat'].values
   lons = df['_lon'].values
   polygons_arr = polygons.values
   vector_lines_arr = vector_lines.values
   multi_loc_arr = df['_multi_loc'].values

   print("Processing motion vector intersections...", flush=True)
   for idx in tqdm(range(len(df))):
      try:
         # Skip rows with multiple location points
         if multi_loc_arr[idx]:
            continue

         # 1. Intersect pre-built vector line with Polygon Boundary
         intersection = vector_lines_arr[idx].intersection(polygons_arr[idx].exterior)
         
         # 2. Formulate Result String
         if intersection.is_empty:
            res = "No Intersection"
         elif isinstance(intersection, Point):
            res = f"({intersection.y:.4f} {intersection.x:.4f})"  # Formatted back to (Lat Lon)
         else:
            # Multiple intersection points — pick the one farthest from the origin
            origin = Point(lons[idx], lats[idx])
            pts = list(intersection.geoms) if hasattr(intersection, 'geoms') else [intersection]
            farthest = max(pts, key=lambda p: origin.distance(p))
            res = f"({farthest.y:.4f} {farthest.x:.4f})"
            
         intersection_results[idx] = res
         
      except Exception as row_err:
         print(f"\nWarning: Error processing row {idx}: {row_err}. Marking as Failure.")
         intersection_results[idx] = "Processing Error"

   # Assign the calculated outputs and drop temporary working columns
   df['PROJECTED_ENDPOINT'] = intersection_results
   df.drop(columns=['_lat', '_lon', '_dx', '_dy', '_multi_loc'], inplace=True)
   
   # Summary reporting
   print("\n------------", flush=True)
   print("PROCESSING COMPLETE", flush=True)
   print(f"Total rows processed: {len(df)}", flush=True)
   print(f"Successful intersections: {len(df[df['PROJECTED_ENDPOINT'].str.startswith('(')])}", flush=True)
   print(f"Skipped (multiple locations): {len(df[df['PROJECTED_ENDPOINT'] == '-99900'])}", flush=True)
   print("------------\n", flush=True)

   # Export results out to file path
   df.to_csv(outputFile, index=False, na_rep="-99900")
   print(f"Saved results out to: {outputFile}")

   return 0

if __name__ == "__main__":
   parser = argparse.ArgumentParser(description='Process motion vectors and calculate intersections with target polygons.')
   parser.add_argument('-o', metavar='outputFile', type=str, nargs='?', default='', help='Output CSV file name containing computed intersection updates.')
   parser.add_argument('dataset',      type=str, nargs=1, help='CSV with tracking dataset.')
   parser.add_argument('outputDir',    type=str, nargs=1, help='Output directory where the processed file will be saved.')
   args = parser.parse_args(sys.argv[1:])
   
   # Check if required input paths are valid
   if not os.path.exists(args.dataset[0]):
      print("{} does not exist. Please restart with valid data.".format(args.dataset[0]))
      exit()

   if not os.path.exists(args.outputDir[0]):
      print("{} does not exist. Please restart with valid output directory.".format(args.outputDir[0]))
      exit()
      
   main(args.dataset[0], args.outputDir[0], outputFile = args.o)