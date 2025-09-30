import commentjson as json
import tgmath

class JsonObject:
	def __init__(self, _dict):
		self._dict = _dict
		for key in self._dict:
			if type(self._dict[key]) == dict:
				self.__dict__[key] = JsonObject(self._dict[key])
			else:
				if "@vec" in key and type(self._dict[key]) == list and len(self._dict[key]) <= 4:
					self.__dict__[key.replace("@vec", "")] = tgmath.vec(*tuple(self._dict[key]), _type=type(self._dict[key][0]))
				elif "@tuple" in key and type(self._dict[key]) == list:
					self.__dict__[key.replace("@tuple", "")] = tuple(self._dict[key])
				else:
					self.__dict__[key] = self._dict[key]

class Config(JsonObject):
	def __init__(self, config_path="config.json"):
		_dict = json.load(open(config_path))
		super().__init__(_dict)