# Strategy pattern base class: defines a shared interface for signal-to-delta translation.
class SignalDeltaStrategy:
	"""
	A base class that defines how trading signals are translated into
	position delta values (i.e. how aggressively to buy or sell). The
	delta is a numerical representation of the desired change in position
	size for a given signal. This class is designed to be extended by
	subclasses that define specific signal-to-delta mappings for different
	trading strategies.
	"""

	def __init__(self, signal_deltas=None):
		"""
		Initialises the strategy with a dictionary mapping signal names to
		their corresponding delta values. If no dictionary is provided,
		it defaults to a neutral stance (delta of 0 for HOLD).

		Parameters:
		    signal_deltas (dict, optional): A dictionary where keys are signal
		        strings (e.g. 'BUY', 'SELL') and values are the corresponding
		        position delta values.
		"""
		self.signal_deltas = signal_deltas or {"HOLD": 0}

	def normalize_signal(self, signal):
		"""
		Cleans and standardises a signal string so that lookups in the
		signal_deltas dictionary are consistent regardless of how the signal
		was formatted. It strips whitespace, converts to uppercase, and
		replaces spaces with underscores (for example, 'strong buy' becomes
		'STRONG_BUY').

		Parameters:
		    signal (str): The raw signal string to normalise.

		Returns:
		    str: The cleaned and standardised signal string.
		"""
		# Accept both STRONG BUY and STRONG_BUY style inputs.
		return str(signal).strip().upper().replace(" ", "_")

	def delta_for_signal(self, signal):
		"""
		Returns the position delta associated with a given signal by looking
		it up in the signal_deltas dictionary. The signal is normalised before
		the lookup. If the signal is not found in the dictionary, a delta of
		0 is returned by default, meaning no change in position.

		Parameters:
		    signal (str): The trading signal to look up.

		Returns:
		    int or float: The delta value associated with the signal.
		"""
		normalized_signal = self.normalize_signal(signal)
		return self.signal_deltas.get(normalized_signal, 0)


# Inheritance specialization: concrete strategy overrides only configuration details.
class MACDSignalDeltaStrategy(SignalDeltaStrategy):
	"""
	A concrete trading strategy that inherits from SignalDeltaStrategy and
	provides specific delta values tuned for MACD-based signals. It maps
	standard buy and sell signals to configurable delta sizes, with strong
	signals receiving a larger delta than weak ones, reflecting higher
	confidence in the trade.
	"""

	def __init__(self, weak_delta=1, strong_delta=2):
		"""
		Sets up the MACD signal delta mapping with customisable delta sizes
		for weak and strong signals. HOLD maps to 0, BUY and SELL use the
		weak_delta, and STRONG_BUY and STRONG_SELL use the strong_delta
		(with sells being negative to indicate reducing or shorting a position).

		Parameters:
		    weak_delta (int): The delta value for regular BUY/SELL signals. Default is 1.
		    strong_delta (int): The delta value for STRONG_BUY/STRONG_SELL signals. Default is 2.
		"""
		signal_deltas = {
			"HOLD": 0,
			"BUY": weak_delta,
			"STRONG_BUY": strong_delta,
			"SELL": -weak_delta,
			"STRONG_SELL": -strong_delta,
		}
		super().__init__(signal_deltas)
