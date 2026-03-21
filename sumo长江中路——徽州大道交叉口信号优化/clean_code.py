# -*- coding: utf-8 -*-
"""
代码清理工具：删除中文注释和 AI 痕迹
保留英文注释和代码逻辑，不修改任何代码功能
"""

import re
from pathlib import Path

def clean_chinese_comments(content):
    """清理中文注释和 AI 痕迹"""
    
    # 1. 删除文件头部的作者信息、生成时间等 AI 痕迹
    patterns_to_remove = [
        r'^#\s*Author\s*:.*$',
        r'^#\s*Created by\s*:.*$',
        r'^#\s*创建时间\s*:.*$',
        r'^#\s*生成时间\s*:.*$',
        r'^#\s*Last modified\s*:.*$',
        r'^#\s*最后修改\s*:.*$',
        r'^#\s*File Name\s*:.*$',
        r'^#\s*文件名\s*:.*$',
        r'^#\s*Description\s*:.*$',
        r'^#\s*描述\s*:.*$',
        r'^#\s*Version\s*:.*$',
        r'^#\s*版本\s*:.*$',
        r'^#.*AI.*$',
        r'^#.*通义.*$',
        r'^#.*灵码.*$',
        r'^#.*大模型.*$',
        r'^#.*自动生成.*$',
        r'^#.*自动.*成.*$',
    ]
    
    lines = content.split('\n')
    cleaned_lines = []
    
    for line in lines:
        # 删除匹配的行
        skip = False
        for pattern in patterns_to_remove:
            if re.match(pattern, line, re.IGNORECASE):
                skip = True
                break
        
        if not skip:
            # 删除行内的中文注释（# 后面的中文）
            # 但保留代码本身
            if '#' in line:
                # 分割代码和注释
                parts = line.split('#', 1)
                code_part = parts[0]
                
                if len(parts) > 1:
                    comment_part = '#' + parts[1]
                    
                    # 检查是否包含中文字符
                    has_chinese = bool(re.search(r'[\u4e00-\u9fff]', comment_part))
                    
                    if has_chinese:
                        # 如果是纯中文注释或主要包含中文，删除整个注释
                        chinese_ratio = len(re.findall(r'[\u4e00-\u9fff]', comment_part)) / max(len(comment_part), 1)
                        if chinese_ratio > 0.5 or 'AI' in comment_part.upper() or '通义' in comment_part or '灵码' in comment_part:
                            cleaned_lines.append(code_part.rstrip())
                        else:
                            # 保留混合注释（英文为主）
                            cleaned_lines.append(line)
                    else:
                        # 纯英文注释，保留
                        cleaned_lines.append(line)
                else:
                    cleaned_lines.append(code_part.rstrip())
            else:
                cleaned_lines.append(line)
        else:
            # 如果是空行且前一行也是空行，只保留一个空行
            if line.strip() == '':
                if cleaned_lines and cleaned_lines[-1].strip() == '':
                    continue
                else:
                    cleaned_lines.append('')
    
    return '\n'.join(cleaned_lines)

def clean_multiline_chinese_comments(content):
    """删除多行中文注释'''...'''或\"\"\"...\"\"\""""
    
    # 匹配三引号包裹的多行注释
    pattern = r"('''[\s\S]*?'''|\"\"\"[\s\S]*?\"\"\")"
    
    def replace_if_chinese(match):
        comment = match.group(1)
        # 如果注释中主要是中文，删除
        chinese_count = len(re.findall(r'[\u4e00-\u9fff]', comment))
        total_chars = len(comment.replace("'''", "").replace('\"\"\"', ''))
        
        if total_chars == 0 or chinese_count / max(total_chars, 1) > 0.5:
            return ''
        else:
            return comment
    
    return re.sub(pattern, replace_if_chinese, content)

def clean_file(file_path):
    """清理单个文件"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # 先清理多行注释
        content = clean_multiline_chinese_comments(content)
        
        # 再清理单行注释
        content = clean_chinese_comments(content)
        
        # 删除多余的空行（连续 3 个以上空行保留 2 个）
        content = re.sub(r'\n{4,}', '\n\n\n', content)
        
        if content != original_content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"✓ 已清理：{file_path}")
            return True
        else:
            print(f"- 无需清理：{file_path}")
            return False
            
    except Exception as e:
        print(f"✗ 清理失败 {file_path}: {e}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("开始清理代码中的中文注释和 AI 痕迹...")
    print("=" * 60)
    
    # 定义要清理的文件列表
    files_to_clean = [
        "test_highflow.py",
        "create_project.py",
        "post_process.py",
        "generate_visualization.py",
    ]
    
    # 添加 src 目录下的 Python 文件
    src_dir = Path("src")
    if src_dir.exists():
        py_files = list(src_dir.glob("*.py"))
        for py_file in py_files:
            files_to_clean.append(str(py_file))
    
    # 添加 config 目录下的关键 Python 文件
    config_dir = Path("config")
    if config_dir.exists():
        key_files = [
            "optimize_signal_final.py",
            "optimize_simple.py",
            "contrast_final.py",
            "test_config.py"
        ]
        for key_file in key_files:
            file_path = config_dir / key_file
            if file_path.exists():
                files_to_clean.append(str(file_path))
    
    print(f"\n找到 {len(files_to_clean)} 个文件需要清理\n")
    
    cleaned_count = 0
    skipped_count = 0
    
    for file_path in files_to_clean:
        if Path(file_path).exists():
            if clean_file(file_path):
                cleaned_count += 1
            else:
                skipped_count += 1
        else:
            print(f"⚠ 文件不存在：{file_path}")
            skipped_count += 1
    
    print("\n" + "=" * 60)
    print(f"✅ 代码清理完成！")
    print("=" * 60)
    print(f"\n统计:")
    print(f"  - 已清理：{cleaned_count} 个文件")
    print(f"  - 跳过/无需清理：{skipped_count} 个文件")
    print("\n清理规则:")
    print("  ✓ 删除所有中文注释（# 中文...）")
    print("  ✓ 删除文件头部的 Author/Created by/生成时间等 AI 痕迹")
    print("  ✓ 删除多行中文注释（'''...'''）")
    print("  ✓ 保留英文注释和必要说明")
    print("  ✓ 不修改代码逻辑，不改变缩进")
    print("=" * 60)

if __name__ == "__main__":
    main()
