#!/usr/bin/env python3

import sys
import os

import matplotlib.pyplot as plt
import yt
import numpy as np
import pandas as pd
from unyt import matplotlib_support


def export_velocity_data():

    print('------------Extracting Velocity Data---------------')
    
    # Check to see if ./diags exists
    if not os.path.isdir('./diags'):
        raise RuntimeError("No Diags folder created!!")

    # Find Fields to plot from input file
    input_file = sys.argv[1]
    if len(sys.argv) > 2:
        diag_path = sys.argv[2]

    diagnostic_names = []
    fields = []
    particles = []

    try:
        # Get diagnostic names and species
        with open(input_file, 'r') as file:
            for line in file:
                processed_line = line.strip()
                if 'particles.species_names = ' in processed_line:
                    split_tmp = processed_line.split('=')
                    split_tmp2 = split_tmp[-1].split()
                    particle_list = split_tmp2
                    break
    except FileNotFoundError:
        print(f"Error: The file '{input_file}' was not found.")
    except Exception as e:
        print(f"An error occurred: {e}")
    
    diaglist = os.listdir('./diags')
    filteredList = []
    filteredNumb = []

    for s in diaglist:
        # Check if starts with diagnostics name (not some other file)
        if 'diag1' in s:
            # Check if old
            if "." not in s:
                filteredList.append(s)
                filteredNumb.append(float(s[4:]))

    # Select diags file to use
    sortedNumb = np.argsort(filteredList)
    fn = './diags/'+filteredList[sortedNumb[-1]]

    if len(sys.argv) > 2:
        fn = diag_path

    print('Processing Newest Diagnostics: '+ fn)

    try:
        ds = yt.load(fn)
    except Exception as e:
        fn = './diags/'+filteredList[sortedNumb[-2]]
        ds = yt.load(fn)    

    print('Processing Newest Diagnostics: '+ fn)
    
    ax = 0  # take a line cut along the x axis

    # cutting through the y0,z0 such that we hit the max density
    ray = ds.ortho_ray(ax, (0, 0))

    # Sort the ray values by 'x' so there are no discontinuities
    # in the line plot
    srt = np.argsort(ray["index", "x"])
    ray["x"].name = "X-Axis"

    ad = ds.all_data()

    # Cycle through particle list and calculate average momentum
    for pari in range(len(particle_list)):
        data_out = {}
        try:
            momentums = ad[particle_list[pari], 'particle_momentum_z']
            positions = ad[particle_list[pari], "particle_position_x"]
            weights = ad[particle_list[pari], "particle_weight"]
            #m_this = ad[particle_list[pari], 'particle_mass']

            data_out["position"] = positions
            data_out["momentum"] = momentums
            data_out["weight"] = weights

            df = pd.DataFrame(data_out)
            df.to_csv(f"{particle_list[pari]}_velocity_data.csv", index=False)
            df.to_csv(f"{particle_list[pari]}_velocity_data.txt", index=False)
        except Exception as e:
            print(e)
            

if __name__ == "__main__":
    export_velocity_data()
