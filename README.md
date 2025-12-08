# DayZ Server Browser

A real-time server browser application inspired by DayZ's multiplayer server selection interface. Built from concept to working prototype in approximately 2 hours with the assistance of Claude (Anthropic AI).

![Server Browser Screenshot](screenshot.png)

## Features

- 🔄 Real-time server updates via WebSocket
- 🔍 Advanced filtering (map, ping, player count, server name)
- 📊 Live statistics dashboard
- 🎨 Modern UI with Tailwind CSS
- 💾 SQLite database for persistent storage
- 🚀 Fast nginx reverse proxy
- 🎮 BattleEye, password protection, and mod indicators

## Software Requirements

### Required Software

- **Python 3.8+** - [Download Python](https://www.python.org/downloads/)
- **nginx (latest stable)** - [Download nginx for Windows](https://nginx.org/en/download.html)
- **Git Bash or MinGW** (recommended for Windows) - [Download Git](https://git-scm.com/downloads)

### Python Packages

All required packages are listed in `requirements.txt`:
- FastAPI
- Uvicorn
- Colorama (for colored console output on Windows)

## Installation

### 1. Install Python

Download and install Python 3.8 or higher from [python.org](https://www.python.org/downloads/).

**IMPORTANT:** During installation, check the box that says **"Add Python to PATH"**

![Add Python to PATH](https://docs.python.org/3/_images/win_installer.png)

If you've already installed Python without adding it to PATH, see [Adding to PATH Post-Install](#adding-to-path-post-install) below.

### 2. Install nginx

1. Download the latest stable Windows version from [nginx.org](https://nginx.org/en/download.html)
2. Extract the ZIP file to a location like `C:\nginx`
3. Add nginx to your PATH (see instructions below)

#### Adding nginx to PATH during setup:

1. Right-click **This PC** → **Properties**
2. Click **Advanced system settings**
3. Click **Environment Variables**
4. Under **System variables**, find and select **Path**
5. Click **Edit** → **New**
6. Add the path to your nginx folder (e.g., `C:\nginx`)
7. Click **OK** on all dialogs
8. **Restart any open terminals** for changes to take effect

### 3. Install Python Dependencies

Open a terminal in the project directory and run:

```bash
pip install -r requirements.txt
```

Or on some systems:

```bash
python -m pip install -r requirements.txt
```

### 4. Verify Installation

Test that everything is in your PATH:

```bash
# Check Python
python --version

# Check nginx
nginx -v
```

If either command fails, see [Adding to PATH Post-Install](#adding-to-path-post-install) below.

## Project Structure

```
ServerBrowser/
├── api/                    # Backend API files
│   └── server.py           #   FastAPI backend
├── data/                   # Database and data files
│   ├── dayz_servers.db     #   SQLite database (auto-created)
│   ├── servers_data.csv    #   Initial server data
│   └── schema.sql          #   Database schema (for reference)
├── logs/                   # nginx logs (auto-created)
├── temp/                   # nginx temp files (auto-created)
├── nginx/                  # nginx configuration
│   ├── nginx.conf          #   Main nginx config
│   └── mime.types          #   MIME types
├── web/                    # Frontend files
│   └── index.html          #   Main UI
├── api.cmd                 # Start the API server
├── nginx-start.cmd         # Start nginx
├── nginx-stop.cmd          # Stop nginx
├── requirements.txt        # Python dependencies
└── README.md               # This file
```

## Running the Application

### Start the Backend API

```bash
api.cmd
```

This starts the FastAPI server on `http://localhost:8000`

You should see colored console output indicating:
- Database initialization
- Server data loading
- Background update task started

### Start nginx

```bash
nginx-start.cmd
```

This starts nginx on `http://localhost:9001`

### Access the Application

Open your browser and navigate to:

```
http://localhost:9001
```

### Stop the Application

To stop nginx:

```bash
nginx-stop.cmd
```

To stop the API server, press `Ctrl+C` in the terminal (or close the terminal window).

## Adding to PATH Post-Install

If you forgot to add Python or nginx to PATH during installation:

### Windows 10/11

1. Press `Win + X` and select **System**
2. Click **Advanced system settings** (on the right)
3. Click **Environment Variables**
4. Under **System variables**, find and select **Path**
5. Click **Edit**
6. Click **New** and add the path to Python:
   - Default location: `C:\Users\<YourUsername>\AppData\Local\Programs\Python\Python3xx`
   - Also add: `C:\Users\<YourUsername>\AppData\Local\Programs\Python\Python3xx\Scripts`
7. Click **New** again and add the path to nginx:
   - Example: `C:\nginx`
8. Click **OK** on all dialogs
9. **Restart any open terminals** for changes to take effect

### Verify PATH Changes

Open a **new** terminal and test:

```bash
python --version
nginx -v
```

Both should now work without errors.

## Troubleshooting

### nginx won't start

```bash
# Test the configuration
nginx -t -c nginx/nginx.conf

# Check if nginx is already running
tasklist | findstr nginx

# Force kill any existing nginx processes
taskkill /F /IM nginx.exe
```

### API server errors

```bash
# Make sure you're in the project directory
cd /path/to/ServerBrowser

# Check if port 8000 is already in use
netstat -ano | findstr :8000

# Verify Python packages are installed
pip list
```

### "Command not found" errors

This usually means Python or nginx are not in your PATH. See [Adding to PATH Post-Install](#adding-to-path-post-install) above.

### Database issues

If you need to reset the database:

```bash
# Delete the database file
del data\dayz_servers.db

# Restart the API - it will recreate from CSV
api.cmd
```

## Configuration

### Backend (server.py)

- Default port: `8000`
- Database: `data/dayz_servers.db`
- Update interval: 5 seconds

### nginx (nginx/nginx.conf)

- Frontend port: `9001`
- Proxies `/api/` to backend on port 8000
- Proxies `/ws` (WebSocket) to backend on port 8000
- Serves static files from `web/` directory

### Database

The SQLite database is automatically created on first run. To add more servers, edit `data/servers_data.csv` and delete the database file to force a reimport.

## Development

### Adding New Servers

1. Edit `data/servers_data.csv`
2. Delete `data/dayz_servers.db`
3. Restart the API with `api.cmd`

### Modifying the UI

Edit `web/index.html` - changes take effect immediately (just refresh your browser).

### Modifying the API

Edit `server.py` and restart the API with `api.cmd`.

## Acknowledgements

### DayZ & Bohemia Interactive

This project was inspired by the excellent server browser design in **DayZ**, the survival game by Bohemia Interactive. DayZ is an intense multiplayer survival experience where players must navigate a post-apocalyptic world filled with zombies, hostile players, and the constant struggle for resources.

- **Game Website**: [dayz.com](https://www.dayz.com/)
- **Steam Page**: [DayZ on Steam](https://store.steampowered.com/app/221100/DayZ/)

*This is a fan project and is not affiliated with or endorsed by Bohemia Interactive.*

### Minimax AI

The frontend UI was generated with assistance from **Minimax AI**, helping to create the modern, responsive server browser interface with Tailwind CSS styling and real-time WebSocket integration.  It took **30 seconds** from a simple prompt !

Learn more about Minimax at [minimax.ai](https://www.minimax.ai)

### Claude (Anthropic)

The rest of the stack was built and brought to a running state with the assistance of **Claude** (Anthropic's AI assistant). From initial concept to a fully functional application running on MY COMPUTER in approximately **2 hours**. 

I started by specifyig the basic concept, and specifying the basic API tech stack (python/fastapi/async) + the prebuilt frontend UI from MinMax.  I also specified that it use an SQL engine of it's choice.

Claude then helped with:

- Auxiliary python library selection
- API and data layer implementation (FastAPI backend, nginx configuration)
- Rewriting the front-end to integrate into the API layer
- SQLite database schema and test data extraction from the example data in the initial demo.
- Real-time WebSocket integration
- Windows-specific troubleshooting (PATH issues, nginx configuration, colorama integration)
- Documentation

**Development Time**: ~2 hours from concept to working application

Learn more about Claude at [claude.ai](https://claude.ai)

## License

This project is provided as-is for educational and demonstration purposes. The DayZ name and game are property of Bohemia Interactive.

## Support

If you encounter issues:

1. Check the [Troubleshooting](#troubleshooting) section
2. Verify all software is properly installed and in PATH
3. Check that ports 8000 and 9001 are not in use by other applications
4. Review the console output for error messages

---

**Built with** ❤️ **using Python, FastAPI, nginx, and Claude AI**
