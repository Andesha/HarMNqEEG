#!/bin/bash

#HarMNqEEG.sh v1.0.0
#author:Eng. Tania Perez Ramirez << tperezdevelopment@gmail.com >> Cuban Center for Neurosciences
#Montreal Institute and Cuban Center for Neuroscience

set -u
set -e

function usage {
    echo $0 [--generate_cross_spectra] --raw_data_path [raw_data_path] --subjects_metadata [subjects_metadata] [--log] [--riemlogm] --batch_correction [batch_correction] [--FFT_coefs] [--Mean_Age_Cross] --outputFolder_path [outputFolder_path]
	

}



 function die {
     echo $*
     exit 1
 }
 

# Initializes default values for flags
generate_cross_spectra=0; subjects_metadata=""; log=0; riemlogm=0; batch_correction=0; FFT_coefs=0;  Mean_Age_Cross=0;  outputFolder_path=$(pwd)/HarMNqEEG_Outputs;
 


while [ $# != 0 ]
do
    case $1 in    
		"--generate_cross_spectra")
            generate_cross_spectra=1            
            shift
            ;;	
		"--raw_data_path")
            raw_data_path=$2
            shift
            shift
            ;;		
		"--subjects_metadata")
            subjects_metadata=$2
            shift
            shift
            ;;		
		"--log")
            log=1
            shift
            ;;	
		"--riemlogm")
            riemlogm=1
            shift
            ;;	
		"--batch_correction")
            batch_correction=$2
			shift
            shift
            ;;				
			
		"--FFT_coefs")
            FFT_coefs=1
            shift
            ;;	
		"--Mean_Age_Cross")
            Mean_Age_Cross=1
            shift
            ;;		
		"--outputFolder_path")
            outputFolder_path=$2
            shift
            shift
            ;;		
         *)
            usage
            die "Unsupported option: $1"
    esac
done

#check the files inputs
if [ -z "$subjects_metadata" ] #if is empty
then
echo HarMNqEEG ${generate_cross_spectra} ${raw_data_path} "" "${log} ${riemlogm}"  ${batch_correction} "${FFT_coefs} ${Mean_Age_Cross}"  ${outputFolder_path}     
HarMNqEEG ${generate_cross_spectra} ${raw_data_path} "" "${log} ${riemlogm}"  ${batch_correction} "${FFT_coefs} ${Mean_Age_Cross}"  ${outputFolder_path}
 
else
echo HarMNqEEG ${generate_cross_spectra} ${raw_data_path} ${subjects_metadata} "${log} ${riemlogm}"  ${batch_correction} "${FFT_coefs} ${Mean_Age_Cross}"  ${outputFolder_path}
     
HarMNqEEG ${generate_cross_spectra} ${raw_data_path} ${subjects_metadata} "${log} ${riemlogm}"  ${batch_correction} "${FFT_coefs} ${Mean_Age_Cross}"  ${outputFolder_path}

 fi
 
