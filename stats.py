from parser import EPDBFile
import os
import argparse
import sys

def main():
    parser = argparse.ArgumentParser(description="Get LSPRO case statistics.")

    # Positional arguments
    parser.add_argument('source', help="Source folder to analyze")

    args = parser.parse_args()

    # Try to load the epdb file
    epdb_filename = os.path.join(args.source, 'Patient.epdb')
    try:
        epdb = EPDBFile.parse_file(epdb_filename)
    
    except (FileNotFoundError, ConstError):
        print('Error: invalid case folder or EPDB file.')
        sys.exit(1)
    
    # Get statistics
    # Ablation stats
    stats = epdb.ablation_stats()
    
    # Procedure duration
    stats['procedure_duration'] = epdb.procedure_duration()

    print(stats)

if __name__ == "__main__":
    main()
