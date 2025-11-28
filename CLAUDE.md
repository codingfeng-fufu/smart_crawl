# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an **AI-powered intelligent web crawler system** (课程设计/计算机网络课程设计) that uses GLM-4 (Large Language Model) for semantic understanding and automatic website navigation. It's a sophisticated academic project demonstrating advanced socket programming and network protocol implementation.

## Key Technologies

- **Backend**: Python 3.x with FastAPI framework
- **Socket Programming**: Custom TCP protocol (port 9527), HTTP implementation using raw sockets
- **AI Integration**: GLM-4 API for semantic understanding
- **HTML Parsing**: BeautifulSoup4 + lxml
- **Architecture**: Multi-layered with 6 specialized AI agents

## Common Development Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Start Socket server (TCP:9527) - Core socket programming server
python smart_crawler/server.py

# Start FastAPI REST server (HTTP:8000) - For web API and WebSocket
python start_api.py

# Run client demo
python smart_crawler/client.py
python demo_crawl.py

# Run tests (pytest framework available)
pytest
```

## Architecture Overview

The system uses a **multi-layered architecture** with clear separation of concerns:

1. **Communication Layer**: Dual interface - Socket Server (TCP:9527) + FastAPI REST (HTTP:8000)
2. **Orchestrator Layer**: Central scheduling engine managing task flow
3. **Agent Layer**: 6 specialized AI agents working in sequence:
   - IntentRecognizer Agent: Analyzes fuzzy user input → generates precise prompts
   - Navigator Agent: Selects most promising URLs to crawl (score-based)
   - Extractor Agent: Identifies and extracts target data from pages
   - Pruner Agent: Decides when to abandon unproductive branches
   - Formatter Agent: Cleans and structures output data
   - Evaluator Agent: Assesses result quality and completeness
4. **LLM Layer**: GLM-4 API integration for semantic understanding

## Critical Implementation Details

### Socket Protocol Implementation
The custom binary protocol (`network/protocol.py`) uses:
- Magic number (0xCAFE) for frame validation
- Fixed header format: 2 bytes magic + 1 version + 1 type + 4 length
- JSON payload with UTF-8 encoding
- Connection-oriented, multithreaded handling

### HTTP Manual Implementation
Raw socket HTTP client (`network/socket_fetcher.py`) manually implements:
- TCP connection establishment with SSL support
- HTTP/1.1 request construction
- Response parsing (status line, headers, chunked encoding)
- Error handling and timeouts

### Agent System Design
All agents (`agents/base.py`) follow a common pattern:
- System prompt template (role definition)
- Input formatting (structured data to LLM prompt)
- LLM interaction with configurable parameters
- Output parsing (LLM response to structured result)

### State Management
Thread-safe components manage:
- Visited URLs tracking (`storage/state_manager.py`)
- Priority task queue (`storage/task_queue.py`)
- Crawl result aggregation (`storage/result_store.py`)

## Environment Configuration

Key configuration via `.env` file:
```
GLM_API_KEY              # Required for LLM functionality
SOCKET_HOST=0.0.0.0      # Socket server bind address
SOCKET_PORT=9527         # Socket server port
API_HOST=0.0.0.0         # FastAPI server bind address
API_PORT=8000           # FastAPI server port
RESULTS_DIR=./results   # Storage for crawl results
LOGS_DIR=./logs         # Log file location
LOG_LEVEL=INFO          # Logging level
```

## Development Guidelines

When working on this codebase:

1. **Socket programming changes**: Test both client and server components, verify protocol compatibility
2. **Agent modifications**: Maintain consistent input/output formats as defined in `core/types.py`
3. **LLM integration**: Update system prompts carefully, test with various input scenarios
4. **Multi-threading**: Ensure thread safety in shared state management components
5. **Error handling**: Follow established patterns in handler functions for consistent error responses

## Testing Approach

- Unit tests focus on individual components (agents, protocol parsing, state management)
- Integration tests verify end-to-end socket communication
- API tests check FastAPI endpoints and WebSocket functionality
- Mock GLM API responses for reliable testing without external dependencies

## Deployment Notes

- Both servers can run independently - Socket server handles custom protocol, FastAPI provides web interface
- Results are stored as JSON files in `RESULTS_DIR`
- Logs use structured format with colored output (colorlog)
- Graceful shutdown handling for active connections