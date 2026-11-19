import pandas as pd
import os

# Set the paths
folder_path = '/Users/thea.sandmael/data/StormEvents_20251013'
output_file = 'sorted_event_ids.csv'

# Initialize a list to hold the IDs
all_event_ids = []

# Loop through every file in the directory
for filename in os.listdir(folder_path):
    if filename.endswith('.csv'):
        file_path = os.path.join(folder_path, filename)
        
        try:
            # Read only the EVENT_ID column
            df = pd.read_csv(file_path, usecols=['EVENT_ID'])
            
            # Convert the column to numbers. 
            # errors='coerce' turns any purely text values into blank/NaN values
            numeric_ids = pd.to_numeric(df['EVENT_ID'], errors='coerce')
            
            # Drop the blanks and add the valid numbers to our master list
            all_event_ids.extend(numeric_ids.dropna().tolist())
            print(f"Processed: {filename}")
            
        except ValueError:
            print(f"Skipping {filename}: 'EVENT_ID' column not found.")
        except Exception as e:
            print(f"Error reading {filename}: {e}")

# --- Sorting and Deduplicating ---

# Because the list now contains actual numbers (floats/integers), 
# sorted() will automatically sort them numerically
unique_event_ids = sorted(list(set(all_event_ids)))

print(f"\nTotal unique numeric IDs found: {len(unique_event_ids)}")

# --- Saving to a new CSV ---

if unique_event_ids:
    # Convert the list back into a pandas DataFrame
    output_df = pd.DataFrame(unique_event_ids, columns=['EVENT_ID'])
    
    # Convert the numbers to standard integers (removes any trailing ".0")
    # 'Int64' is a pandas datatype that handles integers beautifully
    output_df['EVENT_ID'] = output_df['EVENT_ID'].astype('Int64')
    
    # Save it to a new CSV
    output_df.to_csv(output_file, index=False)
    
    print(f"Success! Saved numerically sorted IDs to: {output_file}")
else:
    print("No valid numeric EVENT_IDs were found to save.")