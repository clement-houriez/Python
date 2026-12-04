import yfinance as yf
import pandas as pd
pd.set_option("display.max_rows", None, "display.max_columns", None)

from rich.console import Console
console = Console()


# OOP base class: reusable indicator math is centralized here for subclasses.
class IndicatorCalculator:
    """
    A base class that provides reusable mathematical tools for calculating
    technical indicators from a list of price data. It is not meant to be
    used on its own, but rather to be inherited by StockData, which benefits
    from all these calculation methods automatically.
    """

    def calculate_EMA(self, prices, period):
        ema_list = [prices[0]]
        old_moving_average = prices[0]
        multiplier = 2 / (period + 1)
        
        for price in prices[1:]:
            new_moving_average = (price * multiplier) + (old_moving_average * (1 - multiplier))
            ema_list.append(new_moving_average)
            old_moving_average = new_moving_average
        
        return ema_list
    """
        Calculates an Exponential Moving Average (EMA) for a given list of prices
        over a specified period. Unlike a simple average, the EMA gives more weight
        to recent prices, making it more responsive to new information.

        It starts with the first price as the initial value and then, for each
        subsequent price, applies a smoothing multiplier (2 / (period + 1)) to blend
        the new price with the previous EMA. The result is a list of EMA values,
        one for each price in the input.
        """


    def calculate_fourteen_day_RSI(self, close_prices):
        if len(close_prices) < 2:
            return []

        gains = []
        losses = []

        for i in range(1, len(close_prices)):
            price_change = close_prices[i] - close_prices[i - 1]
            if price_change > 0:
                gains.append(price_change)
                losses.append(0)
            elif price_change < 0:
                gains.append(0)
                losses.append(abs(price_change))
            else:
                gains.append(0)
                losses.append(0)

        rsi_list = [50] * len(close_prices)

        if len(gains) < 14:
            return rsi_list

        avg_gain = sum(gains[:14]) / 14
        avg_loss = sum(losses[:14]) / 14

        for i in range(14, len(gains)):
            current_gain = gains[i]
            current_loss = losses[i]

            avg_gain = ((avg_gain * 13) + current_gain) / 14
            avg_loss = ((avg_loss * 13) + current_loss) / 14

            if avg_loss == 0 and avg_gain == 0:
                rsi = 50
            elif avg_loss == 0:
                rsi = 100
            elif avg_gain == 0:
                rsi = 0
            else:
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))

            if rsi < 0:
                rsi = 0
            elif rsi > 100:
                rsi = 100

            rsi_list[i + 1] = rsi

        return rsi_list
    """
        Calculates the 14-day Relative Strength Index (RSI) for a given list of
        closing prices. The RSI is a momentum indicator that measures whether a
        stock is considered overbought (RSI above 70) or oversold (RSI below 30),
        on a scale from 0 to 100.

        It works by comparing the average gains to the average losses over the
        last 14 days. The first 14 differences are used to seed the averages, and
        from there the averages are updated smoothly on a rolling basis.
        If there is not enough data (fewer than 2 prices), it returns an empty list.
        If there are fewer than 14 price changes, it returns a neutral value of 50
        for all rows.
        """




# Inheritance: StockData reuses indicator methods from IndicatorCalculator.
class StockData(IndicatorCalculator):
    """
    Represents a single stock's full data pipeline. It handles downloading
    the historical price data from Yahoo Finance, storing it, and running
    all technical indicator calculations on it.

    It inherits from IndicatorCalculator, which means it has access to all
    the mathematical calculation methods (like EMA and RSI) without needing
    to redefine them.
    """


    def __init__(self, stock, selected_start):
        self.selected_start = selected_start
        self.stock = stock
        self.stock_data = self.get_stock_data()
        self.analyzed_data = self.get_close_and_volume_data()
        self.close_prices = list(self.analyzed_data["Close"])
        """
        Initialises the StockData object for a given stock ticker and time period.
        As soon as the object is created, it automatically downloads the historical
        data from Yahoo Finance and isolates the closing prices for further analysis.

        Parameters:
            stock: The ticker symbol of the stock (e.g. "AAPL" for Apple).
            selected_start: The time period to fetch data for (e.g. "1y" for
                                  one year, "6mo" for six months).
        """


    def get_stock_data(self):
        stock_retrieval = yf.Ticker(self.stock)
        historical_data = stock_retrieval.history(period=self.selected_start)

        if historical_data.empty:
            raise ValueError(f"No data found for {self.stock}. It may be delisted or an invalid ticker.")
        
        return historical_data[["Open", "High", "Low", "Close", "Volume"]]
    """
        Downloads the historical price data for the stock from Yahoo Finance using
        the ticker symbol and time period set during initialisation. It returns the
        Open, High, Low, Close, and Volume columns as a pandas DataFrame.

        If no data is found (for example, if the ticker is invalid or the stock
        has been delisted), a ValueError is raised to alert the caller.
        """
    

    def get_close_and_volume_data(self):
        return self.stock_data[["Close", "Volume"]]
    """
        Extracts and returns just the 'Close' and 'Volume' columns from the full stock data.
        This becomes the starting point of the analyzed_data DataFrame, to which
        all calculated indicator columns are later added.
        """


    def add_twelve_day_EMA(self):
        twelve_day_EMA_list = self.calculate_EMA(self.close_prices, 12)
        self.analyzed_data['EMA_12'] = twelve_day_EMA_list
        """
        Calculates the 12-day Exponential Moving Average of the closing prices
        and stores it as a new column called 'EMA_12' in the analyzed_data DataFrame.
        The 12-day EMA is the faster of the two EMAs used in the MACD calculation,
        reacting quickly to short-term price changes.
        """


    def add_twenty_six_day_EMA(self):
        twenty_six_day_EMA_list = self.calculate_EMA(self.close_prices, 26)
        self.analyzed_data["EMA_26"] = twenty_six_day_EMA_list
        """
        Calculates the 26-day Exponential Moving Average of the closing prices
        and stores it as a new column called 'EMA_26' in the analyzed_data DataFrame.
        The 26-day EMA is the slower of the two EMAs used in the MACD calculation,
        reflecting longer-term price trends.
        """


    def calculate_MACD(self, twelve_day_EMA_list, twenty_six_day_EMA_list):
        MACD_list = []

        if len(twelve_day_EMA_list) != len(twenty_six_day_EMA_list):
            console.print("---the lists of EMAs are not the same length, please check the data---", style="bold red")
        else:
            for i in range(len(twelve_day_EMA_list)):
                MACD = twelve_day_EMA_list[i] - twenty_six_day_EMA_list[i]
                MACD_list.append(MACD)
            
        self.analyzed_data["MACD_line"] = MACD_list
        """
        Calculates the MACD line by subtracting the 26-day EMA from the 12-day EMA
        at each point in time, and stores the result as 'MACD_line' in the
        analyzed_data DataFrame.

        The MACD line oscillates above and below zero: when it is positive, the
        short-term trend is above the long-term trend, suggesting bullish momentum,
        and vice versa. If the two input lists are of different lengths, the
        calculation is skipped and a warning is printed instead.
        """

        #not sure if completely necessary, as some people think signal line is just the 26-day EMA whereas 
        #others think its 9-day EMA of the MACD line.    
    def add_signal_line(self, MACD_list):
        signal_line_list = [MACD_list[0]]
        old_signal_line = MACD_list[0]

        for movAvg in MACD_list[1:]:
            new_signal_line = (movAvg*(2/10)) + (old_signal_line*(8/10))
            signal_line_list.append(new_signal_line)
            old_signal_line = new_signal_line
        
        self.analyzed_data["Signal_line"] = signal_line_list
        """
        Calculates the signal line, which is a 9-period EMA of the MACD line itself,
        and stores it as 'Signal_line' in the analyzed_data DataFrame.

        The signal line acts as a trigger for buy and sell signals: when the MACD
        line crosses above the signal line, it suggests a buying opportunity; when
        it crosses below, it suggests a selling opportunity. It smooths out the
        MACD line so that crossover signals are less noisy.
        """


    def add_two_hundred_day_EMA(self):
        two_hundred_day_EMA_list = self.calculate_EMA(self.close_prices, 200)
        self.analyzed_data["EMA_200"] = two_hundred_day_EMA_list
        """
        Calculates the 200-day Exponential Moving Average of the closing prices
        and stores it as 'EMA_200' in the analyzed_data DataFrame.

        The 200-day EMA is a widely-used indicator of the long-term trend direction.
        When the current price is above the 200-day EMA, the stock is considered to
        be in a long-term uptrend, which is used here to strengthen buy signals
        into STRONG_BUY signals.
        """

    def add_fourteen_day_RSI(self):
        fourteen_day_rsi_list = self.calculate_fourteen_day_RSI(self.close_prices)
        self.analyzed_data["RSI_14"] = fourteen_day_rsi_list
        """
        Calculates the 14-day RSI for the closing prices using the inherited
        calculate_fourteen_day_RSI method and stores the result as 'RSI_14' in
        the analyzed_data DataFrame. This column is later used in generate_MACD_signals
        to adjust signals based on whether the stock appears overbought or oversold.
        """


    # Pipelining: run each analysis stage in dependency order.
    def run_full_MACD_analysis(self):
        #calling each method with no extra arguments, which will then read the results back from self.analyzed_data
        try:
            self.add_twelve_day_EMA()
            self.add_twenty_six_day_EMA()

            twelve_ema = list(self.analyzed_data['EMA_12'])
            twenty_six_ema = list(self.analyzed_data['EMA_26'])
            self.calculate_MACD(twelve_ema, twenty_six_ema)

            macd_line = list(self.analyzed_data['MACD_line'])
            self.add_signal_line(macd_line)

            self.add_two_hundred_day_EMA()
            self.add_fourteen_day_RSI()

            signal_line = list(self.analyzed_data['Signal_line'])
            two_hundred_ema = list(self.analyzed_data['EMA_200'])
            fourteen_day_rsi = list(self.analyzed_data['RSI_14'])
            signals = self.generate_MACD_signals(macd_line, signal_line, self.close_prices, two_hundred_ema, fourteen_day_rsi)
            self.analyzed_data["Signal"] = signals
            if self.close_prices[-1] == []:
                console.print(f"Warning: No closing price data available for {self.stock}.", style="bold yellow")
            return {
                'signals': signals,
                'latest_close': self.close_prices[-1] if self.close_prices else None #handle case where close_prices might be empty
            }

        except Exception as e:
            console.print(f"Error in MACD analysis: {e}", style="bold red")
            return None
    """
        Orchestrates the entire technical analysis pipeline by calling each
        indicator method in the correct order. The sequence matters because each
        step depends on the results of the previous ones: the two EMAs are
        calculated first, then the MACD line is derived from them, then the
        signal line is derived from the MACD, and finally the RSI and 200-day EMA
        are added before the final trading signals are generated.

        On success, it returns a dictionary with:
            - 'signals': the list of trading signals (BUY, SELL, HOLD, etc.)
            - 'latest_close': the most recent closing price

        If any step fails, the error is caught, printed, and None is returned
        to avoid crashing the whole program.
        """


    # expert system/Rule-based decision engine: combines multiple indicators into one final signal.
    def generate_MACD_signals(self, macd_line, signal_line, close_prices, two_hundred_ema, fourteen_day_rsi):
        signals = []
        #corrections to be made with the accuracy of the signals
        for i in range(len(macd_line)):
            signal = "HOLD"
            
            # Bullish crossover (MACD line crosses above signal line)
            if i > 0 and macd_line[i] > signal_line[i] and macd_line[i-1] <= signal_line[i-1]:
                signal = "BUY"
            
            # Bearish crossover (MACD line crosses below signal line)
            elif i > 0 and macd_line[i] < signal_line[i] and macd_line[i-1] >= signal_line[i-1]:
                signal = "SELL"
            
            #Check against 200-day EMA for additional security of the signal
            if close_prices[i] > two_hundred_ema[i] and signal == "BUY":
                signal = "STRONG_BUY"
            elif close_prices[i] < two_hundred_ema[i] and signal == "SELL":
                signal = "STRONG_SELL"

            #use RSI to soften a signal if MACD/EMA agree, or flip direction if they do not
            rsi = fourteen_day_rsi[i]
            if rsi < 30:
                if signal == "BUY":
                    signal = "STRONG_BUY"
                elif signal == "STRONG_BUY":
                    signal = "FULL_BUY"
                elif signal == "STRONG_SELL":
                    signal = "SELL"
                else:
                    signal = "HOLD"
                
            elif rsi > 70:
                if signal == "SELL":
                    signal = "STRONG_SELL"
                elif signal == "STRONG_SELL":
                    signal = "FULL_SELL"
                elif signal == "STRONG_BUY":
                    signal = "BUY"
                else:
                    signal = "HOLD"
            
            signals.append(signal)
        
        return signals
    """
        Generates a trading signal for every row in the dataset by combining
        three independent indicators: the MACD crossover, the 200-day EMA trend
        filter, and the RSI momentum check.

        The logic works in three stages per row:
        1. MACD Crossover: if the MACD line crosses above the signal line, the
           signal is BUY. If it crosses below, it is SELL. Otherwise it is HOLD.
        2. 200-day EMA filter: if the price is above the 200-day EMA and the
           signal is BUY, it is upgraded to STRONG_BUY (and vice versa for SELL).
        3. RSI adjustment: if the RSI is below 30 (oversold) and the signal is
           already bullish, it becomes either STRONG_BUY or FULL_BUY depending on 
           strength of the bullish signal; otherwise it becomes HOLD. If the RSI
           is above 70 (overbought) and the signal is already bearish, it becomes
           STRONG_SELL or FULL_SELL depending on the strength of the bearish signal; 
           otherwise it becomes HOLD.

        Returns a list of signal strings, one per row, in the same order as the
        input data.
        """
