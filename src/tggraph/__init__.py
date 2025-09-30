'''
TODO:
	- Logarithms
	- Error bars
	- Line of best fit (linear + polynomial?)
	- Outlier detection?


'''


import os

import math
import tgmath

from PIL import Image, ImageDraw, ImageFont

import tggraph.config


class Data:
	def __init__(self, plot_type, points, x_title=None, y_title=None):
		self.plot_type = plot_type

		self.points = points
		self.x_title = x_title
		self.y_title = y_title

		self.colour = None
		self.width = None
		self.point_size = None


class ScatterPlot(Data):
	def __init__(self, points, x_title=None, y_title=None):
		super().__init__("scatterplot", points, x_title, y_title)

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
		return ScatterPlot(points, x_title, y_title)

	@staticmethod
	def load_pasted_data(data, delimiter=" "):

		points = []
		if "\t" in data and "\n" in data:
			lines = data.split("\n")
			x_title = lines[0].split("\t")[0]
			y_title = lines[0].split("\t")[1]

			for line in lines:
				spl = [float(v) for v in line.split("\t") if v.replace(".", "").replace("-", "").isdigit()]
				if len(spl) >= 2:
					points.append(tgmath.vec(spl[0], spl[1]))

		else:
			data = data.replace("\n", " ").replace("\t", " ")
			spl = [float(v) for v in data.split(delimiter) if v.replace(".", "").replace("-", "").isdigit()] ## Discard strings
			i = 0
			for i in range(0, len(spl), 2):
				points.append(tgmath.vec(spl[i], spl[i+1]))

		return ScatterPlot(points)


class LinePlot(Data):

	def __init__(self, points, x_title, y_title):
		super().__init__("lineplot", points, x_title, y_title)


	@staticmethod
	def map_function(func, start, stop, segments=100, invert_axes=False, x_title=None, y_title=None):

		step = (stop - start) / segments
		points = []
		for i in range(segments+1):
			v = start+step*i
			try:
				q = func(v)
			except Exception:
				q = None
			if q is None: continue
			if not invert_axes:
				points.append(tgmath.vec(v, q))
			else:
				points.append(tgmath.vec(q, v))

		return LinePlot(points, x_title, y_title)


class Label:
	def __init__(self, text, pos, anchor=None, align=None, colour=None, font=None, abs_pos=False):
		self.text = text
		self.pos = pos
		self.anchor = anchor
		self.align = align
		self.colour = colour
		self.font = font
		self.abs_pos = abs_pos

	def draw(self, plotter):
		draw = plotter.draw

		font = plotter.label_font if self.font is None else self.font
		colour = plotter.config.labels.colour if self.colour is None else self.colour
		align = plotter.config.labels.align if self.align is None else self.align
		anchor = plotter.config.labels.anchor if self.anchor is None else self.anchor

		if not self.abs_pos:
			pos = plotter.transform_position(self.pos)
		else:
			pos = self.pos

		draw.text(
			pos.vec,
			self.text,
			fill=colour,
			align=align,
			anchor=anchor,
			font=font
		)


class Plotter:

	DEFAULT_CONFIG_PATH = "default_config.json"
	def __init__(self, config_path=None):

		if config_path is None:
			config_path = os.path.dirname(os.path.realpath(__file__)) + "/" + Plotter.DEFAULT_CONFIG_PATH

		self.config = config.Config(config_path)
		self.datas = []
		self.labels = []

		self.x_title = self.config.axes.x.default_title
		self.y_title = self.config.axes.y.default_title

		self.x_log_base = 1
		self.y_log_base = 1

		self.fixed_viewport = [None, None]

		self.axes_font = ImageFont.truetype(self.config.axes.number_text.font, self.config.axes.number_text.size)
		self.title_font = ImageFont.truetype(self.config.axes.title_text.font, self.config.axes.title_text.size)
		self.label_font = ImageFont.truetype(self.config.labels.font, self.config.labels.size)


	def add_data(self, data):
		self.datas.append(data)

		if self.x_title == self.config.axes.x.default_title and data.x_title is not None: self.x_title = data.x_title
		if self.y_title == self.config.axes.y.default_title and data.y_title is not None: self.y_title = data.y_title

	def add_label(self, label):
		self.labels.append(label)

	def calculate_viewport(self):

		all_points = []
		for data in self.datas:
			all_points += data.points

		lower = tgmath.vec(0, 0)
		upper = tgmath.vec(0, 0)

		min_x, max_x = None, None
		min_y, max_y = None, None
		for point in all_points:
			if min_x is None or point.x < min_x: min_x = point.x
			if min_y is None or point.y < min_y: min_y = point.y
			if max_x is None or point.x > max_x: max_x = point.x
			if max_y is None or point.y > max_y: max_y = point.y

		_range = tgmath.vec(
			max_x - min_x,
			max_y - min_y
		)

		if not self.config.axes.x.fixed_origin:
			lower.x = min_x - _range.x * self.config.axes.x.viewport_padding
			upper.x = max_x + _range.x * self.config.axes.x.viewport_padding
		else:
			lower.x = 0
			upper.x = max_x + max_x * self.config.axes.x.viewport_padding

		if not self.config.axes.y.fixed_origin:
			lower.y = min_y - _range.y * self.config.axes.y.viewport_padding
			upper.y = max_y + _range.y * self.config.axes.y.viewport_padding
		else:
			lower.y = 0
			upper.y = max_y + max_y * self.config.axes.y.viewport_padding

		return [lower, upper]

	def calculate_grid_size(self):

		scale = tgmath.vec(
			(self.config.graph_region.upper.x - self.config.graph_region.lower.x) / (self.viewport[1].x - self.viewport[0].x),
			(self.config.graph_region.upper.y - self.config.graph_region.lower.y) / (self.viewport[1].y - self.viewport[0].y)
		)

		## target onscreen gridsize = 100
		## onscreengridsize = gridsize * scale

		## calculate order of magnitude
		## log(target / scale, 10)
		
		## Test multiples of 1, 2, 4, 5 and find the closest to target


		power = tgmath.vec(
			tgmath.floor(math.log(self.config.grid.target_grid_size.x / scale.x, 10)),
			tgmath.floor(math.log(self.config.grid.target_grid_size.y / scale.y, 10))
		)

		multiples = [1, 2, 4, 5]

		closest_x_value = None
		closest_x_size = None
		for i in multiples:
			## i * 10^power * scale
			x_size = i * 10**power.x
			on_screen_size = x_size * scale.x
			if closest_x_value is None or abs(on_screen_size - self.config.grid.target_grid_size.x) < closest_x_value:
				closest_x_value = abs(on_screen_size - self.config.grid.target_grid_size.x)
				closest_x_size = x_size

		closest_y_value = None
		closest_y_size = None
		for i in multiples:
			## i * 10^power * scale
			y_size = i * 10**power.y
			on_screen_size = y_size * scale.y
			if closest_y_value is None or abs(on_screen_size - self.config.grid.target_grid_size.y) < closest_y_value:
				closest_y_value = abs(on_screen_size - self.config.grid.target_grid_size.y)
				closest_y_size = y_size

		#print(f"grid_size: {tgmath.vec(closest_x_size, closest_y_size)}")
		return tgmath.vec(closest_x_size, closest_y_size), power

	def generate(self, output):

		self.viewport = self.calculate_viewport()
		if self.fixed_viewport[0] is not None:
			self.viewport[0] = self.fixed_viewport[0]
		if self.fixed_viewport[1] is not None:
			self.viewport[1] = self.fixed_viewport[1]

		self.grid_spacing, power = self.calculate_grid_size()

		self.config.axes.x.multiplier = 10**(self.intdiv_neg(power.x, 3) * 3)
		self.config.axes.y.multiplier = 10**(self.intdiv_neg(power.y, 3) * 3)

		
		img = Image.new(
			"RGB",
			self.config.resolution.vec,
			self.config.bg_colour
		)

		self.draw = ImageDraw.Draw(img)


		if self.config.grid.show:

			x = tgmath.ceil(
				self.inverse_transform_position(
					self.config.graph_region.lower
				).x / self.grid_spacing.x
			) * self.grid_spacing.x

			while x < self.viewport[1].x:
				dp = self.transform_position(tgmath.vec(x, 0))
				self.draw.line((
						dp.x, self.config.graph_region.lower.y,
						dp.x, self.config.graph_region.upper.y),
					fill=self.config.grid.colour,
					width=self.config.grid.width
				)
				x += self.grid_spacing.x

			y = tgmath.ceil(
				self.inverse_transform_position(
					self.config.graph_region.upper
				).y / self.grid_spacing.y
			) * self.grid_spacing.y

			while y < self.viewport[1].y:
				dp = self.transform_position(tgmath.vec(0, y))
				self.draw.line((
						self.config.graph_region.lower.x, dp.y,
						self.config.graph_region.upper.x, dp.y),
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

			number_text = self.format_number(
				y / self.config.axes.y.multiplier,
				self.config.axes.y.decimal_places
			)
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

		title_text = self.y_title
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

		title_text = self.x_title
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
			Draw data
		'''

		for data in self.datas:
			match data.plot_type:
				case "scatterplot":
					for point in data.points:
						colour = self.config.points.colour if data.colour is None else data.colour
						width = self.config.points.line_width if data.width is None else data.width
						size = self.config.points.size if data.point_size is None else data.point_size

						self.draw_point(point, colour, width, size)
				case "lineplot":
					for i, point in enumerate(data.points):
						if i == 0: continue

						colour = self.config.lines.colour if data.colour is None else data.colour
						width = self.config.lines.width if data.width is None else data.width
						
						self.draw_line(data.points[i-1], point, colour, width)


		'''
			Draw labels
		'''
		if self.config.labels.show:
			for label in self.labels:
				label.draw(self)

		## Save image
		img.save(output)

	def draw_line(self, p0, p1, colour, width):

		## LOG TESTING
		p0 = tgmath.vec(*p0.vec)
		p1 = tgmath.vec(*p1.vec)
		
		#p0.x = math.log(p0.x)
		#p0.y = math.log(p0.y, math.exp(1))
		#p1.x = math.log(p1.x)
		#p1.y = math.log(p1.y, math.exp(1))


		p0 = self.transform_position(p0)
		p1 = self.transform_position(p1)

		if p0.x < self.config.graph_region.lower.x or p0.y < self.config.graph_region.lower.y or p0.x > self.config.graph_region.upper.x or p0.y > self.config.graph_region.upper.y:
			if p1.x < self.config.graph_region.lower.x or p1.y < self.config.graph_region.lower.y or p1.x > self.config.graph_region.upper.x or p1.y > self.config.graph_region.upper.y:
				return

		self.draw.line(
			(*p0.vec, *p1.vec),
			fill=colour,
			width=width
		)

	def draw_point(self, point, colour, width, size):

		position = self.transform_position(point)
		if position.x < self.config.graph_region.lower.x or position.y < self.config.graph_region.lower.y or position.x > self.config.graph_region.upper.x or position.y > self.config.graph_region.upper.y:
			return

		if self.config.points.style == "cross":
			self.draw.line((
				position.x - size, position.y - size,
				position.x + ssize, position.y + size),
				width=width,
				fill=colour
			)

			self.draw.line((
				position.x - size, position.y + size,
				position.x + size, position.y - size),
				width=width,
				fill=colour
			)
		elif self.config.points.style == "circle":
			self.draw.circle(position.vec, size,
				width=width,
				outline=colour)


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

	def intdiv_neg(self, number, divisor):
		if number > 0: return number // divisor
		elif number < 0: return -(-number // divisor)
		else: return 0


	def transform_position(self, graphspace_position):
		scale = tgmath.vec(
			(self.config.graph_region.upper.x - self.config.graph_region.lower.x) / (self.viewport[1].x - self.viewport[0].x),
			(self.config.graph_region.upper.y - self.config.graph_region.lower.y) / (self.viewport[1].y - self.viewport[0].y)
		)

		graphspace_position = tgmath.vec(*graphspace_position.vec)
		#if self.x_log_base != None and graphspace_position.x > 0:
		#	print(graphspace_position)
		#	graphspace_position.x = math.log(
		#		graphspace_position.x,
		#		self.x_log_base
		#	)

		#if self.y_log_base != None and graphspace_position.y > 0:
		#	graphspace_position.y = math.log(
		#		graphspace_position.y,
		#		self.y_log_base
		#	)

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


