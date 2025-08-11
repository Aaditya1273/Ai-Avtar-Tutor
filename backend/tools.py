import asyncio
import logging
import os
import re
import json
import subprocess
import platform
import webbrowser
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from urllib.parse import urlparse, quote_plus
from dataclasses import dataclass
import tempfile
import hashlib
from pathlib import Path

from livekit.agents import function_tool, RunContext
import aiohttp
import aiofiles

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ToolConfig:
    """Configuration for enhanced tools"""
    max_url_length: int = 2048
    allowed_schemes: List[str] = None
    blocked_domains: List[str] = None
    request_timeout: int = 30
    max_file_size: int = 100 * 1024 * 1024  # 100MB
    temp_dir: str = None
    enable_security_checks: bool = True
    
    def __post_init__(self):
        if self.allowed_schemes is None:
            self.allowed_schemes = ['http', 'https', 'ftp', 'file']
        if self.blocked_domains is None:
            self.blocked_domains = ['localhost', '127.0.0.1', '0.0.0.0']
        if self.temp_dir is None:
            self.temp_dir = tempfile.gettempdir()

# Global configuration
config = ToolConfig()

class SecurityValidator:
    """Security validation for URLs and requests"""
    
    @staticmethod
    def validate_url(url: str) -> tuple[bool, str]:
        """Validate URL for security and format"""
        try:
            if len(url) > config.max_url_length:
                return False, f"URL too long (max {config.max_url_length} characters)"
            
            parsed = urlparse(url)
            
            # Check scheme
            if parsed.scheme.lower() not in config.allowed_schemes:
                return False, f"Scheme '{parsed.scheme}' not allowed"
            
            # Check for blocked domains
            if config.enable_security_checks:
                hostname = parsed.hostname or parsed.netloc
                if hostname and hostname.lower() in config.blocked_domains:
                    return False, f"Domain '{hostname}' is blocked"
            
            # Basic malicious pattern detection
            malicious_patterns = [
                r'javascript:',
                r'data:.*base64',
                r'vbscript:',
                r'file:///etc',
                r'file:///proc',
                r'file:///sys'
            ]
            
            for pattern in malicious_patterns:
                if re.search(pattern, url, re.IGNORECASE):
                    return False, "Potentially malicious URL pattern detected"
            
            return True, "URL is valid"
            
        except Exception as e:
            return False, f"URL validation error: {str(e)}"
    
    @staticmethod
    def is_safe_domain(url: str) -> bool:
        """Check if domain is considered safe"""
        try:
            parsed = urlparse(url)
            hostname = parsed.hostname
            
            if not hostname:
                return False
                
            # Check against common safe domains
            safe_domains = [
                'google.com', 'youtube.com', 'github.com', 'stackoverflow.com',
                'wikipedia.org', 'reddit.com', 'twitter.com', 'facebook.com',
                'linkedin.com', 'microsoft.com', 'apple.com', 'amazon.com'
            ]
            
            return any(hostname.endswith(domain) for domain in safe_domains)
            
        except:
            return False


class BrowserManager:
    """Enhanced browser management with cross-platform support"""
    
    @staticmethod
    def get_available_browsers() -> Dict[str, str]:
        """Get available browsers on the system"""
        browsers = {}
        system = platform.system().lower()
        
        if system == "windows":
            browser_paths = {
                'chrome': [
                    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
                ],
                'firefox': [
                    r"C:\Program Files\Mozilla Firefox\firefox.exe",
                    r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe"
                ],
                'edge': [
                    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
                ]
            }
        elif system == "darwin":  # macOS
            browser_paths = {
                'chrome': ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"],
                'firefox': ["/Applications/Firefox.app/Contents/MacOS/firefox"],
                'safari': ["/Applications/Safari.app/Contents/MacOS/Safari"]
            }
        else:  # Linux
            browser_paths = {
                'chrome': ["google-chrome", "chromium-browser"],
                'firefox': ["firefox"],
                'brave': ["brave-browser"]
            }
        
        for browser, paths in browser_paths.items():
            for path in paths:
                if os.path.exists(path) or (system == "linux" and subprocess.run(
                    ["which", path], capture_output=True).returncode == 0):
                    browsers[browser] = path
                    break
        
        return browsers
    
    @staticmethod
    async def open_with_specific_browser(url: str, browser_name: str = None) -> tuple[bool, str]:
        """Open URL with specific browser"""
        try:
            browsers = BrowserManager.get_available_browsers()
            
            if browser_name and browser_name.lower() in browsers:
                browser_path = browsers[browser_name.lower()]
                subprocess.Popen([browser_path, url])
                return True, f"Opened {url} in {browser_name}"
            else:
                # Use default browser
                webbrowser.open(url)
                return True, f"Opened {url} in default browser"
                
        except Exception as e:
            return False, f"Failed to open browser: {str(e)}"


class WebContentFetcher:
    """Fetch and analyze web content"""
    
    @staticmethod
    async def get_page_info(url: str) -> Dict[str, Any]:
        """Get basic information about a web page"""
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=config.request_timeout)) as session:
                async with session.head(url) as response:
                    info = {
                        'url': url,
                        'status_code': response.status,
                        'content_type': response.headers.get('content-type', 'unknown'),
                        'content_length': response.headers.get('content-length', 'unknown'),
                        'server': response.headers.get('server', 'unknown'),
                        'last_modified': response.headers.get('last-modified', 'unknown'),
                        'is_accessible': response.status == 200
                    }
                    return info
        except Exception as e:
            return {'url': url, 'error': str(e), 'is_accessible': False}
    
    @staticmethod
    async def download_file(url: str, filename: str = None) -> tuple[bool, str, str]:
        """Download file from URL"""
        try:
            if not filename:
                parsed = urlparse(url)
                filename = os.path.basename(parsed.path) or f"download_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            file_path = os.path.join(config.temp_dir, filename)
            
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=config.request_timeout)) as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        content_length = int(response.headers.get('content-length', 0))
                        
                        if content_length > config.max_file_size:
                            return False, f"File too large: {content_length} bytes", ""
                        
                        async with aiofiles.open(file_path, 'wb') as f:
                            async for chunk in response.content.iter_chunked(8192):
                                await f.write(chunk)
                        
                        return True, f"Downloaded to {file_path}", file_path
                    else:
                        return False, f"HTTP {response.status}", ""
                        
        except Exception as e:
            return False, f"Download failed: {str(e)}", ""


# Enhanced function tools

@function_tool
async def open_url(url: str, context: RunContext, browser: str = None) -> str:
    """
    Opens a URL in the user's web browser with enhanced security and options.
    
    Args:
        url: The URL to open
        browser: Optional specific browser to use ('chrome', 'firefox', 'edge', 'safari')
    """
    try:
        logger.info(f"Attempting to open URL: {url}")
        
        # Validate URL
        is_valid, validation_msg = SecurityValidator.validate_url(url)
        if not is_valid:
            logger.warning(f"URL validation failed: {validation_msg}")
            return f"❌ Cannot open URL: {validation_msg}"
        
        # Get page info first
        page_info = await WebContentFetcher.get_page_info(url)
        
        if not page_info.get('is_accessible'):
            logger.warning(f"URL not accessible: {url}")
            return f"⚠️ URL appears to be inaccessible. Opening anyway: {url}"
        
        # Open with browser
        success, message = await BrowserManager.open_with_specific_browser(url, browser)
        
        if success:
            # Include page info in response
            content_type = page_info.get('content_type', 'unknown')
            status_info = f" (Status: {page_info.get('status_code', 'unknown')}, Type: {content_type})"
            return f"✅ {message}{status_info}"
        else:
            return f"❌ {message}"
            
    except Exception as e:
        logger.error(f"Error opening URL {url}: {e}")
        return f"❌ Failed to open {url}. Error: {str(e)}"


@function_tool
async def search_web(query: str, context: RunContext, engine: str = "google", results: int = 3) -> str:
    """
    Perform a web search and optionally open results.
    
    Args:
        query: Search query
        engine: Search engine to use ('google', 'bing', 'duckduckgo')
        results: Number of results to show (1-10)
    """
    try:
        logger.info(f"Web search: {query} using {engine}")
        
        # Limit results
        results = max(1, min(results, 10))
        
        # Build search URL
        encoded_query = quote_plus(query)
        search_urls = {
            'google': f"https://www.google.com/search?q={encoded_query}",
            'bing': f"https://www.bing.com/search?q={encoded_query}",
            'duckduckgo': f"https://duckduckgo.com/?q={encoded_query}"
        }
        
        search_url = search_urls.get(engine.lower(), search_urls['google'])
        
        # Open search results
        success, message = await BrowserManager.open_with_specific_browser(search_url)
        
        if success:
            return f"🔍 Opened {engine.title()} search results for: '{query}'"
        else:
            return f"❌ Failed to open search: {message}"
            
    except Exception as e:
        logger.error(f"Search error: {e}")
        return f"❌ Search failed: {str(e)}"


@function_tool
async def get_page_info(url: str, context: RunContext) -> str:
    """
    Get information about a web page without opening it.
    
    Args:
        url: The URL to analyze
    """
    try:
        logger.info(f"Getting page info for: {url}")
        
        # Validate URL
        is_valid, validation_msg = SecurityValidator.validate_url(url)
        if not is_valid:
            return f"❌ Invalid URL: {validation_msg}"
        
        # Get page information
        info = await WebContentFetcher.get_page_info(url)
        
        if info.get('error'):
            return f"❌ Error accessing {url}: {info['error']}"
        
        # Format response
        response_parts = [
            f"📄 Page Information for: {url}",
            f"Status: {info.get('status_code', 'unknown')}",
            f"Content Type: {info.get('content_type', 'unknown')}",
            f"Server: {info.get('server', 'unknown')}"
        ]
        
        if info.get('content_length') != 'unknown':
            response_parts.append(f"Size: {info['content_length']} bytes")
        
        if info.get('last_modified') != 'unknown':
            response_parts.append(f"Last Modified: {info['last_modified']}")
        
        return "\n".join(response_parts)
        
    except Exception as e:
        logger.error(f"Error getting page info: {e}")
        return f"❌ Failed to get page info: {str(e)}"


@function_tool
async def download_file(url: str, context: RunContext, filename: str = None) -> str:
    """
    Download a file from a URL.
    
    Args:
        url: The URL of the file to download
        filename: Optional custom filename
    """
    try:
        logger.info(f"Downloading file from: {url}")
        
        # Validate URL
        is_valid, validation_msg = SecurityValidator.validate_url(url)
        if not is_valid:
            return f"❌ Invalid URL: {validation_msg}"
        
        # Download file
        success, message, file_path = await WebContentFetcher.download_file(url, filename)
        
        if success:
            file_size = os.path.getsize(file_path) if file_path else 0
            size_mb = file_size / (1024 * 1024)
            return f"✅ {message} ({size_mb:.2f} MB)"
        else:
            return f"❌ Download failed: {message}"
            
    except Exception as e:
        logger.error(f"Download error: {e}")
        return f"❌ Download failed: {str(e)}"


@function_tool
async def open_application(app_name: str, context: RunContext, args: str = "") -> str:
    """
    Open a local application or program.
    
    Args:
        app_name: Name of the application to open
        args: Optional command line arguments
    """
    try:
        logger.info(f"Opening application: {app_name}")
        
        system = platform.system().lower()
        
        # Common applications mapping
        app_commands = {
            'notepad': 'notepad.exe' if system == 'windows' else 'gedit',
            'calculator': 'calc.exe' if system == 'windows' else 'gnome-calculator',
            'terminal': 'cmd.exe' if system == 'windows' else 'gnome-terminal',
            'file_manager': 'explorer.exe' if system == 'windows' else 'nautilus',
            'task_manager': 'taskmgr.exe' if system == 'windows' else 'gnome-system-monitor'
        }
        
        command = app_commands.get(app_name.lower(), app_name)
        
        # Build command with arguments
        if args:
            full_command = f"{command} {args}"
        else:
            full_command = command
        
        # Execute command
        if system == 'windows':
            subprocess.Popen(full_command, shell=True)
        else:
            subprocess.Popen(full_command.split())
        
        return f"✅ Opened {app_name} successfully"
        
    except Exception as e:
        logger.error(f"Error opening application {app_name}: {e}")
        return f"❌ Failed to open {app_name}: {str(e)}"


@function_tool
async def get_system_info(context: RunContext) -> str:
    """
    Get basic system information.
    """
    try:
        logger.info("Getting system information")
        
        info_parts = [
            f"🖥️ System Information:",
            f"OS: {platform.system()} {platform.release()}",
            f"Architecture: {platform.machine()}",
            f"Processor: {platform.processor() or 'Unknown'}",
            f"Python Version: {platform.python_version()}",
            f"Platform: {platform.platform()}"
        ]
        
        # Get available browsers
        browsers = BrowserManager.get_available_browsers()
        if browsers:
            info_parts.append(f"Available Browsers: {', '.join(browsers.keys())}")
        
        return "\n".join(info_parts)
        
    except Exception as e:
        logger.error(f"Error getting system info: {e}")
        return f"❌ Failed to get system info: {str(e)}"


@function_tool
async def create_bookmark(url: str, context: RunContext, title: str = None, tags: str = "") -> str:
    """
    Create a bookmark entry (saved to a local file).
    
    Args:
        url: URL to bookmark
        title: Optional title for the bookmark
        tags: Optional comma-separated tags
    """
    try:
        logger.info(f"Creating bookmark for: {url}")
        
        # Validate URL
        is_valid, validation_msg = SecurityValidator.validate_url(url)
        if not is_valid:
            return f"❌ Invalid URL: {validation_msg}"
        
        # Get page info if title not provided
        if not title:
            page_info = await WebContentFetcher.get_page_info(url)
            title = f"Bookmark for {urlparse(url).hostname}"
        
        # Create bookmark entry
        bookmark = {
            'url': url,
            'title': title,
            'tags': [tag.strip() for tag in tags.split(',') if tag.strip()],
            'created_at': datetime.now().isoformat(),
            'domain': urlparse(url).hostname
        }
        
        # Save to bookmarks file
        bookmarks_file = os.path.join(config.temp_dir, 'bookmarks.json')
        bookmarks = []
        
        if os.path.exists(bookmarks_file):
            try:
                async with aiofiles.open(bookmarks_file, 'r') as f:
                    content = await f.read()
                    bookmarks = json.loads(content) if content else []
            except:
                bookmarks = []
        
        bookmarks.append(bookmark)
        
        async with aiofiles.open(bookmarks_file, 'w') as f:
            await f.write(json.dumps(bookmarks, indent=2))
        
        return f"🔖 Bookmark created: '{title}' → {url}"
        
    except Exception as e:
        logger.error(f"Error creating bookmark: {e}")
        return f"❌ Failed to create bookmark: {str(e)}"


@function_tool
async def list_bookmarks(context: RunContext, tag_filter: str = "") -> str:
    """
    List saved bookmarks, optionally filtered by tag.
    
    Args:
        tag_filter: Optional tag to filter bookmarks
    """
    try:
        logger.info("Listing bookmarks")
        
        bookmarks_file = os.path.join(config.temp_dir, 'bookmarks.json')
        
        if not os.path.exists(bookmarks_file):
            return "📚 No bookmarks found. Create some using the create_bookmark tool."
        
        async with aiofiles.open(bookmarks_file, 'r') as f:
            content = await f.read()
            bookmarks = json.loads(content) if content else []
        
        if not bookmarks:
            return "📚 No bookmarks found."
        
        # Filter by tag if specified
        if tag_filter:
            bookmarks = [b for b in bookmarks if tag_filter.lower() in [tag.lower() for tag in b.get('tags', [])]]
        
        if not bookmarks:
            return f"📚 No bookmarks found with tag '{tag_filter}'."
        
        # Format bookmarks
        bookmark_list = ["📚 Your Bookmarks:"]
        for i, bookmark in enumerate(bookmarks[-10:], 1):  # Show last 10
            title = bookmark.get('title', 'No title')
            url = bookmark.get('url', '')
            tags = bookmark.get('tags', [])
            created = bookmark.get('created_at', '')
            
            bookmark_entry = f"{i}. {title}\n   URL: {url}"
            if tags:
                bookmark_entry += f"\n   Tags: {', '.join(tags)}"
            if created:
                bookmark_entry += f"\n   Created: {created[:10]}"
            
            bookmark_list.append(bookmark_entry)
        
        return "\n\n".join(bookmark_list)
        
    except Exception as e:
        logger.error(f"Error listing bookmarks: {e}")
        return f"❌ Failed to list bookmarks: {str(e)}"


# Tool configuration and management
async def initialize_tools():
    """Initialize and configure tools"""
    logger.info("Initializing enhanced LiveKit tools")
    
    # Create temp directory if it doesn't exist
    os.makedirs(config.temp_dir, exist_ok=True)
    
    # Log available browsers
    browsers = BrowserManager.get_available_browsers()
    logger.info(f"Available browsers: {list(browsers.keys())}")
    
    return True


# Export all tools for easy importing
__all__ = [
    'open_url',
    'search_web', 
    'get_page_info',
    'download_file',
    'open_application',
    'get_system_info',
    'create_bookmark',
    'list_bookmarks',
    'initialize_tools'
]