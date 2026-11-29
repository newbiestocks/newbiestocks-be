"""Endpoint administrasi yang dibatasi permission."""
from fastapi import APIRouter, Cookie, Query, Request
from app.modules.auth.route import check_origin
from . import repository, service
from .schema import IssuerClassificationReviewInput, RolePermissionsInput, UserRolesInput, UserStatusInput

router = APIRouter(prefix='/api/v1', tags=['administration'])

@router.get('/users')
def users(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session, 'user.view')
    return {'data':repository.list_users(limit, offset), 'meta':{'limit':limit,'offset':offset}}

@router.get('/roles')
def roles(newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session, 'role.manage')
    return {'data':repository.list_roles()}

@router.put('/users/{user_id}/roles')
def assign(user_id: int, payload: UserRolesInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    service.authorize(newbiestock_session, 'role.manage')
    return {'data':repository.assign_roles(newbiestock_session, user_id, payload.roles)}


@router.get('/permissions')
def permissions(newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session, 'role.manage')
    return {'data':repository.list_permissions()}

@router.put('/roles/{role_code}/permissions')
def set_permissions(role_code: str, payload: RolePermissionsInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    service.authorize(newbiestock_session, 'role.manage')
    return {'data':repository.configure_permissions(newbiestock_session, role_code, payload.permissions)}


@router.patch('/users/{user_id}')
def update_status(user_id: int, payload: UserStatusInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    service.authorize(newbiestock_session, 'user.update')
    return {'data':repository.set_user_status(newbiestock_session, user_id, payload.is_active)}

@router.get('/system/audit')
def audit(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    category: str | None = Query(None, pattern='^(read|create|update|delete|process|access)$'),
    outcome: str | None = Query(None, pattern='^(success|failure)$'),
    search: str | None = Query(None, max_length=100),
    include_total: bool = Query(False),
    method: str | None = Query(None, pattern='^(GET|POST|PUT|UPDATE|DELETE)$'),
    newbiestock_session: str | None = Cookie(default=None),
):
    service.authorize(newbiestock_session, 'system.audit')
    filters = {'category': category, 'outcome': outcome, 'search': search, 'method': method}
    meta = {'limit': limit, 'offset': offset}
    if include_total:
        meta['total'] = repository.count_audit(**filters)
    return {'data': repository.list_audit(limit, offset, **filters), 'meta': meta}


@router.get('/issuer-classifications')
def issuer_classifications(
    status: str = Query('pending', pattern='^(pending|approved|rejected|all)$'),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    newbiestock_session: str | None = Cookie(default=None),
):
    service.authorize(newbiestock_session, 'issuer.classification.manage')
    return {
        'data': repository.list_issuer_classifications(status, limit, offset),
        'meta': {'status': status, 'limit': limit, 'offset': offset},
    }


@router.patch('/issuer-classifications/{classification_id}/review')
def review_issuer_classification(
    classification_id: int,
    payload: IssuerClassificationReviewInput,
    request: Request,
    newbiestock_session: str | None = Cookie(default=None),
):
    check_origin(request)
    actor = service.authorize(newbiestock_session, 'issuer.classification.manage')
    return {
        'data': repository.review_issuer_classification(
            actor, classification_id, payload.review_status, payload.review_note
        )
    }
