import os
from livekit import api
from flask import Flask, request, Response
from dotenv import load_dotenv
from flask_cors import CORS
from livekit.api import LiveKitAPI, ListRoomsRequest
import uuid

load_dotenv()

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

async def generate_room_name():
    name = "room-" + str(uuid.uuid4())[:8]
    rooms = await get_rooms()
    while name in rooms:
        name = "room-" + str(uuid.uuid4())[:8]
    return name

async def get_rooms():
    api = LiveKitAPI()
    rooms = await api.room.list_rooms(ListRoomsRequest())
    await api.aclose()
    return [room.name for room in rooms.rooms]

@app.route("/api/test")
def test():
    return "Backend is working!"

@app.route("/api/getToken")
def get_token():
    try:
        print("=== GET TOKEN CALLED ===", flush=True)
        name = request.args.get("name", "my name")
        room = request.args.get("room", "test-room")
        
        print(f"Name: {name}, Room: {room}", flush=True)
        print(f"LIVEKIT_API_KEY exists: {bool(os.getenv('LIVEKIT_API_KEY'))}", flush=True)
        print(f"LIVEKIT_API_SECRET exists: {bool(os.getenv('LIVEKIT_API_SECRET'))}", flush=True)
        
        if not os.getenv("LIVEKIT_API_KEY") or not os.getenv("LIVEKIT_API_SECRET"):
            response = Response("ERROR: Missing LiveKit API keys in .env file", status=500)
            response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'
            return response
            
        token = api.AccessToken(os.getenv("LIVEKIT_API_KEY"), os.getenv("LIVEKIT_API_SECRET")) \
            .with_identity(name)\
            .with_name(name)\
            .with_grants(api.VideoGrants(
                room_join=True,
                room=room
            ))
        
        jwt_token = token.to_jwt()
        print(f"Token generated successfully: {jwt_token[:50]}...", flush=True)
        
        # Create response with no-cache headers
        response = Response(jwt_token)
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        response.headers['Content-Type'] = 'text/plain'
        
        return response
        
    except Exception as e:
        print(f"ERROR in get_token: {str(e)}", flush=True)
        error_response = Response(f"ERROR: {str(e)}", status=500)
        error_response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        error_response.headers['Pragma'] = 'no-cache'
        error_response.headers['Expires'] = '0'
        return error_response

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)