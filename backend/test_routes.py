"""Test script to check if WebSocket routes are registered"""
import sys
sys.path.insert(0, '.')
from main import app

print("Checking registered routes in FastAPI app...")
print("\nHTTP Routes:")
for route in app.routes:
    if hasattr(route, 'path') and hasattr(route, 'methods'):
        print(f"  {list(route.methods)[0] if route.methods else 'N/A'} {route.path}")

print("\nWebSocket Routes:")
websocket_found = False
for route in app.routes:
    if hasattr(route, 'path'):
        # Check if it's a WebSocket route
        if '/ws/' in route.path or not hasattr(route, 'methods'):
            print(f"  WS {route.path}")
            websocket_found = True

if not websocket_found:
    print("  ⚠️  No WebSocket routes found!")
else:
    print("\n✅ WebSocket routes are registered")
