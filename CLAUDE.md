```
# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.
```

## Repository Overview

This is the **M5-Git-Doc Project** - a tool for fetching M5Stack-related project documentation from the DeepWiki platform using the MCP (Model Context Protocol). The tool automatically retrieves and saves Wiki content as Markdown files in local directories. The documentation directories are maintained by the local generator and are not synchronized by Git pull.

## Key Project Structure

```
m5-git-doc/
├── get_from_deepwiki.py      # Main program entry point
├── M5CardPuter/              # M5CardPuter project documentation
├── M5GFX/                    # M5GFX graphics library documentation
├── M5Stack/                  # M5Stack core library documentation
├── M5Unified/                # M5Unified unified library documentation
├── M5Unit-ENV/               # M5Unit-ENV environmental sensor documentation
├── M5UnitUnified/            # M5UnitUnified device interface documentation
├── StackChan/                # StackChan open-source robot project documentation
└── StackFlow/                # StackFlow modular development platform documentation
```

## Development Setup

### Installation

Requires Python 3.7 or higher:
```bash
pip install mcp
```

### Running the Tool

**Main Execution:**
```bash
python get_from_deepwiki.py
```

**Configuration:**
Edit `get_from_deepwiki.py` to modify the `REPOS` list (lines 8-17) to select which projects to fetch documentation for.

## Core Functionality

The main script `get_from_deepwiki.py` uses:
- **MCP (Model Context Protocol)** to communicate with DeepWiki server
- **MCP Streamable HTTP** for asynchronous communication
- **Markdown parsing and generation** to format the retrieved content
- **Automatic directory creation** for storing documentation

The generator overwrites returned pages and preserves existing pages that are not returned. It does not delete documentation files.

## Key Commands

| Command | Purpose |
|---------|---------|
| `pip install mcp` | Install required dependencies |
| `python get_from_deepwiki.py` | Run the documentation fetching tool |

## Important Files and Directories

- **`get_from_deepwiki.py`**: Main entry point with async processing logic
- Project directories (M5CardPuter/, M5Stack/, etc.): Contain downloaded Markdown documentation
