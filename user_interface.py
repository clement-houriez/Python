import csv
import sqlite3
from stock_data import StockData
from simulation import Simulation
from SQL_database import SQLDatabase

from rich.console import Console
console = Console()

import matplotlib.pyplot as plt

import pandas as pd
pd.set_option("display.max_rows", None, "display.max_columns", None)


# OOP controller: centralizes UI flow and user/session state in one object.
class UserInterface:
    """
    Provides the full command-line interface for the backtesting bot. It guides
    the user through a step-by-step process: choosing a currency, selecting
    whether to analyse one stock or many, picking a time period, downloading
    the data, and running the simulation. All user inputs are validated in
    loops so that the program does not crash on invalid entry.
    """

    def __init__(self):
        self.read_stock()
        self.exchanges = {}
        self.stocks = {}
        self.user_choice = ''
        self.currency_choice = ''
        self.available_stocks = []
        self.sorted_stocks_dict = {}
        self.selected_stocks = []
        self.selected_timestamp = ''
        self.stocks_data = []
        self.num_stocks = 0        
        self.db = None
        """
        Initialises the UserInterface and immediately loads the list of valid
        stock tickers and currencies from the CSV file. All other attributes
        are set to empty defaults and filled in as the user progresses through
        the program.
        """


    # Data ingestion + grouping: reads CSV rows into a currency-to-stocks dictionary.
    def read_stock(self):
        stock_dict = {}
        currencies = []
        with open("valid_tickers.csv", "r") as file:
            reader = csv.reader(file)
            for row in reader:
                currency = row[2]
                stock = row[0]
                if len(currency) > 3:
                    pass
                elif currency not in stock_dict:
                    stock_dict[currency] = [stock]
                    currencies.append(currency)
                else:
                    stock_dict[currency].append(stock)
        self.currencies = currencies
        self.stock_dict = stock_dict   
        """
        Reads the valid_tickers.csv file and organises all available stocks by
        their currency. The result is stored in two attributes: self.currencies,
        a list of all unique currency codes found, and self.stock_dict, a
        dictionary mapping each currency code to the list of stock tickers
        that trade in that currency.

        Any row where the currency field is longer than 3 characters is
        considered malformed and is skipped.
        """


    def choose_currency(self):
        console.print("###################################AVAILABLE CURRENCIES###################################", style="bold green")
        for i, ccy in enumerate(self.currencies):
            console.print(f"{i+1}. {ccy}", style="bold yellow")

        currency_choice = input("enter the code of the currency you want to use: \n").upper()
        valid_currency_choice = False

        while valid_currency_choice == False:
            try:
                if currency_choice in self.currencies:
                    valid_currency_choice = True
                    self.currency_choice = currency_choice
                    return currency_choice
                else:
                    currency_choice = input("select a valid currency: \n").upper()

            except ValueError:
                console.print("---An error has occured, please enter a valid currency---", style="bold red")
                currency_choice = input().upper()
        """
        Displays all available currency codes to the user and prompts them to
        type in one. The input is validated in a loop: if the user types a
        currency that does not exist in the list, they are asked again until
        a valid entry is provided. The chosen currency is saved to
        self.currency_choice and also returned.
        """


    def get_user_choice(self):
        console.print("1. single stock \n2. multiple stocks", style = "bold yellow")

        while True:
            user_choice = input("do you want to run a single stock or multiple stocks? Input 1 or 2: \n")
            if user_choice == "1":
                user_choice = "single"
            elif user_choice == "2":
                user_choice = "multiple"
            else:
                print("your input is not valid, please enter 'single' or 'multiple'.")
                continue

            self.user_choice = user_choice
            return user_choice 
    """
        Asks the user whether they want to analyse a single stock or multiple
        stocks, expecting the input '1' for single or '2' for multiple. The
        choice is stored internally as the string 'single' or 'multiple' in
        self.user_choice and is also returned. The user is re-prompted until
        a valid input is given.
        """


    def multiple_stock_retrieval(self):
        for stock in self.stock_dict[self.currency_choice]:
            try:
                self.selected_stocks.append(stock)

            except Exception as e:
                console.print(f"error received when fetching data for {stock}: {e}", style="bold red")

        return 
    """
        Populates self.selected_stocks with every stock ticker available for
        the chosen currency by iterating over the corresponding list in
        self.stock_dict. Any exception encountered while appending a stock
        is caught and reported without stopping the loop.
        """


    def get_available_stocks(self):
        available_stocks = []
        available_stocks = self.stock_dict[self.currency_choice]

        valid_available_stocks = False
        while not valid_available_stocks:
             if available_stocks:
                valid_available_stocks = True
                self.available_stocks = available_stocks
                return available_stocks

             else:
                console.print("no stocks found for this currency, please select a different currency.", style="bold red")
                self.choose_currency()
                available_stocks = self.stock_dict[self.currency_choice]

    """
        Retrieves the full list of stock tickers available for the currently
        selected currency and stores them in self.available_stocks. This is
        used as the first step in the single-stock selection flow, before
        the user narrowing down by first letter.
        """


    # Hash-map style bucketing: groups tickers by first character for faster user lookup.

    def stock_search(self):
        sorted_stocks_dict = {}
        
        for stock in self.available_stocks:
            first_letter = stock[0]
            if first_letter not in sorted_stocks_dict:
                sorted_stocks_dict[first_letter] = [stock]
            else:
                sorted_stocks_dict[first_letter].append(stock)

        self.sorted_stocks_dict = sorted_stocks_dict
        return sorted_stocks_dict
    """
        Organises the available stocks into a dictionary keyed by the first
        character of each ticker symbol (a letter or number). This makes it
        easier for the user to browse a large list of stocks by narrowing
        down to those starting with a particular character. The result is
        stored in self.sorted_stocks_dict and also returned.
        """


    def display_available_stocks(self):
        valid_first_letter = False
        while valid_first_letter == False:
            try:
                stock_first_letter = input("enter the first letter/number of the stock you want to see: \n").upper()
                if stock_first_letter in self.sorted_stocks_dict:
                    valid_first_letter = True
                else:
                    console.print("---an error has occured, please try again---", style="bold red")
                    stock_first_letter = input("enter the first letter/number of the stock you want to see: \n").upper()
            except ValueError:
                console.print("---a value error has occured, please try again---", style="bold red")
                stock_first_letter = input("enter the first letter/number of the stock you want to see: \n").upper()

        console.print(f"###################################AVAILABLE STOCKS STARTING WITH {stock_first_letter}###################################", style="bold green")
        for i, stock in enumerate(self.sorted_stocks_dict.get(stock_first_letter)):
            console.print(f"{i+1}. {stock}", style="bold yellow")
        
        stock_choice = input("enter the code of the stock you want to retrieve information from: \n").upper()

        valid_stock_choice = False
        while valid_stock_choice == False:
            try:
                if stock_choice in self.sorted_stocks_dict[stock_first_letter]:
                    valid_stock_choice = True
                    print(f"you have selected: {stock_choice}")
                    self.selected_stocks.append(stock_choice)
                    return stock_choice
                else: 
                    console.print("---you have entered an invalid stock---", style="bold red")
                    stock_choice = input("please enter a valid stock: \n").upper()
            except ValueError:
                console.print("---an error has occured, please try again---", style="bold red")
                stock_choice = input("please enter a valid stock: \n").upper()

        return stock_choice
    """
        Guides the user through a two-step stock selection: first they type
        the first letter or number of the stock they are looking for, which
        filters the list down to matching tickers, and then they type the
        exact ticker code from the filtered list. Both inputs are validated
        in loops. Once a valid stock is chosen, it is appended to
        self.selected_stocks and returned.
        """


    def select_timestamp(self):
        console.print("###################################AVAILABLE TIMESTAMPS###################################", style = "bold green")
        timestamp_option = {"1d" : "1 day",
                             "5d" : "5 days",
                             "1mo" : "1 month",
                             "3mo" : "3 months",
                             "6mo" : "6 months",
                             "1y" : "1 year",
                             "2y" : "2 years",
                             "5y" : "5 years",
                             "10y" : "10 years",
                             "ytd" : "year to date",
                             "max" : "maximum available"}
        
        for i, time in enumerate(timestamp_option):
            console.print(f"{i+1}. {time}", style="bold yellow")

        timestamp_choice = input("enter the index of the timestamp of data you want to retrieve: \n")
        valid_timestamp = False

        while valid_timestamp == False:
            try:
                timestamp_choice = int(timestamp_choice)
                if 1 <= timestamp_choice <= len(timestamp_option):
                    valid_timestamp = True
                    timestamp_keys = list(timestamp_option.keys())
                    selected_timestamp = timestamp_keys[timestamp_choice - 1]
                    console.print(f"you have selected: {selected_timestamp}", style="bold green")

                    self.selected_timestamp = selected_timestamp
                    return selected_timestamp
                
                else:
                    console.print("---you have entered an invalid timestamp---", style="bold red")
                    timestamp_choice = input("please enter a valid timestamp: \n")

            except ValueError:
                console.print(f"---an error has occured, please try again---", style="bold red")
                timestamp_choice = input("an error has occured, please try entering a new timestamp: \n")
        """
        Presents the user with a numbered list of available time periods
        (from 1 day up to the maximum available history) and asks them to
        enter the number corresponding to their choice. The input is validated
        to ensure it falls within the valid range, and the corresponding
        period code (e.g. '1y', '6mo') is saved to self.selected_timestamp
        and returned.
        """


    def get_num_of_stocks(self):
        num_available_stocks = len(self.stock_dict[self.currency_choice])
        num_stocks = input("how many stocks do you want to retrieve data for? \n")
        valid_num_stocks = False

        while not valid_num_stocks:
            try:
                num_stocks = int(num_stocks)
                if num_stocks > num_available_stocks:
                    console.print(f"---you have entered a number higher than the number of stocks available ({num_available_stocks})---", style="bold red")
                    num_stocks = input(f"please enter a number less than or equal to {num_available_stocks}: \n")
                else:
                    valid_num_stocks = True
            except ValueError:
                console.print(f"---an error has occured, please enter a valid number---", style="bold red")
                num_stocks = input("please enter a valid number: \n")

        self.num_stocks = num_stocks
        return
    """
        Asks the user how many stocks they want to retrieve data for when
        running in multiple-stock mode. The number entered is stored in
        self.num_stocks and is later used in fetch_stock_data to cap the
        number of stocks actually downloaded.
        """


    # Fault-tolerant batch processing: continues loading remaining stocks after failures.

    def fetch_stock_data(self):
        stocks_data = []
        count = 0
        for stock in self.selected_stocks:
            count +=1
            try:
                stocks_data.append(StockData(stock, self.selected_timestamp))
            except:
                console.print(f"error received when fetching data for {stock}, skipping this stock.", style="bold red")
            console.print('loaded stock {}'.format(stock), style="bold green")
            if count > self.num_stocks - 1:
                break

        self.stocks_data = stocks_data

        return
    """
        Iterates through self.selected_stocks and creates a StockData object
        for each one, downloading its historical price data from Yahoo Finance.
        Successfully loaded stocks are collected into self.stocks_data. If a
        stock fails to load for any reason (e.g. invalid ticker, no internet),
        the error is caught, a message is printed, and the loop continues with
        the next stock. The number of stocks fetched is capped at self.num_stocks.
        """


    # Composition: UserInterface orchestrates StockData analysis and Simulation runs.
    def run_simulation(self):
        self.db = SQLDatabase()
        
        for i, stock_data in enumerate(self.stocks_data):
            console.print(f"Stock {i+1}: {stock_data.stock}", style="bold green")
            stock_data.run_full_MACD_analysis()
            my_sim = Simulation(stock_data, [])
            my_sim.calculate_PnL()

            #industry standard is to use the pandas dataframe as done below
            #console.print(my_sim.analyzed_data[["Signal", "Delta_Target", "Cash_Flow", "PnL"]], style = "bold yellow") #only printing essentials I need to trade to avoid clutter but I can remove it to print everything out

            # Automatically save to database
            self.db.load_from_dataframe(my_sim.analyzed_data, stock_data.stock, self.currency_choice)
            self.db.get_strong_buy_count(stock_data.stock)
            self.db.get_total_pnl(stock_data.stock)
        """
        Runs the full MACD analysis and prints the result for each stock in
        self.stocks_data. For every stock, it calls run_full_MACD_analysis,
        which calculates all indicators and generates the trading signals,
        then prints a labelled header so the output for each stock is easy
        to distinguish in the terminal.
        """
    
    def SQL_outputs(self):
        # Use the existing db instance from run_simulation
        if self.db is None:
            self.db = SQLDatabase()

        #tables
        stock_table = self.db.get_stock_table()
        price_data_table = self.db.get_price_data_table()
        indicators_table = self.db.get_indicators_table()
        signals_table = self.db.get_signals_table()
        pnl_table = self.db.get_pnl_table()
        cum_pnl_table = self.db.get_cum_pnl_table()
        cum_strong_buy_table = self.db.get_cum_strong_buy_table()

        user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()
        user_finish = False

        while not user_finish:
            if user_choice == "stock":
                console.print(stock_table, style="bold yellow")
                second_user_choice = input("do you want to see another table? (yes/no) \n").lower()
                if second_user_choice == "no":
                    user_finish = True
                elif second_user_choice == "yes":
                    user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()
                else:
                    console.print("you have entered an invalid choice, please try again.", style="bold red")
                    user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()

            elif user_choice == "price_data":
                console.print(price_data_table, style="bold yellow")
                second_user_choice = input("do you want to see another table? (yes/no) \n").lower()
                if second_user_choice == "no":
                    user_finish = True
                elif second_user_choice == "yes":
                    user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()
                else:
                    console.print("you have entered an invalid choice, please try again.", style="bold red")
                    user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()

            elif user_choice == "indicators":
                console.print(indicators_table, style="bold yellow")
                second_user_choice = input("do you want to see another table? (yes/no) \n").lower()
                if second_user_choice == "no":
                    user_finish = True
                elif second_user_choice == "yes":
                    user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()
                else:
                    console.print("you have entered an invalid choice, please try again.", style="bold red")
                    user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()

            elif user_choice == "signals":
                console.print(signals_table, style="bold yellow")
                second_user_choice = input("do you want to see another table? (yes/no) \n").lower()
                if second_user_choice == "no":
                    user_finish = True
                elif second_user_choice == "yes":
                    user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()
                else:
                    console.print("you have entered an invalid choice, please try again.", style="bold red")
                    user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()

            elif user_choice == "pnl":
                console.print(pnl_table, style="bold yellow")
                second_user_choice = input("do you want to see another table? (yes/no) \n").lower()
                if second_user_choice == "no":
                    user_finish = True
                elif second_user_choice == "yes":
                    user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()
                else:
                    console.print("you have entered an invalid choice, please try again.", style="bold red")
                    user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()

            elif user_choice == "cum_pnl":
                console.print(cum_pnl_table, style="bold yellow")
                """
                this whole process is done to display the cumulative pnl results in a plot so 
                that the trader can easily visualise the performance of his stocks.
                It uses matplotlib to create a bar chart of cumulative PnL by stock, 
                with value labels on top of each bar and a red dashed line at y=0 to 
                indicate the break-even point. 
                """
                plot_choice = input("do you want to see a plot of cumulative PnL by stock? (yes/no) \n").lower()
                if plot_choice == "yes":
                    cum_pnl_with_tickers = self.db.get_cum_pnl_with_tickers()
                    
                    if len(cum_pnl_with_tickers) > 0:
                        fig, ax = plt.subplots(figsize=(12, 6))
                        
                        tickers = cum_pnl_with_tickers["ticker"].tolist()
                        pnl_values = cum_pnl_with_tickers["cum_PnL"].tolist()
                        
                        bars = ax.bar(tickers, pnl_values, color='steelblue', edgecolor='black', linewidth=1.2)
                        
                        # Add value labels on top of each bar
                        for bar in bars:
                            height = bar.get_height()
                            ax.text(bar.get_x() + bar.get_width()/2., height,
                                    f'{height:.2f}',
                                    ha='center', va='bottom', fontsize=9)
                        
                        ax.set_title("Cumulative PnL by Stock", fontsize=14, fontweight='bold')
                        ax.set_xlabel("Stock Ticker", fontsize=12, fontweight='bold')
                        ax.set_ylabel("Cumulative PnL", fontsize=12, fontweight='bold')
                        ax.axhline(y=0, color='red', linestyle='--', linewidth=1, alpha=0.7)
                        
                        # Rotating the x-axis labels for better clarity and readability
                        plt.xticks(rotation=45, ha='right')
                        fig.tight_layout()
                        plt.show()
                    else:
                        console.print("No cumulative PnL data available to plot.", style="bold red")
                else:
                    second_user_choice = input("do you want to see another table? (yes/no) \n").lower()
                    if second_user_choice == "no":
                        user_finish = True
                    elif second_user_choice == "yes":
                        user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()
                    else:
                        console.print("you have entered an invalid choice, please try again.", style="bold red")
                        user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()

            elif user_choice == "cum_strong_buy":
                console.print(cum_strong_buy_table, style="bold yellow")
                second_user_choice = input("do you want to see another table? (yes/no) \n").lower()
                if second_user_choice == "no":
                    user_finish = True
                elif second_user_choice == "yes":
                    user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()
                else:
                    console.print("you have entered an invalid choice, please try again.", style="bold red")
                    user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()

            else:
                console.print("you have entered an invalid choice, please try again.", style="bold red")
                user_choice = input("which table do you want to see? (stock, price_data, indicators, signals, pnl, cum_pnl, cum_strong_buy) \n").lower()