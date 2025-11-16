"""
Update all remaining files with structured logging.
This script replaces print statements with logger calls across the codebase.
"""

import re
from pathlib import Path

# Files to update with their logger imports
files_to_update = {
    "server.py": ("utils.logger", "server_logger"),
    "services/memory.py": ("utils.logger", "memory_logger"),
    "services/llm.py": ("utils.logger", "llm_logger"),
    "services/audio.py": ("utils.logger", "audio_logger"),
    "database/setup.py": ("utils.logger", "database_logger"),
    "database/stats.py": ("utils.logger", "database_logger"),
    "database/migration.py": ("utils.logger", "database_logger"),
    "database/maintenance.py": ("utils.logger", "database_logger"),
    "core/decorators.py": ("utils.logger", "get_logger"),
    "features.py": ("utils.logger", "get_logger"),
}

root_dir = Path(__file__).parent

for file_path, (import_module, logger_name) in files_to_update.items():
    full_path = root_dir / file_path
    
    if not full_path.exists():
        continue
    
    print(f"Processing {file_path}...")
    
    content = full_path.read_text(encoding='utf-8')
    
    # Add import if not present
    if f"from {import_module} import" not in content:
        # Find first import line and add after it
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if line.startswith('import ') or line.startswith('from '):
                # Insert after the last consecutive import
                j = i
                while j < len(lines) and (lines[j].startswith('import ') or lines[j].startswith('from ') or lines[j].strip() == ''):
                    j += 1
                lines.insert(j, f"from {import_module} import {logger_name} as logger")
                content = '\n'.join(lines)
                break
    
    # Replace print statements with logger calls
    # Patterns to replace:
    # print(f"[Name] Error: ...") -> logger.error("...")
    # print(f"[Name] Warning: ...") -> logger.warning("...")
    # print(f"[Name] ...") -> logger.info("...")
    # print("...") -> logger.info("...")
    
    content = re.sub(r'print\(f"\[[^\]]+\] Error[^"]*\{([^}]+)\}"\)', r'logger.error(f"\1")', content)
    content = re.sub(r'print\(f"Error[^"]*\{([^}]+)\}"\)', r'logger.error(f"\1")', content)
    content = re.sub(r'print\(f"\[[^\]]+\][^"]*"\)', lambda m: f'logger.info({m.group(0)[6:]}', content)
    content = re.sub(r'print\("([^"]+)"\)', r'logger.info("\1")', content)
    content = re.sub(r'print\(f"([^"]+)"\)', r'logger.info(f"\1")', content)
    
    full_path.write_text(content, encoding='utf-8')
    print(f"  ✓ Updated {file_path}")

print("\n✅ All files updated with structured logging!")
