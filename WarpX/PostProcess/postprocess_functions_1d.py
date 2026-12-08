#!/usr/bin/env python3

import sys
import os

import pandas as pd 
import matplotlib.pyplot as plt
import yt
import numpy as np
from unyt import matplotlib_support
from openpmd_viewer import OpenPMDTimeSeries

def get_diag_prefixes(this_case_inputs = './warp_used_inputs'):
    diag_timeAveraged = 'none'
    diag_scraping = 'none'
    diag_full = 'none'

    try:
        # Get diagnostic names and species
        with open(this_case_inputs, 'r') as file:
            for line in file:
                processed_line = line.strip()
                if '.diag_type' in processed_line and 'TimeAveraged' in processed_line:
                    split_tmp = processed_line.split('.')
                    diag_timeAveraged = split_tmp[0]
                if '.diag_type' in processed_line and 'BoundaryScraping' in processed_line:
                    split_tmp = processed_line.split('.')
                    diag_scraping = split_tmp[0]
                if '.diag_type' in processed_line and 'Full' in processed_line:
                    split_tmp = processed_line.split('.')
                    diag_full = split_tmp[0]
    except FileNotFoundError:
        print(f"Error: The file '{this_case_inputs}' was not found.")
    except Exception as e:
        print(f"An error occurred: {e}")

    return diag_timeAveraged, diag_full, diag_scraping

def get_particles(input_file):
    particle_list = []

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

    return particle_list


def extract_scrape_data(input_file, diags_folder, output_file_name):
    data_out = {}

    # Get Particles
    particle_list = get_particles(input_file)

    boundary_loc = ['/particles_at_zhi', '/particles_at_zlo']
    bound_loc = ['zhi','zlo']

    min_length = 1e10

    for boundi in range(2):
        # First load zlo
        fn = diags_folder + boundary_loc[boundi]

        print(f"Opening {fn} Disgnostic")

        # Read Data
        try: 
            ts = OpenPMDTimeSeries(fn)
            
            times = ts.t
            min_length = min([min_length,len(times)])
            
            # Find time for each bulk iteration
            if len(times) <= 1:
                dt = times[0]
            else:
                dt = times[1]-times[0]

            for pari in range(len(particle_list)):
                ws=[] # holding array for particle weights each iteration
                wspt = [] # holding array for particle flux per iteration
                
                # Extract time information from each iteration
                try:
                    for it in ts.iterations:
                        [w,stepScraped] = ts.get_particle(var_list=['w','stepScraped'],species=particle_list[pari],iteration=it)

                        ws.append(w)
                        wspt.append(np.sum(w)/dt)

                    data_out[f"{bound_loc[boundi]}_{particle_list[pari]}"] = np.array(wspt)
                except Exception as e:
                    print(e)
        except Exception as e:
            print(e)

    # Cut down to latest time if there is an error in logging
    data_out['time'] = np.array(times[:min_length])
    for boundi in range(2):
        for pari in range(len(particle_list)):
            try:
                data_out[f"{bound_loc[boundi]}_{particle_list[pari]}"] = data_out[f"{bound_loc[boundi]}_{particle_list[pari]}"][:min_length]
            except Exception as e:
                print(e)

    df = pd.DataFrame(data_out)
    df.to_csv(f'{output_file_name}.csv', index=False)
    df.to_csv(f'{output_file_name}.txt', index=False)

def get_fields(input_file, diag_prefix):
    fields_list = []
    
    try:
        # Get diagnostic names and species
        with open(input_file, 'r') as file:
            for line in file:
                processed_line = line.strip()
                if f'{diag_prefix}.fields_to_plot' in processed_line:
                    split_tmp = processed_line.split('=')
                    split_tmp2 = split_tmp[-1].split()
                    fields_list = split_tmp2
                    break
    except FileNotFoundError:
        print(f"Error: The file '{input_file}' was not found.")
    except Exception as e:
        print(f"An error occurred: {e}")

    return fields_list

def extract_timeAveraged_field_data(input_file, diag_folder, diag_prefix, output_file_name, pnult_time_ave):
    data_out = {}

    # Get Fields
    fields_list = get_fields(input_file, diag_prefix)

    # List directories in diags and select newest and latest iteration
    diaglist = os.listdir(diag_folder)
    filteredList = []
    filteredNumb = []

    for s in diaglist:
        # Check if starts with diagnostics name (not some other file)
        if diag_prefix in s:
            # Check if old
            if "." not in s:
                filteredList.append(s)
                filteredNumb.append(float(s[4:]))

    # Select diags file to use
    sortedNumb = np.argsort(filteredList)

    #Might use second to last Time Averaged diagnostic as WARPX has/had a bug that impropoerly calculated the last one if the Time-Averaging Window goes past the end time
    if pnult_time_ave:
        idx = max([len(sortedNumb)-2,0]) #use only index if onbly one
        fn = diag_folder+filteredList[sortedNumb[idx]]
    else:
        fn = diag_folder+filteredList[sortedNumb[-1]]

    print('Processing Newest Diagnostics: '+ fn)
    
    ds = yt.load(fn)
    ax = 0  # take a line cut along the x axis

    # cutting through the y0,z0 such that we hit the max density
    ray = ds.ortho_ray(ax, (0, 0))

    # Sort the ray values by 'x' so there are no discontinuities
    # in the line plot
    srt = np.argsort(ray["index", "x"])
    ray["x"].name = "X-Axis"

    ad = ds.all_data()

    for field in fields_list:
        ray[field].name = field

        data_out[f'{field}'] = ray[field][srt]

    data_out['x'] = ray["x"][srt].to('m')

    df = pd.DataFrame(data_out)
    df.to_csv(f'{output_file_name}.csv', index=False)
    df.to_csv(f'{output_file_name}.txt', index=False)


def extract_vel_data(input_file, diag_folder, diag_prefix, output_file_name):
    data_out = {}

    # Get particles
    particle_list = get_particles(input_file)

    # List directories in diags and select newest and latest iteration
    diaglist = os.listdir(diag_folder)
    filteredList = []
    filteredNumb = []

    for s in diaglist:
        # Check if starts with diagnostics name (not some other file)
        if diag_prefix in s:
            # Check if old
            if "." not in s:
                filteredList.append(s)
                filteredNumb.append(float(s[4:]))

    # Select diags file to use
    sortedNumb = np.argsort(filteredList)
    fn = diag_folder+filteredList[sortedNumb[-1]]

    print('Processing Newest Diagnostics: '+ fn)

    try:
        ds = yt.load(fn)
    except Exception as e:
        fn = diag_folder+filteredList[sortedNumb[-2]]
        ds = yt.load(fn)

    ax = 0  # take a line cut along the x axis

    # cutting through the y0,z0 such that we hit the max density
    ray = ds.ortho_ray(ax, (0, 0))

    # Sort the ray values by 'x' so there are no discontinuities
    # in the line plot
    srt = np.argsort(ray["index", "x"])
    ray["x"].name = "X-Axis"

    ad = ds.all_data()
    data_out['x'] = ray["x"][srt].to('m')

    # Cycle through particle list and calculate average momentum
    for pari in range(len(particle_list)):
        try:
            momentums = ad[particle_list[pari], 'particle_momentum_z']
            positions = ad[particle_list[pari], "particle_position_x"]
            #m_this = ad[particle_list[pari], 'particle_mass']
            
            ave_vel = np.zeros(len(data_out['x']))
            ave_speed = np.zeros(len(data_out['x']))
            # Cycle over x-axis and get centered mean
            for i in range(len(data_out['x'])):
                if i == 0:
                    indexs = (positions > data_out['x'][0]) & (positions < data_out['x'][1]/2)
                    width = data_out['x'][1]/2 
                elif i == len(data_out['x'])-1:
                    indexs = (positions > data_out['x'][-1]) & (positions < (data_out['x'][-1] - data_out['x'][1]/2))
                    width = data_out['x'][1]/2 
                else:
                    indexs = (positions > data_out['x'][i]) & (positions < data_out['x'][i+1])
                    width = data_out['x'][1] 
                ave_vel[i] = np.sum(momentums[indexs])/np.sum(indexs)
                ave_speed[i] = np.sum(np.abs(momentums[indexs]))/np.sum(indexs)

            data_out[f"{particle_list[pari]}_vel_mean"] = ave_vel
            data_out[f"{particle_list[pari]}_spd_mean"] = ave_speed
        except Exception as e:
            print(e)
            
    df = pd.DataFrame(data_out)
    df.to_csv(f'{output_file_name}.csv', index=False)
    df.to_csv(f'{output_file_name}.txt', index=False)

    if False:
        # Cycle through particle list and calculate average momentum
        for pari in range(len(particle_list)):
            #try:
                mom_data = {}
                momentums = ad[particle_list[pari], 'particle_momentum_z']
                positions = ad[particle_list[pari], "particle_position_x"]
                weight = ad[particle_list[pari], "particle_weight"]
    
                mom_data["momentums"] = momentums
                mom_data["positions"] = positions
                mom_data["weight"] = weight

                df = pd.DataFrame(mom_data)
                df.to_csv(f'{output_file_name}_{particle_list[pari]}.txt', index=False)
            #except Exception as e:
               # print(e)


def plot_particle_data(input_file, diag_folder, diag_prefix, output_file_name):
    # Get particles
    particle_list = get_particles(input_file)

    # List directories in diags and select newest and latest iteration
    diaglist = os.listdir(diag_folder)
    filteredList = []
    filteredNumb = []

    for s in diaglist:
        # Check if starts with diagnostics name (not some other file)
        if diag_prefix in s:
            # Check if old
            if "." not in s:
                filteredList.append(s)
                filteredNumb.append(float(s[4:]))

    # Select diags file to use
    sortedNumb = np.argsort(filteredList)
    fn = diag_folder+filteredList[sortedNumb[-1]]

    print('Processing Newest Diagnostics: '+ fn)

    try:
        ds = yt.load(fn)
    except Exception as e:
        fn = diag_folder+filteredList[sortedNumb[-2]]
        ds = yt.load(fn)

    ax = 0  # take a line cut along the x axis

    # cutting through the y0,z0 such that we hit the max density
    ray = ds.ortho_ray(ax, (0, 0))

    # Sort the ray values by 'x' so there are no discontinuities
    # in the line plot
    srt = np.argsort(ray["index", "x"])
    ray["x"].name = "X-Axis"

    ad = ds.all_data()

    # Cycle through particle list and calculate average momentum

    with matplotlib_support:    
        for particle in particle_list:
            try:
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
        
                fig.savefig(f"{output_file_name}_{particle}_uz_xsweep.png")
                plt.close(fig)
                print(f"Saved as {output_file_name}_{particle}_uz_xsweep.png")
            except Exception as e:
                print(e)


def plot_field_data(input_file, diag_folder, diag_prefix, output_file_name, pnult):
    # Get Fields
    fields_list = get_fields(input_file, diag_prefix)

    # List directories in diags and select newest and latest iteration
    diaglist = os.listdir(diag_folder)
    filteredList = []
    filteredNumb = []

    for s in diaglist:
        # Check if starts with diagnostics name (not some other file)
        if diag_prefix in s:
            # Check if old
            if "." not in s:
                filteredList.append(s)
                filteredNumb.append(float(s[4:]))

    # Select diags file to use
    sortedNumb = np.argsort(filteredList)

    #Might use second to last diagnostic as WARPX has/had a bug that impropoerly calculated the last one if the Time-Averaging Window goes past the end time
    if pnult:
        idx = max([len(sortedNumb)-2,0]) #use only index if onbly one
        fn = diag_folder+filteredList[sortedNumb[idx]]
    else:
        fn = diag_folder+filteredList[sortedNumb[-1]]

    print('Processing Newest Diagnostics: '+ fn)
    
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
        for field in fields_list:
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

            fig.savefig(f"{output_file_name}_{field}_xsweep.png")
            plt.close(fig)
            print(f"Saved as {output_file_name}_{field}_xsweep.png")


def plot_scrape_data(input_file, diags_folder, output_file_name):
    # Get Particles
    particle_list = get_particles(input_file)

    boundary_loc = ['/particles_at_zhi', '/particles_at_zlo']
    bound_loc = ['zhi','zlo']

    min_length = 1e10

    for boundi in range(2):
        # First load zlo
        fn = diags_folder + boundary_loc[boundi]

        print(f"Opening {fn} Disgnostic")

        # Read Data
        try: 
            ts = OpenPMDTimeSeries(fn)
            
            times = ts.t
            min_length = min([min_length,len(times)])
            
            # Find time for each bulk iteration
            if len(times) <= 1:
                dt = times[0]
            else:
                dt = times[1]-times[0]

            for pari in range(len(particle_list)):
                ws=[] # holding array for particle weights each iteration
                wspt = [] # holding array for particle flux per iteration
                
                # Extract time information from each iteration
                try:
                    for it in ts.iterations:
                        [w,stepScraped] = ts.get_particle(var_list=['w','stepScraped'],species=particle_list[pari],iteration=it)

                        ws.append(w)
                        wspt.append(np.sum(w)/dt)
                        
                    # Plot rate information
                    fig, ax = plt.subplots()
                    ax.scatter(times,wspt)
                    ax.minorticks_on()
                    ax.grid(True)
                    ax.grid(which='minor', linestyle=':', linewidth='0.5', color='black')
                    ax.set_title(f"'{particle_list[pari]}' Particle Flux Through Boundary")
                    plt.xlabel("Time (seconds)")
                    plt.ylabel("Particle Flux [#/s]")
                            
                    fig.savefig(f"{output_file_name}_flux_{bound_loc[boundi]}_{particle_list[pari]}.png")
                    plt.close(fig)
                except Exception as e:
                    print(e)
        except Exception as e:
            print(e)