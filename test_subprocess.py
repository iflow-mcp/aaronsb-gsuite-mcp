#!/usr/bin/env python3
"""Simple MCP test using subprocess"""
import subprocess
import json
import os
import sys

def test():
    proc = subprocess.Popen(
        ['node', '/app/auto-mcp-upload/data/18418/build/index.js'],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, 'MOCK_MODE': 'true'}
    )
    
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
    proc.stdin.flush()
    
    # Read init response
    init_response = proc.stdout.readline()
    print(f"Init response length: {len(init_response)}")
    
    # List tools
    list_req = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/list",
        "params": {}
    }
    
    proc.stdin.write((json.dumps(list_req) + '\n').encode())
    proc.stdin.flush()
    
    # Read tools response - read in chunks
    data = b''
    while True:
        chunk = proc.stdout.read(4096)
        if not chunk:
            break
        data += chunk
        # Try to parse
        try:
            json.loads(data.decode())
            break
        except json.JSONDecodeError:
            continue
    
    print(f"Tools response length: {len(data)}")
    try:
        tools = json.loads(data.decode())
        print(f"Number of tools: {len(tools.get('result', {}).get('tools', []))}")
        for tool in tools.get('result', {}).get('tools', [])[:5]:
            print(f"  - {tool['name']}")
        print("✅ 本地测试成功!")
        return True
    except Exception as e:
        print(f"Error parsing JSON: {e}")
        print(f"Raw data: {data.decode()[:500]}")
        return False
    finally:
        proc.terminate()
        proc.wait()

if __name__ == '__main__':
    success = test()
    sys.exit(0 if success else 1)