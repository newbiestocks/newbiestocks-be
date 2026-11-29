"""Shared calendar reads keep date-only and time-specific events distinct."""
from app.db.connection import get_engine
from app.db.formula import execute_formula


def list_events(start,end,limit,offset):
    with get_engine().connect() as connection:
        return execute_formula(connection,'calendar.events',{'start':start,'end':end},limit=limit,offset=offset)


def count_events(start,end):
    with get_engine().connect() as connection:
        return execute_formula(connection,'calendar.events',{'start':start,'end':end},count=True)
