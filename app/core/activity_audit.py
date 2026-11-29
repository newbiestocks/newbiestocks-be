"""Server-side activity metadata; never retain request payloads or credentials."""
import json
import logging
from time import perf_counter

from sqlalchemy import text
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request

from app.db.connection import get_engine
from app.modules.auth.service import current_user

logger = logging.getLogger(__name__)

# Do not recursively record reading the audit log itself or liveness probes.
_IGNORED_READS = frozenset({
    '/api/v1/health', '/api/v1/ready', '/api/v1/system/audit',
})
_PROCESS_NAMES = frozenset({
    'sync', 'import', 'refresh', 'run', 'preview', 'calculate',
    'position-size', 'train', 'rebuild', 'fetch', 'ingest', 'evaluate',
})
_RESOURCE_IDS = frozenset({
    'id', 'user_id', 'portfolio_id', 'transaction_id', 'classification_id',
    'account_id', 'order_id', 'entry_id', 'notification_id', 'backtest_id', 'model_id',
})


def resource_identifiers(path_params):
    """Retain only bounded numeric resource IDs, never sessions/tokens/free text."""
    identifiers = {}
    for name, value in path_params.items():
        if name not in _RESOURCE_IDS or isinstance(value, bool):
            continue
        if isinstance(value, int) or isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 19:
            number = int(value)
            if 0 < number <= 9223372036854775807:
                identifiers[name] = number
    return identifiers


def activity_category(method, path):
    if path.startswith('/api/v1/auth/'):
        return 'access'
    if method in {'GET', 'HEAD'}:
        return 'read'
    if method == 'DELETE':
        return 'delete'
    if method in {'PUT', 'PATCH'}:
        return 'update'
    if any(part in _PROCESS_NAMES for part in path.split('/')):
        return 'process'
    return 'create'


def record_activity(actor_id, details):
    with get_engine().begin() as connection:
        connection.execute(text(
            "INSERT INTO role_audit(actor_id,target_id,action,details) "
            "VALUES (:actor,NULL,'request_activity',CAST(:details AS jsonb))"
        ), {'actor': actor_id, 'details': json.dumps(details)})


class ActivityAuditMiddleware:
    """Audit completed HTTP operations independently of business transactions.

    Identity is verified before the handler so logout/revocation keeps its actor.
    An audit storage failure is logged without reporting a committed write failed.
    """
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        method = scope.get('method', '')
        path = scope.get('path', '')
        if (scope['type'] != 'http' or not path.startswith('/api/v1/')
                or method == 'OPTIONS'
                or method in {'GET', 'HEAD'} and path in _IGNORED_READS):
            await self.app(scope, receive, send)
            return

        actor_id = None
        try:
            token = Request(scope).cookies.get('newbiestock_session')
            if token:
                user = await run_in_threadpool(current_user, token)
                actor_id = user['id'] if user else None
        except Exception:
            # Do not log exception text: drivers may include sensitive parameters.
            logger.error('Activity audit identity lookup failed')

        started = perf_counter()
        status_code = 500

        async def capture(message):
            nonlocal status_code
            if message['type'] == 'http.response.start':
                status_code = message['status']
            await send(message)

        try:
            await self.app(scope, receive, capture)
        except Exception:
            status_code = 500
            raise
        finally:
            # Set only by successful login, from the validated service result.
            actor_id = scope.get('state', {}).get('audit_login_actor_id', actor_id)
            route = scope.get('route')
            # Route templates omit session IDs, symbols and all raw path input.
            route_path = getattr(route, 'path', '/api/v1/{unmatched}')
            details = {
                'category': activity_category(method, route_path),
                'method': method,
                'path': route_path,
                'status_code': status_code,
                'outcome': 'success' if status_code < 400 else 'failure',
                'duration_ms': round((perf_counter() - started) * 1000, 2),
            }
            resources = resource_identifiers(scope.get('path_params', {}))
            if resources:
                details['resource_ids'] = resources
            try:
                await run_in_threadpool(record_activity, actor_id, details)
            except Exception:
                logger.error('Activity audit write failed: method=%s route=%s status=%s',
                             method, route_path, status_code)
