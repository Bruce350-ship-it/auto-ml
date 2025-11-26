# 🔍 WebSocket Troubleshooting Guide

## Current Status
✅ Python WebSocket client: **CONNECTED SUCCESSFULLY**  
❌ Browser WebSocket: **FAILING**

This indicates the backend WebSocket server is working, but browser connections are being rejected.

---

## Step-by-Step Troubleshooting

### Step 1: Check Backend is Running & Restart
The backend has new logging. **You MUST restart it** to see the logs:

```bash
# 1. Stop the current backend (Ctrl+C in backend terminal)

# 2. Start with fresh logs
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Look for:**
- `Uvicorn running on http://0.0.0.0:8000`
- Application startup logs

---

### Step 2: Open Browser & Watch BOTH Consoles

#### Backend Terminal - Watch for:
```
[WS] Incoming notebook WebSocket connection from...
[WS] Headers: ...
[WS] ✅ Notebook WebSocket accepted and connected
```

#### Browser Console (F12) - Watch for:
```
Connecting notebook WebSocket...
WebSocket connected  (if successful)
```

---

### Step 3: Test the Connection

1. **Refresh browser** (http://localhost:3000)
2. **Navigate to Notebook module**
3. **Watch BOTH terminals**

#### If Backend Shows Connection Attempt:
✅ Browser is reaching backend  
→ Check what error backend shows

#### If Backend Shows NO Connection Attempt:
❌ Browser isn't reaching backend  
→ Network/firewall issue

---

## Common Issues & Fixes

### Issue 1: "Connection closed before established"
**Cause:** Backend immediately rejects connection  
**Check:**
- Backend logs - look for `[WS]` messages
- Is there an exception when accepting?

### Issue 2: No backend logs at all
**Cause:** Connection not reaching backend  
**Fix:**
```bash
# Test if port 8000 is accessible
curl http://localhost:8000/health

# Check if WebSocket port is open (PowerShell)
Test-NetConnection -ComputerName localhost -Port 8000
```

### Issue 3: CORS/Origin rejection
**Symptoms:** Backend rejects based on Origin header  
**Fix:** Already configured with `allow_origins=["*"]` for HTTP  
For WebSockets, check backend logs for origin info

---

## Debug Commands

### Test WebSocket from Backend
```bash
cd backend
python test_websocket.py
```
Should show: `✅ WebSocket connected successfully!`

### Check Process
```powershell
Get-Process | Where-Object { $_.ProcessName -like "*uvicorn*" -or $_.ProcessName -like "*python*" }
```

### Test HTTP API
```powershell
curl http://localhost:8000/api/uploads
curl http://localhost:8000/health
```

---

## What to Look For

When you refresh the browser and go to Notebook:

### SUCCESS Case:
**Backend logs:**
```
[WS] Incoming notebook WebSocket connection from ('127.0.0.1', xxxxx)
[WS] Headers: Headers({...})
[WS] ✅ Notebook WebSocket accepted and connected
[WS] Waiting for message...
```

**Browser console:**
```
Connecting notebook WebSocket...
WebSocket connected
```

### FAILURE Case 1 - Backend Rejects:
**Backend logs:**
```
[WS] Incoming notebook WebSocket connection from ('127.0.0.1', xxxxx)
[WS] ❌ Failed to accept WebSocket: <error message>
```

### FAILURE Case 2 - No Backend Logs:
**Backend logs:** (nothing)  
**Browser:** Connection error  
→ Not reaching backend at all

---

## Next Steps

1. **Restart backend** with the updated logging
2. **Refresh browser** and go to Notebook
3. **Copy and paste:**
   - ALL backend `[WS]` log lines
   - Browser console errors

This will tell us exactly where it's failing!

---

## Quick Test Script

Save backend logs to file:
```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000 2>&1 | tee server.log
```

Then test from browser and share `server.log`
