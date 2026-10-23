import asyncio
import os
import re
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

# 需要处理的仓库列表
REPOS = [
    "M5Stack", 
    "M5Unified", 
    "M5Cardputer", 
    "StackFlow", 
    "M5GFX", 
    "M5UnitUnified", 
    "M5Unit-ENV", 
    "StackChan"
]

async def save_wiki_content(repo_name, content_list):
    """处理并保存单个仓库的内容"""
    # 1. 创建仓库同名目录
    if not os.path.exists(repo_name):
        os.makedirs(repo_name)
    
    count = 0
    for item in content_list:
        if item.type == 'text':
            full_text = item.text
            page_matches = list(re.finditer(r'(?m)^# Page:\s*(.+?)\s*$', full_text))
            if not page_matches:
                continue

            # Streamable HTTP returns all pages in one text block. Split them
            # before writing so each page keeps the repository's file layout.
            for index, page_match in enumerate(page_matches):
                page_name = page_match.group(1).strip()
                body_start = page_match.end()
                body_end = (
                    page_matches[index + 1].start()
                    if index + 1 < len(page_matches)
                    else len(full_text)
                )
                page_body = full_text[body_start:body_end]
                page_body = re.sub(r'\n\s*---\s*$', '', page_body).strip()

                new_first_line = f"{repo_name} {page_name}"
                new_content = new_first_line + "\n\n" + page_body + "\n"

                safe_page_name = re.sub(r'[\\/*?:"<>|]', "_", page_name)
                file_path = os.path.join(repo_name, f"{safe_page_name}.md")

                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(new_content)
                count += 1
    
    print(f"[OK] Saved {count} pages to: {repo_name}")

async def run_batch_process():
    url = "https://mcp.deepwiki.com/mcp"
    
    print("[INFO] Connecting to MCP server...")
    
    async with streamable_http_client(url, max_sse_event_size=None) as streams:
        # mcp 旧版 yield 3 元组 (read, write, get_session_id)，新版 yield 2 元组。
        read_stream, write_stream = streams[0], streams[1]
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            print("[OK] MCP session initialized\n")

            for repo in REPOS:
                full_repo_path = f"m5stack/{repo}"
                print(f"项目 [{repo}]: 正在从 {full_repo_path} 获取 Wiki...")

                for attempt in range(1, 4):
                    try:
                        # 调用 MCP 工具
                        result = await session.call_tool("read_wiki_contents", {"repoName": full_repo_path})

                        if hasattr(result, 'content'):
                            await save_wiki_content(repo, result.content)
                        else:
                            print(f"[WARN] Repository {repo} returned no usable content")
                        break
                    except Exception as e:
                        print(f"[FAIL] Error processing {repo} (attempt {attempt}/3): {e}")
                        if attempt == 3:
                            print(f"[FAIL] Give up on {repo}")
                        else:
                            await asyncio.sleep(5)
                
                # 适当延迟，避免请求过快
                await asyncio.sleep(1)

    print("\n[OK] All tasks completed.")

if __name__ == "__main__":
    try:
        asyncio.run(run_batch_process())
    except KeyboardInterrupt:
        print("\n[INFO] Stopped by user.")
