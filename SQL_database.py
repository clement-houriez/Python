import sqlite3
import pandas as pd

class SQLDatabase:
    def __init__(self, db_name='trading_data.db'):
        """
        Initializes the SQLDatabase instance with a SQLite database connection.
        Creates the database file if it doesn't exist and sets up all necessary tables
        for storing stock data, prices, indicators, signals, and PnL information.
        """
        self.db_name = db_name
        self.conn = sqlite3.connect(self.db_name)
        self.create_tables()


    def create_tables(self):
        """
        Gets rid of all existing tables saved from previous runs and creates all the 
        required tables in the SQLite database. This includes tables for stocks, price data, 
        technical indicators, trading signals, and profit and loss calculations, 
        with appropriate foreign key relationships.
        """
        cursor = self.conn.cursor()

        # Drop tables if they exist to start fresh
        cursor.execute("DROP TABLE IF EXISTS in_depth_pnl")
        cursor.execute("DROP TABLE IF EXISTS cum_pnl")
        cursor.execute("DROP TABLE IF EXISTS cum_STRONG_BUY")
        cursor.execute("DROP TABLE IF EXISTS pnl")
        cursor.execute("DROP TABLE IF EXISTS signals")
        cursor.execute("DROP TABLE IF EXISTS indicators")
        cursor.execute("DROP TABLE IF EXISTS prices")
        cursor.execute("DROP TABLE IF EXISTS stocks")
        cursor.execute("DROP TABLE IF EXISTS Final_PnL")
        self.conn.commit()


        # Table for stocks
        cursor.execute('''
            CREATE TABLE stocks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT UNIQUE,
                currency TEXT
            )
        ''')

        # Table for prices and volume data
        cursor.execute('''
            CREATE TABLE prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_id INTEGER,
                date TEXT,
                close REAL,
                volume INTEGER
            )
        ''')

        # Table for indicators
        cursor.execute('''
            CREATE TABLE indicators (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_id INTEGER,
                date TEXT,
                ema_12 REAL,
                ema_26 REAL,
                ema_200 REAL,
                macd_line REAL,
                signal_line REAL,
                rsi_14 REAL
            )
        ''')

        # Table for signals
        cursor.execute('''
            CREATE TABLE signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_id INTEGER,
                date TEXT,
                signal TEXT
            )
        ''')

        # Table for in-depth PnL data
        cursor.execute('''
            CREATE TABLE in_depth_pnl (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_id INTEGER,
                date TEXT,
                Nb_Stocks_to_Buy INTEGER,
                Cash_Flow REAL,
                Total_Cash REAL,
                PnL REAL
            )
        ''')

        # Table for cumulative PnL
        cursor.execute('''
            CREATE TABLE cum_pnl(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_id INTEGER,
                cum_PnL REAL
            )
        ''')
        
        #Table for cumulative STRONG_BUY signals
        cursor.execute('''
            CREATE TABLE cum_STRONG_BUY(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_id INTEGER,
                cum_STRONG_BUY REAL
            )
        ''')
        
        self.conn.commit()


    def insert_stock(self, ticker, currency):
        """
        Inserts a new stock into the stocks table if it doesn't already exist.
        Returns the stock_id of the inserted or existing stock for use in other tables.
        """
        cursor = self.conn.cursor()
        cursor.execute('INSERT OR IGNORE INTO stocks (ticker, currency) VALUES (?, ?)', (ticker, currency))
        self.conn.commit()
        #returns the stock_id of the inserted or existing stock
        return cursor.lastrowid


    def insert_price_data(self, stock_id, date, close_price, volume):
        """
        Inserts daily price data (open, high, low, close, volume) for a specific stock
        and date into the prices table.
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO prices (stock_id, date, close, volume)
            VALUES (?, ?, ?, ?)
        ''', (stock_id, date, close_price, volume))
        self.conn.commit()


    def insert_indicators(self, stock_id, date, ema12, ema26, ema200, macd, signal, rsi):
        """
        Inserts calculated technical indicators (EMAs, MACD, signal line, RSI) for a specific
        stock and date into the indicators table.
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO indicators (stock_id, date, ema_12, ema_26, ema_200, macd_line, signal_line, rsi_14)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (stock_id, date, ema12, ema26, ema200, macd, signal, rsi))
        self.conn.commit()


    def insert_signal(self, stock_id, date, signal):
        """
        Inserts a trading signal (e.g., 'BUY', 'SELL') for a specific stock and date
        into the signals table.
        """
        cursor = self.conn.cursor()
        cursor.execute('INSERT INTO signals (stock_id, date, signal) VALUES (?, ?, ?)', (stock_id, date, signal))
        self.conn.commit()


    def insert_pnl(self, stock_id, date, Nb_Stocks_to_Buy, Cash_Flow, Total_Cash, PnL):
        """
        Inserts profit and loss data (number of stocks to buy, cash flow, total cash, profit and loss) for a specific
        stock and date into the pnl table.
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO in_depth_pnl (stock_id, date, Nb_Stocks_to_Buy, Cash_Flow, Total_Cash, PnL)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (stock_id, date, Nb_Stocks_to_Buy, Cash_Flow, Total_Cash, PnL))
        self.conn.commit()


    def insert_cumulative_pnl(self, stock_id, cum_PnL):
        """
        Inserts the final cumulative PnL for a stock into the cum_pnl table.
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO cum_pnl (stock_id, cum_PnL)
            VALUES (?, ?)
        ''', (stock_id, cum_PnL))
        self.conn.commit()


    def insert_cum_strong_buy(self, stock_id, cum_STRONG_BUY):
        """
        Inserts the cumulative count of 'STRONG_BUY' signals for a stock into the cum_STRONG_BUY table.
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO cum_STRONG_BUY (stock_id, cum_STRONG_BUY)
            VALUES (?, ?)
        ''', (stock_id, cum_STRONG_BUY))
        self.conn.commit()


    def load_from_dataframe(self, df, ticker, currency):
        """
        Loads data from a pandas DataFrame (containing analyzed stock data) into the database.
        Inserts the stock, then populates prices, indicators, signals, and PnL tables
        based on the available columns in the DataFrame. Finally, calculates and inserts 
        cumulative PnL and cumulative STRONG_BUY counts for the stock.
        """
        stock_id = self.insert_stock(ticker, currency)

        for idx, row in df.iterrows():
            date = str(idx.date()) # if hasattr(idx, 'date') else str(idx)
            # Insert price data
            if "Close" in row and "Volume" in row:
                self.insert_price_data(stock_id, date, row["Close"], row["Volume"])
            # Insert indicators
            if "EMA_12" in row and "EMA_26" in row and "EMA_200" in row and "MACD_line" in row and "Signal_line" in row and "RSI_14" in row:
                self.insert_indicators(stock_id, date, row["EMA_12"], row["EMA_26"], row["EMA_200"], row["MACD_line"], row["Signal_line"], row["RSI_14"])
            # Insert signal
            if "Signal" in row:
                self.insert_signal(stock_id, date, row["Signal"])
            # Insert PnL
            if 'Nb_Stocks_to_Buy' in row and 'Cash_Flow' in row and "Total_Cash" in row and 'PnL' in row:
                self.insert_pnl(stock_id, date, row['Nb_Stocks_to_Buy'], row['Cash_Flow'], row['Total_Cash'], row['PnL'])
        
        # Calculate cumulative values AFTER all rows are inserted for this stock
        cum_PnL = self.get_total_pnl(ticker)
        cum_STRONG_BUY = self.get_strong_buy_count(ticker)
        self.insert_cumulative_pnl(stock_id, cum_PnL)
        self.insert_cum_strong_buy(stock_id, cum_STRONG_BUY)


    def get_strong_buy_count(self, ticker):
        """
        Retrieves the total number of 'STRONG_BUY' signals for a given stock ticker
        from the signals table.
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT COUNT(*) FROM signals
            JOIN stocks ON signals.stock_id = stocks.id
            WHERE stocks.ticker = ? AND signals.signal = 'STRONG_BUY'
        ''', (ticker,))

        # Returns first column of the first row of the last SQL query as a tuple: aka the count of "STRONG_BUY" signals for the specified ticker
        return cursor.fetchone()[0]


    def get_total_pnl(self, ticker):
        """
        Calculates the total profit and loss for a given stock ticker by summing
        all daily PnL values from the pnl table.
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT SUM(PnL) FROM in_depth_pnl
            JOIN stocks ON in_depth_pnl.stock_id = stocks.id
            WHERE stocks.ticker = ?
        ''', (ticker,))
        result = cursor.fetchone()[0]
        return result


    #serves little purpose but is a demonstration of how to query the database for certain calculations
    def get_average_price(self, ticker):
        """
        Calculates the average closing price for a given stock ticker
        from the prices table.
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT AVG(close) FROM prices
            JOIN stocks ON prices.stock_id = stocks.id
            WHERE stocks.ticker = ?
        ''', (ticker,))
        result = cursor.fetchone()[0]
        return result


    def get_stock_table(self):
        """
        Retrieves the entire stocks table as a pandas DataFrame for analysis or display.
        """
        query = 'SELECT * FROM stocks'
        return pd.read_sql_query(query, self.conn)
    
    
    def get_price_data_table(self):
        """
        Retrieves the entire prices table as a pandas DataFrame for analysis or display.
        """
        query = 'SELECT * FROM prices'
        return pd.read_sql_query(query, self.conn)
    
    
    def get_indicators_table(self):
        """
        Retrieves the entire indicators table as a pandas DataFrame for analysis or display.
        """
        query = "SELECT * FROM indicators"
        return pd.read_sql_query(query, self.conn)
    

    def get_signals_table(self):
        """
        Retrieves the entire signals table as a pandas DataFrame for analysis or display.
        """
        query = "SELECT * FROM signals"
        return pd.read_sql_query(query, self.conn)
    

    def get_pnl_table(self):
        """
        Retrieves the entire in_depth_pnl table as a pandas DataFrame for analysis or display.
        """
        query = "SELECT * FROM in_depth_pnl"
        return pd.read_sql_query(query, self.conn)
    

    def get_cum_pnl_table(self):
        """
        Retrieves the entire cum_pnl table as a pandas DataFrame for analysis or display.
        """
        query = "SELECT * FROM cum_pnl"
        return pd.read_sql_query(query, self.conn)
    

    def get_cum_pnl_with_tickers(self):
        """
        Retrieves the cumulative PnL for all stocks along with their tickers as a pandas DataFrame.
        This joins the cum_pnl table with the stocks table.
        """
        query = '''
            SELECT stocks.ticker, cum_pnl.cum_PnL
            FROM cum_pnl
            JOIN stocks ON cum_pnl.stock_id = stocks.id
        '''
        return pd.read_sql_query(query, self.conn)


    def get_cum_strong_buy_table(self):
        """
        Retrieves the entire cum_STRONG_BUY table as a pandas DataFrame for analysis or display.
        """
        query = "SELECT * FROM cum_STRONG_BUY"
        return pd.read_sql_query(query, self.conn)
    

    def get_in_depth_pnl_table(self):
        """
        Retrieves the entire in_depth_pnl table as a pandas DataFrame for analysis or display.
        """
        query = "SELECT * FROM in_depth_pnl"
        return pd.read_sql_query(query, self.conn)


    def close(self):
        self.conn.close()

