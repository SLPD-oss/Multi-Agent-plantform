"""保留源码版的本机浏览器入口，与桌面版使用相同的目录锁。"""

import os

import uvicorn

from app.server import build, directory, exclusive

if __name__ == "__main__":
    data = directory()
    with exclusive(data):
        uvicorn.run(
            build(data),
            host="127.0.0.1",
            port=int(os.environ.get("AGENT_LAB_PORT", "8765")),
            workers=1,
            access_log=False,
        )
