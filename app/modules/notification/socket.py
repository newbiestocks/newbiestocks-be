"""WebSocket pemberitahuan perubahan, dengan autentikasi dan batas koneksi."""
import asyncio
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from app.core.config import get_settings
from . import repository, service

router = APIRouter(tags=['notifications'])
MAX_CONNECTIONS = 50  # Batas per proses; mencegah sumber daya habis pada mesin kecil.
POLL_INTERVAL = 10  # Perubahan diperiksa berkala di database, bukan klaim realtime resmi.
active_connections = 0

def check_state(token):
    uid = service.authorize(token)  # Sesi dan permission diperiksa ulang setiap iterasi.
    items, unread = repository.list_items(uid, 1, 0)
    return (items[0]['id'] if items else 0, unread)

@router.websocket('/api/v1/ws/notifications')
async def notification_socket(websocket: WebSocket):
    global active_connections
    allowed = [item.strip() for item in get_settings().cors_origins.split(',')]
    if websocket.headers.get('origin') not in allowed:
        await websocket.close(code=4403)
        return
    token = websocket.cookies.get('newbiestock_session')
    try:
        await asyncio.to_thread(service.authorize, token)
    except HTTPException as exc:
        await websocket.close(code=4401 if exc.status_code == 401 else 4403)
        return
    if active_connections >= MAX_CONNECTIONS:
        await websocket.close(code=1013)
        return
    active_connections += 1
    try:
        await websocket.accept()
        previous = None
        while True:
            try:
                current = await asyncio.to_thread(check_state, token)
            except HTTPException as exc:
                await websocket.close(code=4401 if exc.status_code == 401 else 4403)
                return
            if current != previous:
                await websocket.send_json({'type': 'changed'})  # Isi notifikasi tetap diambil REST yang scoped.
                previous = current
            deadline = asyncio.get_running_loop().time() + POLL_INTERVAL
            while True:
                remaining = deadline - asyncio.get_running_loop().time()
                if remaining <= 0: break
                try:
                    message = await asyncio.wait_for(websocket.receive_text(), timeout=remaining)
                    if message == 'ping': await websocket.send_json({'type': 'pong'})
                except asyncio.TimeoutError:
                    break
    except WebSocketDisconnect:
        pass
    finally:
        active_connections -= 1
