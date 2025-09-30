# TGGraph
by hardthingphantom

A fairly basic graph plotter for mostly my own use. Has options for plotting cartesian or parametric lines, as well as recorded data from CSV files or copied directly from spreadsheets.
Can either be used one the command line, or for more features can be imported and more details can be customised.

#### Command line
```
usage: python3 -m tggraph [-h] [-c CSV] [-p PASTE] [--xtitle XTITLE] [--ytitle YTITLE]
                    output

Plots graphs from a sample of data.

positional arguments:
  output                Output image filename

options:
  -h, --help            show this help message and exit
  -c CSV, --csv CSV     Loads data from a csv file
  -p PASTE, --paste PASTE
                        Parses data directly from a string copied from Excel or any
                        similar program. NOTE: this discards the titles, and they will
                        need to be added manually.
  --xtitle XTITLE       Overrides the x axis title.
  --ytitle YTITLE       Overrides the y axis title.
```
*Note: currently the command line mode can only plot data points, not lines. For more uses, create a generate python file instead.


#### Generator files
Importing the package has several benefits, allowing for multiple sets of data, labels, fixing the viewport and more.

**TODO: add documentation**
