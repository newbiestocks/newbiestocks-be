"""Run the shared BEI screening formula with validated filter parameters."""
from app.db.connection import get_engine
from app.db.formula import execute_formula


def screen_rows(params):
    filters = {key:value for key,value in params.items() if key != 'offset'}
    with get_engine().connect() as connection:
        return execute_formula(connection, 'bei.screener', filters, limit=51, offset=params['offset'])
