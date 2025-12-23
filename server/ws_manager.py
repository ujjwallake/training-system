clients = {}

async def connect(ws, system_id):
    await ws.accept()
    clients[system_id] = ws

def disconnect(system_id):
    clients.pop(system_id, None)

async def broadcast(message):
    for ws in clients.values():
        await ws.send_json(message)
