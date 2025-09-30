from tggraph import *
import argparse

parser = argparse.ArgumentParser(
	prog="tggraph", description="Plots graphs from a sample of data.",
	epilog=":3"
)

parser.add_argument("-c", "--csv", help="Loads data from a csv file")
parser.add_argument("-p", "--paste", help="Parses data directly from a string copied from Excel or any similar program. NOTE: this discards the titles, and they will need to be added manually.")
parser.add_argument("output", help="Output image filename")

parser.add_argument("--xtitle", help="Overrides the x axis title.")
parser.add_argument("--ytitle", help="Overrides the y axis title.")

args = parser.parse_args()

data = Data([])
if args.csv is not None:
	data = Data.load_csv(args.csv)

elif args.paste is not None:
	data = Data.load_pasted_data(args.paste)

if args.xtitle is not None: data.x_title = args.xtitle
if args.ytitle is not None: data.y_title = args.ytitle

plotter = Plotter(data)
plotter.generate(args.output)