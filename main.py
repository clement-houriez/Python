from user_interface import UserInterface
from simulation import Simulation

from rich.console import Console
console = Console()

import pandas as pd
pd.set_option("display.max_rows", None, "display.max_columns", None)

my_ts = UserInterface()


def main():
    """
    The main entry point for the backtesting bot. It walks through the full
    user journey in sequence: choosing a currency, deciding on single or
    multiple stock mode, selecting a time period, selecting the stocks,
    downloading the data, and finally running the simulation. All of these
    steps are delegated to the UserInterface object (my_ts), which handles
    input validation and data storage internally.
    """
    console.print("Welcome to Clement Houriez's specialised backtesting bot. " \
            "Here, you will be selecting which stocks you want to retrieve data from "
            "and then choosing the timestamp and type of data you want to retrieve.", style = "bold dark_blue")
    
    my_ts.choose_currency()

    my_ts.get_user_choice()

    my_ts.select_timestamp()

    if my_ts.user_choice == "single":
        my_ts.get_available_stocks()

        my_ts.stock_search()

        my_ts.display_available_stocks()


    elif my_ts.user_choice == "multiple":  
        my_ts.get_num_of_stocks()
        my_ts.multiple_stock_retrieval()


    my_ts.fetch_stock_data()

    my_ts.run_simulation()

    my_ts.SQL_outputs()



if __name__ == "__main__":
    main()

