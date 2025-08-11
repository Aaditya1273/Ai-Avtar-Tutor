import os
import asyncio
import logging
import time
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from functools import wraps
import json
import uuid

from flask import Flask, request, jsonify, Response
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_caching import Cache
from dotenv import load_dotenv
import redis
from livekit import api
from livekit.api import LiveKitAPI, ListRoomsRequest, CreateRoomRequest, RoomInfo
import jwt
from werkzeug.middleware.proxy_fix import ProxyFix

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('server.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class ServerConfig:
    """Server configuration with environment variable support"""
    host: str = "0.0.0.0"
    port: int = 5001
    debug: bool = False
    redis_url: str = "redis://localhost:6379"
    cache_timeout: int = 300
    rate_limit: str = "100 per minute"
    token_expiry_hours: int = 24
    max_room_participants: int = 50
    room_name_prefix: str = "room"
    cors_origins: List[str] = None
    
    @classmethod
    def from_env(cls) -> 'ServerConfig':
        return cls(
            host=os.getenv('SERVER_HOST', cls.host),
            port=int(os.getenv('SERVER_PORT', cls.port)),
            debug=os.getenv('DEBUG', 'false').lower() == 'true',
            redis_url=os.getenv('REDIS_URL', cls.redis_url),
            cache_timeout=int(os.getenv('CACHE_TIMEOUT', cls.cache_timeout)),
            rate_limit=os.getenv('RATE_LIMIT', cls.rate_limit),
            token_expiry_hours=int(os.getenv('TOKEN_EXPIRY_HOURS', cls.token_expiry_hours)),
            max_room_participants=int(os.getenv('MAX_ROOM_PARTICIPANTS', cls.max_room_participants)),
            room_name_prefix=os.getenv('ROOM_NAME_PREFIX', cls.room_name_prefix),
            cors_origins=os.getenv('CORS_ORIGINS', '*').split(',') if os.getenv('CORS_ORIGINS') else ['*']
        )


class LiveKitManager:
    """Enhanced LiveKit API manager with caching and error handling"""
    
    def __init__(self, config: ServerConfig):
        self.config = config
        self.api_key = os.getenv("LIVEKIT_API_KEY")
        self.api_secret = os.getenv("LIVEKIT_API_SECRET")
        self.server_url = os.getenv("LIVEKIT_URL")
        
        if not all([self.api_key, self.api_secret, self.server_url]):
            raise ValueError("Missing required LiveKit environment variables")
        
        self._room_cache: Dict[str, Any] = {}
        self._cache_timestamp = 0
        
    async def get_api_client(self) -> LiveKitAPI:
        """Get LiveKit API client with proper configuration"""
        return LiveKitAPI(
            url=self.server_url,
            api_key=self.api_key,
            api_secret=self.api_secret
        )
    
    async def get_rooms(self, force_refresh: bool = False) -> List[str]:
        """Get list of active rooms with caching"""
        try:
            current_time = time.time()
            
            # Use cache if available and not expired
            if (not force_refresh and 
                self._cache_timestamp > 0 and 
                current_time - self._cache_timestamp < self.config.cache_timeout):
                return list(self._room_cache.keys())
            
            # Fetch from API
            client = await self.get_api_client()
            try:
                response = await client.room.list_rooms(ListRoomsRequest())
                rooms_data = {}
                
                for room in response.rooms:
                    rooms_data[room.name] = {
                        'sid': room.sid,
                        'name': room.name,
                        'num_participants': room.num_participants,
                        'creation_time': room.creation_time,
                        'turn_password': room.turn_password,
                        'enabled_codecs': room.enabled_codecs,
                        'metadata': room.metadata
                    }
                
                # Update cache
                self._room_cache = rooms_data
                self._cache_timestamp = current_time
                
                logger.info(f"Retrieved {len(rooms_data)} rooms from LiveKit API")
                return list(rooms_data.keys())
                
            finally:
                await client.aclose()
                
        except Exception as e:
            logger.error(f"Error fetching rooms: {e}")
            # Return cached data if available
            return list(self._room_cache.keys()) if self._room_cache else []
    
    async def create_room(self, room_name: str, metadata: Optional[Dict] = None) -> Optional[RoomInfo]:
        """Create a new room with enhanced configuration"""
        try:
            client = await self.get_api_client()
            try:
                room_request = CreateRoomRequest(
                    name=room_name,
                    empty_timeout=300,  # 5 minutes
                    max_participants=self.config.max_room_participants,
                    metadata=json.dumps(metadata or {})
                )
                
                room = await client.room.create_room(room_request)
                logger.info(f"Created room: {room_name}")
                
                # Update cache
                self._room_cache[room_name] = {
                    'sid': room.sid,
                    'name': room.name,
                    'num_participants': 0,
                    'creation_time': int(time.time()),
                    'metadata': metadata or {}
                }
                
                return room
                
            finally:
                await client.aclose()
                
        except Exception as e:
            logger.error(f"Error creating room {room_name}: {e}")
            return None
    
    async def get_room_info(self, room_name: str) -> Optional[Dict]:
        """Get detailed room information"""
        try:
            # Check cache first
            if room_name in self._room_cache:
                return self._room_cache[room_name]
            
            # Refresh cache and check again
            await self.get_rooms(force_refresh=True)
            return self._room_cache.get(room_name)
            
        except Exception as e:
            logger.error(f"Error getting room info for {room_name}: {e}")
            return None
    
    async def generate_room_name(self) -> str:
        """Generate unique room name with collision detection"""
        max_attempts = 10
        
        for _ in range(max_attempts):
            # Generate room name with timestamp for better uniqueness
            timestamp = int(time.time() * 1000) % 100000
            unique_id = str(uuid.uuid4())[:8]
            name = f"{self.config.room_name_prefix}-{timestamp}-{unique_id}"
            
            # Check if room exists
            rooms = await self.get_rooms()
            if name not in rooms:
                return name
        
        # Fallback: use UUID only
        return f"{self.config.room_name_prefix}-{str(uuid.uuid4())}"
    
    def generate_token(self, identity: str, room_name: str, 
                      permissions: Optional[Dict] = None) -> str:
        """Generate JWT token with enhanced security and permissions"""
        try:
            # Calculate expiration time
            exp_time = datetime.now() + timedelta(hours=self.config.token_expiry_hours)
            
            # Default permissions
            default_permissions = {
                'room_join': True,
                'room_list': False,
                'room_record': False,
                'room_admin': False,
                'can_publish': True,
                'can_subscribe': True,
                'can_publish_data': True,
                'hidden': False
            }
            
            # Merge with provided permissions
            if permissions:
                default_permissions.update(permissions)
            
            # Create video grants
            video_grants = api.VideoGrants(
                room_join=default_permissions['room_join'],
                room=room_name,
                room_list=default_permissions['room_list'],
                room_record=default_permissions['room_record'],
                room_admin=default_permissions['room_admin'],
                can_publish=default_permissions['can_publish'],
                can_subscribe=default_permissions['can_subscribe'],
                can_publish_data=default_permissions['can_publish_data'],
                hidden=default_permissions['hidden']
            )
            
            # Generate token
            token = api.AccessToken(self.api_key, self.api_secret) \
                .with_identity(identity) \
                .with_name(identity) \
                .with_grants(video_grants) \
                .with_ttl(timedelta(hours=self.config.token_expiry_hours))
            
            jwt_token = token.to_jwt()
            
            logger.info(f"Generated token for user {identity} in room {room_name}")
            return jwt_token
            
        except Exception as e:
            logger.error(f"Error generating token: {e}")
            raise


def create_app() -> Flask:
    """Create and configure Flask application"""
    config = ServerConfig.from_env()
    
    app = Flask(__name__)
    
    # Configure CORS
    cors_origins = config.cors_origins if config.cors_origins != ['*'] else '*'
    CORS(app, resources={
        r"/*": {
            "origins": cors_origins,
            "methods": ["GET", "POST", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    
    # Configure caching
    try:
        cache_config = {
            'CACHE_TYPE': 'redis',
            'CACHE_REDIS_URL': config.redis_url,
            'CACHE_DEFAULT_TIMEOUT': config.cache_timeout
        }
        app.config.update(cache_config)
        cache = Cache(app)
        logger.info("Redis cache configured successfully")
    except Exception as e:
        logger.warning(f"Redis cache failed, using simple cache: {e}")
        app.config['CACHE_TYPE'] = 'simple'
        cache = Cache(app)
    
    # Configure rate limiting
    try:
        limiter = Limiter(
            app,
            key_func=get_remote_address,
            default_limits=[config.rate_limit],
            storage_uri=config.redis_url
        )
        logger.info("Rate limiting configured successfully")
    except Exception as e:
        logger.warning(f"Rate limiting failed: {e}")
        limiter = None
    
    # Configure proxy support for production
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)
    
    # Initialize LiveKit manager
    livekit_manager = LiveKitManager(config)
    
    # Store config and manager in app context
    app.config['APP_CONFIG'] = config
    app.config['LIVEKIT_MANAGER'] = livekit_manager
    app.config['CACHE'] = cache
    app.config['LIMITER'] = limiter
    
    return app


def async_route(f):
    """Decorator for async route handlers"""
    @wraps(f)
    def wrapper(*args, **kwargs):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(f(*args, **kwargs))
        finally:
            loop.close()
    return wrapper


def validate_request(required_params: List[str] = None, 
                    optional_params: List[str] = None):
    """Decorator for request validation"""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            try:
                # Validate required parameters
                if required_params:
                    for param in required_params:
                        if not request.args.get(param) and not request.json.get(param, None) if request.json else True:
                            return jsonify({
                                'error': 'Missing required parameter',
                                'parameter': param,
                                'status': 'error'
                            }), 400
                
                return f(*args, **kwargs)
                
            except Exception as e:
                logger.error(f"Request validation error: {e}")
                return jsonify({
                    'error': 'Request validation failed',
                    'message': str(e),
                    'status': 'error'
                }), 400
        return wrapper
    return decorator


# Create Flask app
app = create_app()
config = app.config['APP_CONFIG']
livekit_manager = app.config['LIVEKIT_MANAGER']
cache = app.config['CACHE']
limiter = app.config['LIMITER']


@app.route("/health")
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '2.0.0'
    })


@app.route("/getToken")
@async_route
async def get_token():
    """Enhanced token generation endpoint"""
    try:
        # Get parameters
        identity = request.args.get("name", request.args.get("identity", f"user-{secrets.token_hex(4)}"))
        room_name = request.args.get("room", None)
        permissions_str = request.args.get("permissions", None)
        
        # Parse permissions if provided
        permissions = None
        if permissions_str:
            try:
                permissions = json.loads(permissions_str)
            except json.JSONDecodeError:
                logger.warning(f"Invalid permissions JSON: {permissions_str}")
        
        # Generate or validate room name
        if not room_name:
            room_name = await livekit_manager.generate_room_name()
            
            # Create the room
            room_info = await livekit_manager.create_room(
                room_name, 
                metadata={'created_by': identity, 'created_at': datetime.now().isoformat()}
            )
            
            if not room_info:
                return jsonify({
                    'error': 'Failed to create room',
                    'status': 'error'
                }), 500
        
        # Generate token
        token = livekit_manager.generate_token(identity, room_name, permissions)
        
        # Get room information
        room_info = await livekit_manager.get_room_info(room_name)
        
        response_data = {
            'token': token,
            'identity': identity,
            'room_name': room_name,
            'server_url': livekit_manager.server_url,
            'expires_in': config.token_expiry_hours * 3600,  # seconds
            'room_info': room_info,
            'status': 'success'
        }
        
        logger.info(f"Token generated for {identity} in room {room_name}")
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Error in get_token: {e}")
        return jsonify({
            'error': 'Token generation failed',
            'message': str(e),
            'status': 'error'
        }), 500


@app.route("/createRoom", methods=['POST'])
@async_route
async def create_room():
    """Create a new room endpoint"""
    try:
        data = request.get_json() or {}
        room_name = data.get('room_name') or await livekit_manager.generate_room_name()
        metadata = data.get('metadata', {})
        
        # Add creation metadata
        metadata.update({
            'created_at': datetime.now().isoformat(),
            'created_via': 'api'
        })
        
        room_info = await livekit_manager.create_room(room_name, metadata)
        
        if room_info:
            return jsonify({
                'room_name': room_name,
                'room_sid': room_info.sid,
                'metadata': metadata,
                'status': 'success'
            })
        else:
            return jsonify({
                'error': 'Failed to create room',
                'status': 'error'
            }), 500
            
    except Exception as e:
        logger.error(f"Error creating room: {e}")
        return jsonify({
            'error': 'Room creation failed',
            'message': str(e),
            'status': 'error'
        }), 500


@app.route("/listRooms")
@async_route
async def list_rooms():
    """List all active rooms"""
    try:
        force_refresh = request.args.get('refresh', 'false').lower() == 'true'
        rooms = await livekit_manager.get_rooms(force_refresh=force_refresh)
        
        # Get detailed room information
        room_details = []
        for room_name in rooms:
            room_info = await livekit_manager.get_room_info(room_name)
            if room_info:
                room_details.append(room_info)
        
        return jsonify({
            'rooms': room_details,
            'count': len(room_details),
            'status': 'success'
        })
        
    except Exception as e:
        logger.error(f"Error listing rooms: {e}")
        return jsonify({
            'error': 'Failed to list rooms',
            'message': str(e),
            'status': 'error'
        }), 500


@app.route("/roomInfo/<room_name>")
@async_route
async def room_info(room_name: str):
    """Get detailed information about a specific room"""
    try:
        room_data = await livekit_manager.get_room_info(room_name)
        
        if room_data:
            return jsonify({
                'room_info': room_data,
                'status': 'success'
            })
        else:
            return jsonify({
                'error': 'Room not found',
                'room_name': room_name,
                'status': 'error'
            }), 404
            
    except Exception as e:
        logger.error(f"Error getting room info: {e}")
        return jsonify({
            'error': 'Failed to get room information',
            'message': str(e),
            'status': 'error'
        }), 500


@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'error': 'Endpoint not found',
        'status': 'error'
    }), 404


@app.errorhandler(429)
def rate_limit_exceeded(error):
    return jsonify({
        'error': 'Rate limit exceeded',
        'status': 'error',
        'retry_after': getattr(error, 'retry_after', None)
    }), 429


@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {error}")
    return jsonify({
        'error': 'Internal server error',
        'status': 'error'
    }), 500


def main():
    """Main function to run the server"""
    try:
        logger.info(f"Starting enhanced LiveKit server on {config.host}:{config.port}")
        logger.info(f"Debug mode: {config.debug}")
        logger.info(f"CORS origins: {config.cors_origins}")
        
        app.run(
            host=config.host,
            port=config.port,
            debug=config.debug,
            threaded=True
        )
        
    except KeyboardInterrupt:
        logger.info("Server shutdown requested")
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        raise


if __name__ == "__main__":
    main()