import streamlit as st
import os
import sys
from modules.data_handler import DataHandler
from modules.ui_components import upload_section, sidebar_navigation
from strategy_pages.strategy_page import StrategyPage
from strategy_pages.portfolio_page import PortfolioPage


def main():

    sys.path.append(os.path.dirname(__file__))

    # Page configuration
    st.set_page_config(
        page_title="Strategy Analyzer",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Initialize session state
    if "strategies" not in st.session_state:
        st.session_state.strategies = {}
    if "current_page" not in st.session_state:
        st.session_state.current_page = "Portfolio"

    initial_balance = 10000

    # Data handler instance
    data_handler = DataHandler(initial_balance)

    # Upload section in sidebar (called after navigation to maintain order)
    upload_section(data_handler)

    # Sidebar navigation (includes upload section)
    current_page = sidebar_navigation()
    
    
    # Main content area
    if current_page == "Portfolio":
        portfolio_page = PortfolioPage(initial_balance)
        portfolio_page.render()
    elif current_page in st.session_state.strategies:
        strategy_page = StrategyPage(current_page, initial_balance)
        strategy_page.render()
    else:
        # This case should rarely happen now since we default to Portfolio
        st.info("Use the sidebar to navigate between Portfolio and Strategy pages.")


if __name__ == "__main__":
    main()
