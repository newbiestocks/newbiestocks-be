import os
import pytest
from sqlalchemy import text


@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Requires isolated test database')
def test_batch_lock_excludes_second_connection_and_releases():
    from app.db.connection import get_engine
    from scripts.market.run_provider_batch import batch_lock
    with batch_lock():
        with get_engine().connect() as other:
            assert not other.execute(text("SELECT pg_try_advisory_lock(hashtextextended('newbiestocks-provider-batch', 0))")).scalar_one()
        with pytest.raises(RuntimeError):
            with batch_lock():
                pass
    with batch_lock():
        pass
