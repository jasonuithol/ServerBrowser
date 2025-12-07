from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import asyncio
import random
from datetime import datetime
import sqlite3
import csv
from contextlib import contextmanager
from pathlib import Path

# Colorama for Windows console colors
try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    # Fallback if colorama not installed
    class Fore:
        RED = GREEN = YELLOW = BLUE = CYAN = MAGENTA = WHITE = ''
    class Style:
        RESET_ALL = BRIGHT = ''
    HAS_COLOR = False

app = FastAPI(title="DayZ Server Browser API")

# CORS middleware to allow frontend connections
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database configuration - now in data folder
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)  # Create data folder if it doesn't exist
DB_PATH = DATA_DIR / "dayz_servers.db"
CSV_PATH = DATA_DIR / "servers_data.csv"

# Colored logging helpers
def log_info(message: str):
    print(f"{Fore.CYAN}[INFO]{Style.RESET_ALL} {message}")

def log_success(message: str):
    print(f"{Fore.GREEN}[SUCCESS]{Style.RESET_ALL} {message}")

def log_warning(message: str):
    print(f"{Fore.YELLOW}[WARNING]{Style.RESET_ALL} {message}")

def log_error(message: str):
    print(f"{Fore.RED}[ERROR]{Style.RESET_ALL} {message}")

def log_debug(message: str):
    print(f"{Fore.MAGENTA}[DEBUG]{Style.RESET_ALL} {message}")

# Models
class Server(BaseModel):
    id: str
    name: str
    map: str
    players: int
    max_players: int
    ping: int
    version: str
    time: str
    perspective: str
    mods: List[str]
    ip: str
    port: int
    battleye: bool
    password_protected: bool
    veteran: bool

class ServerFilter(BaseModel):
    search: Optional[str] = None
    map: Optional[str] = None
    show_full: bool = True
    show_empty: bool = True
    max_ping: int = 999

# Database utilities
@contextmanager
def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def init_database():
    """Initialize database with schema"""
    log_info(f"Initializing database at: {DB_PATH}")
    
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Create servers table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS servers (
                id VARCHAR(50) PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                map VARCHAR(50) NOT NULL,
                players INTEGER NOT NULL DEFAULT 0,
                max_players INTEGER NOT NULL,
                ping INTEGER NOT NULL,
                version VARCHAR(20) NOT NULL,
                time VARCHAR(10) NOT NULL,
                perspective VARCHAR(20) NOT NULL,
                ip VARCHAR(50) NOT NULL,
                port INTEGER NOT NULL,
                battleye BOOLEAN NOT NULL DEFAULT 0,
                password_protected BOOLEAN NOT NULL DEFAULT 0,
                veteran BOOLEAN NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create server_mods table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS server_mods (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                server_id VARCHAR(50) NOT NULL,
                mod_name VARCHAR(100) NOT NULL,
                FOREIGN KEY (server_id) REFERENCES servers(id) ON DELETE CASCADE
            )
        """)
        
        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_servers_map ON servers(map)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_servers_players ON servers(players)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_servers_ping ON servers(ping)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_server_mods_server_id ON server_mods(server_id)")
        
        conn.commit()
        log_success("Database schema initialized")

def load_data_from_csv():
    """Load server data from CSV file"""
    if not CSV_PATH.exists():
        log_warning(f"CSV file not found at: {CSV_PATH}")
        log_info("Database will be empty or use existing data")
        return
    
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Check if data already exists
        cursor.execute("SELECT COUNT(*) FROM servers")
        count = cursor.fetchone()[0]
        
        if count > 0:
            log_info(f"Database already contains {count} servers, skipping CSV import")
            return
        
        log_info(f"Loading data from: {CSV_PATH}")
        
        with open(CSV_PATH, 'r') as file:
            reader = csv.DictReader(file)
            server_count = 0
            
            for row in reader:
                # Insert server
                cursor.execute("""
                    INSERT INTO servers (id, name, map, players, max_players, ping, version, 
                                       time, perspective, ip, port, battleye, password_protected, veteran)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    row['id'], row['name'], row['map'], int(row['players']), 
                    int(row['max_players']), int(row['ping']), row['version'],
                    row['time'], row['perspective'], row['ip'], int(row['port']),
                    int(row['battleye']), int(row['password_protected']), int(row['veteran'])
                ))
                
                # Insert mods if any
                if row['mods']:
                    mods = [m.strip() for m in row['mods'].split(',') if m.strip()]
                    for mod in mods:
                        cursor.execute("""
                            INSERT INTO server_mods (server_id, mod_name)
                            VALUES (?, ?)
                        """, (row['id'], mod))
                
                server_count += 1
        
        conn.commit()
        log_success(f"Loaded {server_count} servers from CSV")

def get_all_servers() -> List[Server]:
    """Retrieve all servers from database"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM servers")
        servers = []
        
        for row in cursor.fetchall():
            # Get mods for this server
            cursor.execute(
                "SELECT mod_name FROM server_mods WHERE server_id = ?",
                (row['id'],)
            )
            mods = [mod_row['mod_name'] for mod_row in cursor.fetchall()]
            
            servers.append(Server(
                id=row['id'],
                name=row['name'],
                map=row['map'],
                players=row['players'],
                max_players=row['max_players'],
                ping=row['ping'],
                version=row['version'],
                time=row['time'],
                perspective=row['perspective'],
                ip=row['ip'],
                port=row['port'],
                battleye=bool(row['battleye']),
                password_protected=bool(row['password_protected']),
                veteran=bool(row['veteran']),
                mods=mods
            ))
        
        return servers

def update_server_stats(server_id: str, players: int, ping: int):
    """Update server player count and ping"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE servers 
            SET players = ?, ping = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (players, ping, server_id))
        conn.commit()

# WebSocket manager for real-time updates
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        log_info(f"WebSocket client connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        log_info(f"WebSocket client disconnected. Total connections: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

# Background task to simulate server updates
async def update_servers():
    while True:
        await asyncio.sleep(5)  # Update every 5 seconds
        
        servers = get_all_servers()
        
        if not servers:
            await asyncio.sleep(5)
            continue
        
        # Randomly update some servers
        updated_count = 0
        for server in random.sample(servers, k=min(5, len(servers))):
            # Update player counts
            if random.random() > 0.5:
                change = random.randint(-3, 3)
                new_players = max(0, min(server.max_players, server.players + change))
            else:
                new_players = server.players
            
            # Update ping
            new_ping = max(1, server.ping + random.randint(-10, 10))
            
            update_server_stats(server.id, new_players, new_ping)
            updated_count += 1
        
        # Broadcast update
        await manager.broadcast({
            "type": "server_update",
            "timestamp": datetime.now().isoformat()
        })
        
        log_debug(f"Updated {updated_count} servers")

@app.on_event("startup")
async def startup_event():
    log_info("=" * 60)
    log_info("DayZ Server Browser API - Starting Up")
    log_info("=" * 60)
    
    init_database()
    load_data_from_csv()
    
    # Show startup info
    servers = get_all_servers()
    log_success(f"Server ready with {len(servers)} servers in database")
    log_info(f"Data directory: {DATA_DIR.absolute()}")
    log_info(f"Database file: {DB_PATH.name}")
    
    if not HAS_COLOR:
        log_warning("Colorama not installed - install with: pip install colorama")
    
    # Start background tasks
    asyncio.create_task(update_servers())
    log_info("Background update task started")
    log_info("=" * 60)

# REST Endpoints
@app.get("/")
async def root():
    return {
        "message": "DayZ Server Browser API",
        "version": "1.0",
        "database": "SQLite",
        "data_location": str(DATA_DIR.absolute())
    }

@app.get("/servers", response_model=List[Server])
async def get_servers(
    search: Optional[str] = Query(None),
    map: Optional[str] = Query(None),
    show_full: bool = Query(True),
    show_empty: bool = Query(True),
    max_ping: int = Query(999)
):
    """Get filtered list of servers"""
    filtered = get_all_servers()
    
    # Apply filters
    if search:
        search_lower = search.lower()
        filtered = [s for s in filtered if search_lower in s.name.lower()]
    
    if map:
        filtered = [s for s in filtered if s.map == map]
    
    if not show_full:
        filtered = [s for s in filtered if s.players < s.max_players]
    
    if not show_empty:
        filtered = [s for s in filtered if s.players > 0]
    
    filtered = [s for s in filtered if s.ping <= max_ping]
    
    return filtered

@app.get("/servers/{server_id}", response_model=Server)
async def get_server(server_id: str):
    """Get specific server details"""
    servers = get_all_servers()
    for server in servers:
        if server.id == server_id:
            return server
    return {"error": "Server not found"}

@app.get("/maps")
async def get_maps():
    """Get list of available maps"""
    servers = get_all_servers()
    maps = list(set(s.map for s in servers))
    return {"maps": sorted(maps)}

@app.get("/stats")
async def get_stats():
    """Get overall statistics"""
    servers = get_all_servers()
    total_players = sum(s.players for s in servers)
    total_slots = sum(s.max_players for s in servers)
    
    return {
        "total_servers": len(servers),
        "total_players": total_players,
        "total_slots": total_slots,
        "maps": len(set(s.map for s in servers))
    }

# WebSocket endpoint for real-time updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        # Send initial data
        servers = get_all_servers()
        await websocket.send_json({
            "type": "initial",
            "servers": [s.model_dump() for s in servers]
        })
        
        # Keep connection alive and listen for messages
        while True:
            data = await websocket.receive_text()
            # Echo or handle client messages if needed
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    
    print(f"{Fore.CYAN}")
    print("=" * 60)
    print("  DayZ Server Browser API")
    print("=" * 60)
    print(f"{Style.RESET_ALL}")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)