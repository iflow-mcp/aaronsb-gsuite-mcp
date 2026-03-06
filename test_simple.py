#!/usr/bin/env python3
"""Simple MCP test with streaming reader"""
import asyncio
import json
import sys

async def stream_reader(stream):
    """Stream reader that handles large JSON responses"""
    buffer = b''
    chunk_size = 4096
    bracket_count = 0
    in_string = False
    escape_next = False
    
    while True:
        chunk = await stream.read(chunk_size)
        if not chunk:
            break
        
        buffer += chunk
        
        # Try to find complete JSON
        for i, char in enumerate(buffer):
            if escape_next:
                escape_next = False
                continue
            
            if char == ord('\\'):
                escape_next = True
            elif char == ord('"'):
                in_string = not in_string
            elif not in_string:
                if char == ord('{'):
                    bracket_count += 1
                elif char == ord('}'):
                    bracket_count -= 1
                    if bracket_count == 0:
                        # Found complete JSON
                        result = buffer[:i+1]
                        remaining = buffer[i+1:]
                        return result, remaining
        
        # If buffer gets too large, something's wrong
        if len(buffer) > 10000000:  # 10MB limit
            raise ValueError("Response too large")
    
    return None, None

async def test():
    proc = await asyncio.create_subprocess_exec(
        'node', '/app/auto-mcp-upload/data/18418/build/index.js',
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env={'MOCK_MODE': 'true'}
    )
    
    await asyncio.sleep(2)
    
    # Initialize
    init_req = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "clientInfo": {"name": "test", "version": "1.0.0"}
        }
    }
    
    proc.stdin.write((json.dumps(init_req) + '\n').encode())
    await proc.stdin.drain()
    
    # Read init response
    line = await proc.stdout.readline()
    print(f"Init response length: {len(line)}")
    
    # List tools
    list_req = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/list",
        "params": {}
    }
    
    proc.stdin.write((json.dumps(list_req) + '\n').encode())
    await proc.stdin.drain()
    
    # Read tools response with streaming
    response, remaining = await stream_reader(proc.stdout)
    
    if response:
        print(f"Tools response length: {len(response)}")
        try:
            tools = json.loads(response.decode())
            print(f"Number of tools: {len(tools.get('result', {}).get('tools', []))}")
            for tool in tools.get('result', {}).get('tools', [])[:5]:
                print(f"  - {tool['name']}")
            print("✅ 本地测试成功!")
        except Exception as e:
            print(f"Error parsing JSON: {e}")
            print(f"Raw data: {response.decode()[:500]}")
    else:
        print("❌ 没有收到响应")
    
    proc.terminate()
    await proc.wait()

if __name__ == '__main__':
    asyncio.run(test())
