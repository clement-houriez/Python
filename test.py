class BasePnLCalculator:
    """Base class for position and PnL simulation from signal series."""

    def __init__(self, analyzed_data, strategy, stock_name="", period=""):
        self.analyzed_data = analyzed_data
        self.strategy = strategy
        self.stock_name = stock_name
        self.period = period

    def _validate_inputs(self):
        if "Close" not in self.analyzed_data.columns:
            raise ValueError("Missing 'Close' column in analyzed_data.")
        if "Signal" not in self.analyzed_data.columns:
            raise ValueError("Missing 'Signal' column in analyzed_data.")

    def calculate(self):
        self._validate_inputs()

        close_prices = list(self.analyzed_data["Close"])
        signals = list(self.analyzed_data["Signal"])
        dates = list(self.analyzed_data.index)

        if not close_prices:
            return {
                "stock": self.stock_name,
                "period": self.period,
                "total_pnl": 0.0,
                "final_position": 0,
                "trade_count": 0,
                "trades": [],
            }

        if len(close_prices) != len(signals):
            raise ValueError("Close and Signal columns must be the same length.")

        daily_pnl = [0.0]
        cumulative_pnl = [0.0]
        trades = []

        first_delta = self.strategy.delta_for_signal(signals[0])
        current_position = first_delta
        position_series = [current_position]

        if first_delta != 0:
            trades.append(
                {
                    "date": str(dates[0]),
                    "signal": signals[0],
                    "delta": first_delta,
                    "price": float(close_prices[0]),
                    "position_after": current_position,
                }
            )

        running_pnl = 0.0
        for i in range(1, len(close_prices)):
            day_change = float(close_prices[i]) - float(close_prices[i - 1])
            day_pnl = current_position * day_change
            running_pnl += day_pnl

            daily_pnl.append(day_pnl)
            cumulative_pnl.append(running_pnl)

            delta = self.strategy.delta_for_signal(signals[i])
            if delta != 0:
                current_position += delta
                trades.append(
                    {
                        "date": str(dates[i]),
                        "signal": signals[i],
                        "delta": delta,
                        "price": float(close_prices[i]),
                        "position_after": current_position,
                    }
                )

            position_series.append(current_position)

        self.analyzed_data["Position"] = position_series
        self.analyzed_data["DailyPnL"] = daily_pnl
        self.analyzed_data["CumPnL"] = cumulative_pnl

        return {
            "stock": self.stock_name,
            "period": self.period,
            "total_pnl": running_pnl,
            "final_position": current_position,
            "trade_count": len(trades),
            "trades": trades,
        }


class StockPnLSimulation(BasePnLCalculator):
    """PnL simulation for a StockData object using MACD signal deltas."""

    def __init__(self, stock_data, strategy=None):
        if strategy is None:
            strategy = MACDSignalDeltaStrategy()

        super().__init__(
            analyzed_data=stock_data.analyzed_data,
            strategy=strategy,
            stock_name=stock_data.stock,
            period=stock_data.selected_start,
        )

