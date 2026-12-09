
from pyhive import hive
import pandas as pd


class HiveConnector:
    """Reusable connection to the MotoGP Hive Data Warehouse."""

    def __init__(
        self,
        host="localhost",
        port=10000,
        username="hive",
        database="motogp_dw"
    ):
        self.host = host
        self.port = port
        self.username = username
        self.database = database

    def connect(self):
        """Create a connection to HiveServer2."""
        return hive.Connection(
            host=self.host,
            port=self.port,
            username=self.username,
            database=self.database,
            auth="NONE"
        )

    def read_sql(self, query):
        """Execute Hive SQL and return results as a DataFrame."""
        connection = self.connect()

        try:
            df = pd.read_sql_query(query, connection)

            # Remove Hive table/view prefixes from column names.
            df.columns = [
                str(column).split(".")[-1]
                for column in df.columns
            ]

            return df
        finally:
            connection.close()

    # ==========================================
    # HISTORICAL DATA
    # ==========================================

    def get_results(self):
        """Retrieve historical MotoGP results."""
        query = """
            SELECT *
            FROM motogp_dw.motogp_results
        """
        return self.read_sql(query)

    def get_rider_performance(self):
        """Retrieve historical rider performance KPI."""
        query = """
            SELECT *
            FROM motogp_dw.vw_rider_performance
        """
        return self.read_sql(query)

    def get_season_performance(self):
        """Retrieve historical season performance KPI."""
        query = """
            SELECT *
            FROM motogp_dw.vw_season_performance
        """
        return self.read_sql(query)

    # ==========================================
    # LATEST RESULTS DATA
    # ==========================================

    def get_latest_results(self):
        """Retrieve latest MotoGP Sprint and Race results."""
        query = """
            SELECT *
            FROM motogp_dw.motogp_latest_results
        """
        return self.read_sql(query)

    # ==========================================
    # LATEST RESULTS KPI VIEWS
    # ==========================================

    def get_latest_rider_performance(self):
        """Retrieve latest rider performance KPI."""
        query = """
            SELECT *
            FROM motogp_dw.vw_latest_rider_performance
        """
        return self.read_sql(query)

    def get_latest_team_performance(self):
        """Retrieve latest team performance KPI."""
        query = """
            SELECT *
            FROM motogp_dw.vw_latest_team_performance
        """
        return self.read_sql(query)

    def get_latest_constructor_performance(self):
        """Retrieve latest constructor performance KPI."""
        query = """
            SELECT *
            FROM motogp_dw.vw_latest_constructor_performance
        """
        return self.read_sql(query)

    def get_latest_event_performance(self):
        """Retrieve latest Grand Prix event performance KPI."""
        query = """
            SELECT *
            FROM motogp_dw.vw_latest_event_performance
        """
        return self.read_sql(query)

    def get_latest_session_performance(self):
        """Retrieve latest Sprint and Race session KPI."""
        query = """
            SELECT *
            FROM motogp_dw.vw_latest_session_performance
        """
        return self.read_sql(query)

    # ==========================================
    # LIVE TIMING DATA
    # ==========================================

    def get_live_timing(self):
        """Retrieve latest MotoGP Live Timing snapshot from Hive ORC."""
        query = """
            SELECT *
            FROM motogp_dw.motogp_live_timing_typed
            ORDER BY
                CASE WHEN position > 0 THEN 0 ELSE 1 END,
                position ASC,
                timing_order ASC
        """
        return self.read_sql(query)