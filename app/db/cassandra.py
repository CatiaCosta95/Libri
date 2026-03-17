import asyncio
import logging
from uuid import UUID

from cassandra.cluster import Cluster

from app.config import settings

logger = logging.getLogger(__name__)

_session = None
_cluster = None

KEYSPACE = "social"
TIMELINE_TABLE = "timeline"

CREATE_KEYSPACE = f"""
CREATE KEYSPACE IF NOT EXISTS {KEYSPACE}
WITH replication = {{'class': 'SimpleStrategy', 'replication_factor': 1}}
"""
CREATE_TIMELINE_TABLE = f"""
CREATE TABLE IF NOT EXISTS {KEYSPACE}.{TIMELINE_TABLE} (
    user_id UUID,
    created_at TIMESTAMP,
    post_id UUID,
    PRIMARY KEY (user_id, created_at)
) WITH CLUSTERING ORDER BY (created_at DESC)
"""
READY_QUERY = "SELECT now() FROM system.local"


def _connect_sync():
    """Synchronous connection for use in executor."""
    cluster = Cluster(contact_points=settings.cassandra_hosts, port=9042)
    return cluster.connect()


def _execute_ready_check(session):
    session.execute(READY_QUERY)


def _init_schema(session):
    session.execute(CREATE_KEYSPACE)
    session.set_keyspace(KEYSPACE)
    session.execute(CREATE_TIMELINE_TABLE)


async def wait_for_cassandra_ready(
    max_retries: int = 60,
    delay_seconds: float = 2.0,
) -> bool:
    """
    Retry until Cassandra accepts a simple CQL query, then create keyspace and timeline table.
    Returns True when ready, and the global session is set.
    """
    global _session, _cluster
    loop = asyncio.get_event_loop()
    for attempt in range(max_retries):
        try:
            _cluster = Cluster(contact_points=settings.cassandra_hosts, port=9042)
            _session = _cluster.connect()
            await loop.run_in_executor(None, _execute_ready_check, _session)
            await loop.run_in_executor(None, _init_schema, _session)
            logger.info("Cassandra is ready.")
            return True
        except Exception as e:
            logger.warning("Cassandra not ready (attempt %s/%s): %s", attempt + 1, max_retries, e)
            if _session:
                try:
                    _session.shutdown()
                except Exception:
                    pass
                _session = None
            if _cluster:
                try:
                    _cluster.shutdown()
                except Exception:
                    pass
                _cluster = None
            if attempt < max_retries - 1:
                await asyncio.sleep(delay_seconds)
    return False


def get_cassandra_session():
    return _session


def insert_timeline_row(user_id: UUID, post_id: UUID, created_at):
    """Insert a single timeline row. Run in executor from async code."""
    if not _session:
        raise RuntimeError("Cassandra session not initialized")
    _session.execute(
        f"INSERT INTO {KEYSPACE}.{TIMELINE_TABLE} (user_id, created_at, post_id) VALUES (%s, %s, %s)",
        (user_id, created_at, post_id),
    )


def get_timeline_for_user(user_id: UUID, limit: int = 100):
    """Return list of (post_id, created_at) for user. Run in executor."""
    if not _session:
        raise RuntimeError("Cassandra session not initialized")
    rows = _session.execute(
        f"SELECT post_id, created_at FROM {KEYSPACE}.{TIMELINE_TABLE} WHERE user_id = %s LIMIT %s",
        (user_id, limit),
    )
    return [(row.post_id, row.created_at) for row in rows]


def close_cassandra():
    global _session, _cluster
    if _session:
        try:
            _session.shutdown()
        except Exception:
            pass
        _session = None
    if _cluster:
        try:
            _cluster.shutdown()
        except Exception:
            pass
        _cluster = None
