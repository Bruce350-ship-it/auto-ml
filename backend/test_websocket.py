"""Test WebSocket connection directly"""
import asyncio
import websockets
import json

async def test_notebook_ws():
    uri = "ws://localhost:8000/ws/notebook"
    print(f"Attempting to connect to {uri}...")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket connected successfully!")
            
            # Send a test message
            test_message = {
                "cellId": "test-123",
                "code": "print('Hello from test')"
            }
            print(f"Sending test message: {test_message}")
            await websocket.send(json.dumps(test_message))
            
            # Wait for response
            print("Waiting for response...")
            response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
            print(f"✅ Received response: {response}")
            
    except websockets.exceptions.InvalidStatusCode as e:
        print(f"❌ Invalid status code: {e}")
        print(f"   Status: {e.status_code}")
    except ConnectionRefusedError:
        print("❌ Connection refused - is the server running?")
    except asyncio.TimeoutError:
        print("❌ Timeout waiting for response")
    except Exception as e:
        print(f"❌ Error: {type(e).__name__}: {e}")

async def test_train_ws():
    uri = "ws://localhost:8000/ws/train"
    print(f"\nAttempting to connect to {uri}...")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket connected successfully!")
    except Exception as e:
        print(f"❌ Error: {type(e).__name__}: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("WebSocket Connection Test")
    print("=" * 60)
    asyncio.run(test_notebook_ws())
    asyncio.run(test_train_ws())
