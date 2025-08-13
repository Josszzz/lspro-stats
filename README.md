# lspro-stats
This package contains a python program to read and analyse LabSystem Pro records.

## Usage
Start by installing the `constructs` package (only strict dependency) using pip.
If you want to estimate procedure duration, `scikit-learn` will also be necessary (clustering algorithms).

```
pip install constructs
pip install scikit-learn
```

Then launch the software
```
python stats.py 'path\to\source\folder'
```

## Options
View all available options using the `--help` command:
```
python stats.py --help
```