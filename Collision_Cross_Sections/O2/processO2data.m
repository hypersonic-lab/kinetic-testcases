% "The cross-section file must have exactly 2 columns of data, the first
% containing energies in eV and the second the corresponding cross-section
% in . The energy column should represent the kinetic energy of the
% center-of-mass frame. The energy values in this column must be in
% strictly increasing order."
% [WarpXDoc](https://warpx.readthedocs.io/en/latest/usage/parameters.html#collision_name-.-scattering_process-_cross_section)

max_eV = 15;

figure
%% Electron Scat

% data is [ev] x 1E-16 [cm^2] = 1E-20[m^2]
raw_data = readmatrix("02_electron_scat_raw.csv");
npoints = size(raw_data,1);

scaled_data = raw_data;
scaled_data(:,2) = scaled_data(:,2)*1E-20;

out_data = zeros(npoints*2,2);

out_data(:,1) = linspace(scaled_data(1,1),min(scaled_data(end,1),max_eV),npoints*2);
out_data(:,2) = interp1(scaled_data(:,1),scaled_data(:,2),out_data(:,1));

writematrix(out_data,'O2_electron_scattering_total.dat','Delimiter',' ')
semilogy(out_data(:,1),out_data(:,2),'DisplayName','O2 Electron Scattering')
hold on

%% Ion MEX

% data is [ev] x [m^2]
raw_data = readmatrix("02_MEX_raw.csv");
npoints = size(raw_data,1);

scaled_data = raw_data;

out_data = zeros(npoints*2,2);

out_data(:,1) = linspace(scaled_data(1,1),min(scaled_data(end,1),max_eV),npoints*2);
out_data(:,2) = interp1(scaled_data(:,1),scaled_data(:,2),out_data(:,1));

writematrix(out_data,'O2_momentum_exchange.dat','Delimiter',' ')
semilogy(out_data(:,1),out_data(:,2))

%% Ion MEX

% data is [ev] x [m^2]
raw_data = readmatrix("O2_CEX_raw.csv");
npoints = size(raw_data,1);

scaled_data = raw_data;

out_data = zeros(npoints*2,2);

out_data(:,1) = linspace(scaled_data(1,1),min(scaled_data(end,1),max_eV),npoints*2);
out_data(:,2) = interp1(scaled_data(:,1),scaled_data(:,2),out_data(:,1));

writematrix(out_data,'O2_charge_exchange.dat','Delimiter',' ')
semilogy(out_data(:,1),out_data(:,2))

%% Ion Electron DR

% data is [ev] x 1E-16 [eVcm^2] = 1E-20[eVm^2]
raw_data_1 = readmatrix("O2_DR_raw_small.csv");
raw_data_2 = readmatrix("O2_DR_raw_large.csv");
raw_data = [raw_data_1;raw_data_2];
npoints = size(raw_data,1);

scaled_data = raw_data;
scaled_data(:,2) = scaled_data(:,2)*1E-20./scaled_data(:,1);

[~, ia] = unique(scaled_data(:, 1), 'stable');
scaled_data = scaled_data(ia, :);


out_data = zeros(npoints*2,2);

out_data(:,1) = linspace(scaled_data(find(scaled_data(:,1)>0,1,'first'),1),min(scaled_data(end,1),max_eV),npoints*2);
out_data(:,2) = interp1(scaled_data(:,1),scaled_data(:,2),out_data(:,1));

writematrix(out_data,'O2_ion_electron_diss_recombination.dat','Delimiter',' ')
semilogy(out_data(:,1),out_data(:,2))
xlim([0,10])

