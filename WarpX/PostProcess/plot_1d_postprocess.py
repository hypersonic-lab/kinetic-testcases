#!/usr/bin/env python3

import sys
import os

import matplotlib.pyplot as plt
import yt
import numpy as np
from unyt import matplotlib_support


def plot_1d_postprocess():

    print('------------Starting PostProcessing---------------')
    
    # Check to see if ./diags exists
    if not os.path.isdir('./diags'):
        raise RuntimeError("No Diags folder created!!")

    # Find Fields to plot from input file
    input_file_path = sys.argv[1]

    diagnostic_names = []
    fields = []
    particles = []

    try:
        with open(input_file_path, 'r') as file:
            for line in file:
                processed_line = line.strip()
                if 'diags_names' in processed_line:
                    split_tmp = processed_line.split('=')
                    split_tmp2 = split_tmp[-1].split()
                    print(split_tmp2)
                    diagnostic_names.append(split_tmp2[0])
                if 'species_names' in processed_line:
                    split_tmp = processed_line.split('=')
                    split_tmp2 = split_tmp[-1].split()
                    for s in split_tmp2:
                        particles.append(s)
                if 'fields_to_plot' in processed_line:
                    split_tmp = processed_line.split('=')
                    split_tmp2 = split_tmp[-1].split()
                    for s in split_tmp2:
                        if 'none' in s:
                            continue
                        fields.append(s)
                    #diagnostic_names.append(splot_tmp)
                # You can assign parts of the line to variables here
    except FileNotFoundError:
        print(f"Error: The file '{input_file_path}' was not found.")
    except Exception as e:
        print(f"An error occurred: {e}")

    print(f"Diagnostics files named: '{diagnostic_names}'")
    print(f"Fields to plot: '{fields}'")

    # List directories in diags and select newest and latest iteration
    diaglist = os.listdir(path='./diags')
    filteredList = []
    filteredNumb = []


    if len(sys.argv) > 2:
        diagnostic_names = [sys.argv[2]]
        print(diagnostic_names[0])
    
    for s in diaglist:
        # Check if starts with diagnostics name (not some other file)
        if diagnostic_names[0] in s:
            # Check if old
            if "." not in s:
                filteredList.append(s)
                filteredNumb.append(float(s[4:]))

    # Select diags file to use
    sortedNumb = np.argsort(filteredList)
    fn = './diags/'+filteredList[sortedNumb[-1]]

    print('Processing Newest Diagnostics: '+ fn)
    print('Plotting along x-axis')
    
    ds = yt.load(fn)
    ax = 0  # take a line cut along the x axis

    # cutting through the y0,z0 such that we hit the max density
    ray = ds.ortho_ray(ax, (0, 0))

    # Sort the ray values by 'x' so there are no discontinuities
    # in the line plot
    srt = np.argsort(ray["index", "x"])
    ray["x"].name = "X-Axis"

    ad = ds.all_data()

    with matplotlib_support:
        # Loop over each Field and plot them
        for field in fields:
            print(f"Plotting '{field}'")
            ray[field].name = field

            fig, ax = plt.subplots(figsize=(12, 8))
            ax.plot(ray["x"][srt].to('cm'), ray[field][srt])
            ax.set_ylim(np.min(ray[field]),np.max(ray[field]))
            ax.minorticks_on()
            ax.grid(True)
            ax.grid(which='minor', linestyle=':', linewidth='0.5', color='black')
            ax.set_title(field)
            ax.set_xlim(np.min(ray["x"][srt]),np.max(ray["x"][srt]))

            fig.savefig(f"fig1D_{field}_xsweep.png")
            print(f"Saved as fig1D_{field}_xsweep.png")
            
        # Loop over each Particle and plot their velocity
        for particle in particles:
            print(f"Plotting '{particle}' uz")
            ad[particle, 'particle_position_x'].name = "X-Axis"
            ad[particle, 'particle_momentum_z'].name = "1D Momentum"

            fig, ax = plt.subplots(figsize=(12, 8))
            ax.scatter(ad[particle, 'particle_position_x'].to('cm'), ad[particle, 'particle_momentum_z'])
            ax.set_ylim(np.min(ad[particle, 'particle_momentum_z']),np.max(ad[particle, 'particle_momentum_z']))
            ax.minorticks_on()
            ax.grid(True)
            ax.grid(which='minor', linestyle=':', linewidth='0.5', color='black')
            ax.set_title(f"'{particle}' Momentum")
            ax.set_xlim(np.min(ad[particle, 'particle_position_x']),np.max(ad[particle, 'particle_position_x']))

            fig.savefig(f"fig1D_{particle}_uz_xsweep.png")
            print(f"Saved as fig1D_{particle}_uz_xsweep.png")


if __name__ == "__main__":
    plot_1d_postprocess()
