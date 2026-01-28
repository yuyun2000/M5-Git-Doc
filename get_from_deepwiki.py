import asyncio
import os
import re
from mcp import ClientSession
from mcp.client.sse import sse_client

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
            lines = full_text.splitlines()
            if not lines: continue

            # 2. 提取页面名称
            page_name_match = re.search(r'# Page:\s*(.*)', lines[0])
            if page_name_match:
                page_name = page_name_match.group(1).strip()
                
                # 3. 构造新的内容（第一行：仓库名 页面名）
                new_first_line = f"{repo_name} {page_name}"
                new_content = new_first_line + "\n" + "\n".join(lines[1:])
                
                # 4. 生成合法文件名并保存
                safe_page_name = re.sub(r'[\\/*?:"<>|]', "_", page_name)
                file_path = os.path.join(repo_name, f"{safe_page_name}.md")
                
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(new_content)
                count += 1
    
    print(f"  └─ 完成！已保存 {count} 个页面到目录: {repo_name}")

async def run_batch_process():
    url = "https://mcp.deepwiki.com/sse" 
    
    print(f"🚀 正在连接 MCP 服务器...")
    
    async with sse_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            print("✅ 连接已初始化\n")

            for repo in REPOS:
                full_repo_path = f"m5stack/{repo}"
                print(f"项目 [{repo}]: 正在从 {full_repo_path} 获取 Wiki...")
                
                try:
                    # 调用 MCP 工具
                    result = await session.call_tool("read_wiki_contents", {"repoName": full_repo_path})
                    
                    if hasattr(result, 'content'):
                        await save_wiki_content(repo, result.content)
                    else:
                        print(f"  ⚠️  仓库 {repo} 未返回内容或结构异常")
                        
                except Exception as e:
                    print(f"  ❌ 处理 {repo} 时发生错误: {e}")
                
                # 适当延迟，避免请求过快
                await asyncio.sleep(1)

    print("\n✨ 所有任务处理完毕！")

if __name__ == "__main__":
    try:
        asyncio.run(run_batch_process())
    except KeyboardInterrupt:
        print("\n程序已被手动停止")