import tgmath, math

import argparse

from PIL import Image, ImageDraw, ImageFont

import config

class Data:
	def __init__(self, points, x_title=None, y_title=None):
		self.points = points
		self.x_title = x_title
		self.y_title = y_title


	def calculate_viewport(self, config):

		lower = tgmath.vec(0, 0)
		upper = tgmath.vec(0, 0)

		min_x, max_x = None, None
		min_y, max_y = None, None
		for point in self.points:
			if min_x is None or point.x < min_x: min_x = point.x
			if min_y is None or point.y < min_y: min_y = point.y
			if max_x is None or point.x > max_x: max_x = point.x
			if max_y is None or point.y > max_y: max_y = point.y

		_range = tgmath.vec(
			max_x - min_x,
			max_y - min_y
		)

		if not config.axes.x.fixed_origin:
			lower.x = min_x - _range.x * config.axes.x.viewport_padding
			upper.x = max_x + _range.x * config.axes.x.viewport_padding
		else:
			lower.x = 0
			upper.x = max_x + max_x * config.axes.x.viewport_padding

		if not config.axes.y.fixed_origin:
			lower.y = min_y - _range.y * config.axes.y.viewport_padding
			upper.y = max_y + _range.y * config.axes.y.viewport_padding
		else:
			lower.y = 0
			upper.y = max_y + max_y * config.axes.y.viewport_padding

		return [lower, upper]

	def calculate_grid_size(self, config, viewport):

		scale = tgmath.vec(
			(config.graph_region.upper.x - config.graph_region.lower.x) / (viewport[1].x - viewport[0].x),
			(config.graph_region.upper.y - config.graph_region.lower.y) / (viewport[1].y - viewport[0].y)
		)

		## target onscreen gridsize = 100
		## onscreengridsize = gridsize * scale

		## calculate order of magnitude
		## log(target / scale, 10)
		
		## Test multiples of 1, 2, 4, 5 and find the closest to target


		power = tgmath.vec(
			tgmath.floor(math.log(config.grid.target_grid_size.x / scale.x, 10)),
			tgmath.floor(math.log(config.grid.target_grid_size.y / scale.y, 10))
		)

		multiples = [1, 2, 4, 5]

		closest_x_value = None
		closest_x_size = None
		for i in multiples:
			## i * 10^power * scale
			x_size = i * 10**power.x
			on_screen_size = x_size * scale.x
			if closest_x_value is None or abs(on_screen_size - config.grid.target_grid_size.x) < closest_x_value:
				closest_x_value = abs(on_screen_size - config.grid.target_grid_size.x)
				closest_x_size = x_size

		closest_y_value = None
		closest_y_size = None
		for i in multiples:
			## i * 10^power * scale
			y_size = i * 10**power.y
			on_screen_size = y_size * scale.y
			if closest_y_value is None or abs(on_screen_size - config.grid.target_grid_size.y) < closest_y_value:
				closest_y_value = abs(on_screen_size - config.grid.target_grid_size.y)
				closest_y_size = y_size

		#print(f"grid_size: {tgmath.vec(closest_x_size, closest_y_size)}")
		return tgmath.vec(closest_x_size, closest_y_size), power

	def calcualte_linear_regression(self, config):
		...

	@staticmethod
	def load_csv(filename, delimiter=","):

		with open(filename, "r") as f:
			line = f.readline()
			spl = line.split(delimiter)
			if len(spl) < 2: raise ValueError("CSV file must contain at least 2 columns.")

			points = []
			if spl[0].replace(".", "").isdigit() and spl[1].replace(".", "").isdigit():
				x_title = None
				y_title = None
				points.append(tgmath.vec(float(spl[0]), float(spl[1])))
			else:
				x_title = spl[0].strip()
				y_title = spl[1].strip().replace("\n", "")

			while line != "":
				line = f.readline()
				if line == "": continue

				spl = line.split(delimiter)
				try:
					points.append(tgmath.vec(float(spl[0]), float(spl[1])))
				except ValueError:
					raise ValueError(f"All values after titles must be float or integer. Offending line: {repr(line)}")
		return Data(points, x_title, y_title)

	@staticmethod
	def load_pasted_data(data, delimiter=" "):

		spl = [float(v) for v in data.split(delimiter) if v.replace(".", "").isdigit()] ## Discard strings
		i = 0
		points = []
		for i in range(0, len(spl), 2):
			points.append(tgmath.vec(spl[i], spl[i+1]))

		return Data(points)



class Plotter:

	def __init__(self, data):


		self.config = config.Config()
		self.data = data

		if self.data.x_title is None: self.data.x_title = self.config.axes.x.default_title
		if self.data.y_title is None: self.data.y_title = self.config.axes.y.default_title

		self.viewport = self.data.calculate_viewport(self.config)
		self.grid_spacing, power = self.data.calculate_grid_size(self.config, self.viewport)

		self.config.axes.x.multiplier = 10**(power.x // 3 * 3)
		self.config.axes.y.multiplier = 10**(power.y // 3 * 3)

		self.axes_font = ImageFont.truetype(self.config.axes.number_text.font, self.config.axes.number_text.size)
		self.title_font = ImageFont.truetype(self.config.axes.title_text.font, self.config.axes.title_text.size)


	def generate(self, output):
		
		img = Image.new("RGB", self.config.resolution.vec, tuple(self.config.bg_colour))
		self.draw = ImageDraw.Draw(img)


		if self.config.grid.show:

			x = tgmath.ceil(self.inverse_transform_position(self.config.graph_region.lower).x / self.grid_spacing.x) * self.grid_spacing.x
			while x < self.viewport[1].x:
				dp = self.transform_position(tgmath.vec(x, 0))
				self.draw.line((
					dp.x, self.config.graph_region.lower.y, dp.x, self.config.graph_region.upper.y),
					fill=self.config.grid.colour,
					width=self.config.grid.width
				)
				x += self.grid_spacing.x

			y = tgmath.ceil(self.inverse_transform_position(self.config.graph_region.upper).y / self.grid_spacing.y) * self.grid_spacing.y
			while y < self.viewport[1].y:
				dp = self.transform_position(tgmath.vec(0, y))
				self.draw.line((
					self.config.graph_region.lower.x, dp.y, self.config.graph_region.upper.x, dp.y),
					fill=self.config.grid.colour,
					width=self.config.grid.width
				)
				y += self.grid_spacing.y

		if self.config.border.show:
			self.draw.line((
				*self.config.graph_region.lower.vec,
				self.config.graph_region.upper.x, self.config.graph_region.lower.y),
				fill=self.config.border.colour,
				width=self.config.border.width
			)
			self.draw.line((
				*self.config.graph_region.upper.vec,
				self.config.graph_region.upper.x, self.config.graph_region.lower.y),
				fill=self.config.border.colour,
				width=self.config.border.width
			)

		## Axes

		'''
			Y Axis
		'''

		self.draw.line((
			self.config.graph_region.lower.x, self.config.graph_region.upper.y,
			*self.config.graph_region.lower.vec),
			fill=self.config.axes.colour,
			width=self.config.axes.width
		) ## Line at x=0

		y = tgmath.ceil(self.inverse_transform_position(self.config.graph_region.upper).y / self.grid_spacing.y) * self.grid_spacing.y
		max_text_width = 0 ## Keep track of the width of the number text
		while y <= self.viewport[1].y:
			dp = self.transform_position(tgmath.vec(0, y)) ## Transform y position
			self.draw.line((
				self.config.graph_region.lower.x, dp.y,
				self.config.graph_region.lower.x - self.config.axes.tick_size, dp.y),
				fill=self.config.axes.colour,
				width=self.config.axes.tick_width
			) ## Draw tick mark

			number_text = self.format_number(y / self.config.axes.y.multiplier, self.config.axes.y.decimal_places)
			self.draw.text((
				self.config.graph_region.lower.x - self.config.axes.tick_size*1.2, dp.y),
				number_text, ## Format the number at some point
				fill=self.config.axes.number_text.colour,
				align="right", anchor="rm",
				font=self.axes_font
			) ## Draw number

			width = self.axes_font.getbbox(number_text)[2]
			max_text_width = max_text_width if width < max_text_width else width ## Max width tracking

			y += self.grid_spacing.y ## Increase y position


		## Y Axis title (requires ability to rotate)

		title_text = self.data.y_title
		if self.config.axes.y.multiplier != 1: title_text += self.config.axes.y.multiplier_text.replace("{stdform}", self.std_form_suffix(self.config.axes.y.multiplier))
		
		size = tgmath.vec(*self.title_font.getbbox(title_text)[2:4], _type=int) ## Get size of title text
		txt = Image.new("RGBA", size.vec) ## Create new image with that size
		txt_draw = ImageDraw.Draw(txt)
		txt_draw.text(
			(0, 0), title_text,
			fill=self.config.axes.title_text.colour,
			align="centre", anchor="la",
			font=self.title_font
		) ## Draw text onto new image
		if self.config.axes.y.rotate_title:
			txt = txt.rotate(90, expand=1) ## Rotate image if required

		img.paste(
			txt,
			(self.config.graph_region.lower.x - self.config.axes.tick_size * 2 - max_text_width - txt.size[0],
			(self.config.graph_region.upper.y + self.config.graph_region.lower.y) // 2 - txt.size[1] // 2),
		txt) ## Paste text image onto main image


		
		'''
			X Axis
		'''

		self.draw.line((
			self.config.graph_region.lower.x, self.config.graph_region.upper.y,
			*self.config.graph_region.upper.vec),
			fill=self.config.axes.colour,
			width=self.config.axes.width
		) ## Draw line at y=0

		x = tgmath.ceil(self.inverse_transform_position(self.config.graph_region.lower).x / self.grid_spacing.x) * self.grid_spacing.x
		max_text_height = 0 ## Keep track of max text height
		while x <= self.viewport[1].x:
			dp = self.transform_position(tgmath.vec(x, 0))
			self.draw.line((
				dp.x, self.config.graph_region.upper.y,
				dp.x, self.config.graph_region.upper.y + self.config.axes.tick_size),
				fill=self.config.axes.colour,
				width=self.config.axes.tick_width
			) ## Draw tick mark

			number_text = self.format_number(x / self.config.axes.x.multiplier, self.config.axes.x.decimal_places)
			self.draw.text((
				dp.x, self.config.graph_region.upper.y + self.config.axes.tick_size*1.2),
				number_text, ## Format the number at some point
				fill=self.config.axes.number_text.colour,
				align="centre", anchor="ma",
				font=self.axes_font
			) ## Draw number

			height = self.axes_font.getbbox(number_text)[3]
			max_text_height = max_text_height if height < max_text_height else height

			x += self.grid_spacing.x ## Increase x position

		title_text = self.data.x_title
		if self.config.axes.x.multiplier != 1: title_text += self.config.axes.x.multiplier_text.replace("{stdform}", self.std_form_suffix(self.config.axes.x.multiplier))
		
		self.draw.text(
			((self.config.graph_region.upper.x + self.config.graph_region.lower.x) / 2,
			self.config.graph_region.upper.y + self.config.axes.tick_size * 2 + max_text_height),
			title_text,
			fill=self.config.axes.title_text.colour,
			align="centre", anchor="ma",
			font=self.title_font
		) ## Draw title



		'''
			Draw points
		'''
		for point in self.data.points:
			self.draw_point(point)


		## Save image
		img.save(output)


	def draw_point(self, point):

		position = self.transform_position(point)
		if position.x < self.config.graph_region.lower.x or position.y < self.config.graph_region.lower.y or position.x > self.config.graph_region.upper.x or position.y > self.config.graph_region.upper.y:
			return

		if self.config.points.style == "cross":
			self.draw.line((
				position.x - self.config.points.size, position.y - self.config.points.size,
				position.x + self.config.points.size, position.y + self.config.points.size),
				fill=self.config.points.colour
			)

			self.draw.line((
				position.x - self.config.points.size, position.y + self.config.points.size,
				position.x + self.config.points.size, position.y - self.config.points.size),
				fill=self.config.points.colour
			)
		elif self.config.points.style == "circle":
			self.draw.circle(position.vec, self.config.points.size,
				outline=self.config.points.colour)


	def format_number(self, number, decimal_places):
		if decimal_places <= 0: return str(int(round(number, 0)))

		string = str(round(number, decimal_places))
		return string + "0"*(decimal_places - len(string[string.index(".")+1:]))

	def std_form_suffix(self, number):
		superscript_numbers = [
			0x2070, 0x00B9, 0x00B2, 0x00B3, 0x2074,
			0x2075, 0x2076, 0x2077, 0x2078, 0x2079,
			0x207B
		]
		power = int(round(math.log(number, 10)))
		superscript = "".join([chr(superscript_numbers[int(c if c != "-" else 10)]) for c in str(power)])
		return f"×10{superscript}"

	def transform_position(self, graphspace_position):
		scale = tgmath.vec(
			(self.config.graph_region.upper.x - self.config.graph_region.lower.x) / (self.viewport[1].x - self.viewport[0].x),
			(self.config.graph_region.upper.y - self.config.graph_region.lower.y) / (self.viewport[1].y - self.viewport[0].y)
		)
		return tgmath.vec(
			(graphspace_position.x - self.viewport[0].x) * scale.x + self.config.graph_region.lower.x,
			self.config.graph_region.upper.y - (graphspace_position.y - self.viewport[0].y) * scale.y
		)

	def inverse_transform_position(self, screenspace_position):
		scale = tgmath.vec(
			(self.config.graph_region.upper.x - self.config.graph_region.lower.x) / (self.viewport[1].x - self.viewport[0].x),
			(self.config.graph_region.upper.y - self.config.graph_region.lower.y) / (self.viewport[1].y - self.viewport[0].y)
		)
		return tgmath.vec(
			(screenspace_position.x - self.config.graph_region.lower.x) / scale.x + self.viewport[0].x,
			(self.config.graph_region.upper.y - screenspace_position.y) / scale.y + self.viewport[0].y
		)


if "__main__" in __name__:
	parser = argparse.ArgumentParser(
		prog="GraphPlotter", description="Plots graphs from a sample of data.",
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