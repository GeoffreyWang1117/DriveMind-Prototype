#!/usr/bin/env python3
"""
DriveMind项目快速管理工具 - Quick Project Management Tool

使用方法:
    python quick_manager.py [command]

可用命令:
    status      - 检查项目状态
    health      - 运行健康检查
    benchmark   - 运行性能基准测试
    demo        - 启动演示系统
    clean       - 清理临时文件
    backup      - 创建项目备份
    monitor     - 启动性能监控
    help        - 显示帮助信息
"""

import os
import sys
import time
import json
import shutil
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

class DriveMindManager:
    """DriveMind项目快速管理器"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.backup_dir = self.project_root / "backups"
        self.logs_dir = self.project_root / "logs"
        
        # 确保目录存在
        self.backup_dir.mkdir(exist_ok=True)
        self.logs_dir.mkdir(exist_ok=True)
        
        # 核心模块列表
        self.core_modules = [
            'decision_evaluation',
            'local_demo', 
            'data_integration',
            'llm_integration',
            'risk_assessment'
        ]
        
        # 关键文件列表
        self.critical_files = [
            'PROJECT_FEATURE_DOCUMENTATION.md',
            'PROJECT_MAINTENANCE_GUIDE.md',
            'project_status_checker.py',
            'quick_manager.py'
        ]
    
    def log_message(self, message: str, level: str = "INFO"):
        """记录日志消息"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{level}] {message}"
        print(log_entry)
        
        # 写入日志文件
        log_file = self.logs_dir / f"manager_{datetime.now().strftime('%Y%m%d')}.log"
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(log_entry + "\n")
    
    def run_command(self, cmd: str, cwd: Optional[Path] = None) -> tuple[int, str, str]:
        """安全地执行命令"""
        try:
            result = subprocess.run(
                cmd.split(),
                capture_output=True,
                text=True,
                cwd=cwd or self.project_root,
                timeout=30
            )
            return result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return -1, "", "命令执行超时"
        except Exception as e:
            return -1, "", f"命令执行失败: {str(e)}"
    
    def check_status(self) -> Dict[str, Any]:
        """检查项目状态"""
        self.log_message("🔍 开始项目状态检查...")
        
        status = {
            'timestamp': datetime.now().isoformat(),
            'modules': {},
            'files': {},
            'dependencies': {},
            'overall_health': 'UNKNOWN'
        }
        
        # 检查模块
        for module in self.core_modules:
            module_path = self.project_root / module
            if module_path.exists():
                # 尝试导入模块
                try:
                    import importlib.util
                    spec = importlib.util.spec_from_file_location(
                        module, module_path / "__init__.py"
                    )
                    if spec:
                        status['modules'][module] = 'OK'
                    else:
                        status['modules'][module] = 'MISSING_INIT'
                except Exception as e:
                    status['modules'][module] = f'ERROR: {str(e)}'
            else:
                status['modules'][module] = 'MISSING'
        
        # 检查关键文件
        for file_name in self.critical_files:
            file_path = self.project_root / file_name
            status['files'][file_name] = 'OK' if file_path.exists() else 'MISSING'
        
        # 检查依赖
        dependencies = ['numpy', 'pandas', 'matplotlib']
        for dep in dependencies:
            try:
                __import__(dep)
                status['dependencies'][dep] = 'OK'
            except ImportError:
                status['dependencies'][dep] = 'MISSING'
        
        # 计算整体健康度
        module_ok = sum(1 for v in status['modules'].values() if v == 'OK')
        file_ok = sum(1 for v in status['files'].values() if v == 'OK')
        dep_ok = sum(1 for v in status['dependencies'].values() if v == 'OK')
        
        total_checks = len(self.core_modules) + len(self.critical_files) + len(dependencies)
        ok_checks = module_ok + file_ok + dep_ok
        health_ratio = ok_checks / total_checks
        
        if health_ratio >= 0.9:
            status['overall_health'] = 'EXCELLENT'
        elif health_ratio >= 0.7:
            status['overall_health'] = 'GOOD'
        elif health_ratio >= 0.5:
            status['overall_health'] = 'FAIR'
        else:
            status['overall_health'] = 'POOR'
        
        return status
    
    def run_health_check(self):
        """运行完整健康检查"""
        self.log_message("🏥 开始健康检查...")
        
        # 运行状态检查器
        checker_path = self.project_root / "project_status_checker.py"
        if checker_path.exists():
            ret_code, stdout, stderr = self.run_command(f"python {checker_path}")
            if ret_code == 0:
                self.log_message("✅ 项目状态检查器运行成功")
                print(stdout)
            else:
                self.log_message(f"❌ 项目状态检查器失败: {stderr}", "ERROR")
        else:
            self.log_message("⚠️ 项目状态检查器不存在", "WARNING")
        
        # 检查Python语法
        for module in self.core_modules:
            module_path = self.project_root / module
            if module_path.exists():
                for py_file in module_path.glob("*.py"):
                    ret_code, _, stderr = self.run_command(f"python -m py_compile {py_file}")
                    if ret_code != 0:
                        self.log_message(f"❌ 语法错误 {py_file}: {stderr}", "ERROR")
                    else:
                        self.log_message(f"✅ 语法检查通过: {py_file}")
    
    def run_benchmark(self):
        """运行性能基准测试"""
        self.log_message("⚡ 开始性能基准测试...")
        
        demo_path = self.project_root / "decision_evaluation" / "demo_evaluation.py"
        if demo_path.exists():
            start_time = time.time()
            ret_code, stdout, stderr = self.run_command(f"python {demo_path}")
            elapsed_time = time.time() - start_time
            
            if ret_code == 0:
                self.log_message(f"✅ 性能基准测试完成 (耗时: {elapsed_time:.2f}秒)")
                self.log_message("📊 测试结果:")
                print(stdout)
            else:
                self.log_message(f"❌ 性能基准测试失败: {stderr}", "ERROR")
        else:
            self.log_message("⚠️ 演示评估脚本不存在", "WARNING")
    
    def start_demo(self):
        """启动演示系统"""
        self.log_message("🎬 启动演示系统...")
        
        demo_path = self.project_root / "local_demo" / "basic_highd_demo.py"
        if demo_path.exists():
            self.log_message("启动可视化演示...")
            ret_code, stdout, stderr = self.run_command(f"python {demo_path}")
            if ret_code != 0:
                self.log_message(f"❌ 演示启动失败: {stderr}", "ERROR")
        else:
            self.log_message("⚠️ 演示脚本不存在", "WARNING")
    
    def clean_project(self):
        """清理项目临时文件"""
        self.log_message("🧹 开始清理项目...")
        
        # 清理缓存文件
        for cache_dir in self.project_root.rglob("__pycache__"):
            shutil.rmtree(cache_dir)
            self.log_message(f"清理缓存目录: {cache_dir}")
        
        # 清理.pyc文件
        for pyc_file in self.project_root.rglob("*.pyc"):
            pyc_file.unlink()
            self.log_message(f"清理编译文件: {pyc_file}")
        
        # 清理临时输出目录
        temp_dirs = ['temp', 'tmp', 'cache']
        for temp_dir in temp_dirs:
            temp_path = self.project_root / temp_dir
            if temp_path.exists():
                shutil.rmtree(temp_path)
                self.log_message(f"清理临时目录: {temp_path}")
        
        self.log_message("✅ 项目清理完成")
    
    def create_backup(self):
        """创建项目备份"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"drivemind_backup_{timestamp}"
        backup_path = self.backup_dir / backup_name
        
        self.log_message(f"💾 创建项目备份: {backup_name}")
        
        # 要备份的目录和文件
        backup_items = self.core_modules + self.critical_files
        
        backup_path.mkdir(exist_ok=True)
        
        for item in backup_items:
            item_path = self.project_root / item
            if item_path.exists():
                if item_path.is_dir():
                    shutil.copytree(item_path, backup_path / item)
                else:
                    shutil.copy2(item_path, backup_path / item)
                self.log_message(f"备份: {item}")
        
        # 创建备份信息文件
        backup_info = {
            'timestamp': timestamp,
            'backup_name': backup_name,
            'items_backed_up': len(backup_items),
            'project_status': self.check_status()
        }
        
        with open(backup_path / "backup_info.json", 'w', encoding='utf-8') as f:
            json.dump(backup_info, f, indent=2, ensure_ascii=False)
        
        # 压缩备份
        archive_path = self.backup_dir / f"{backup_name}.tar.gz"
        shutil.make_archive(str(backup_path), 'gztar', backup_path)
        shutil.rmtree(backup_path)  # 删除临时目录
        
        self.log_message(f"✅ 备份创建完成: {archive_path}")
        return archive_path
    
    def start_monitor(self):
        """启动性能监控"""
        self.log_message("📊 启动性能监控...")
        
        monitor_interval = 30  # 30秒监控间隔
        
        try:
            while True:
                status = self.check_status()
                
                # 显示监控状态
                print(f"\n🔍 监控状态 [{datetime.now().strftime('%H:%M:%S')}]")
                print(f"整体健康度: {status['overall_health']}")
                print(f"模块状态: {sum(1 for v in status['modules'].values() if v == 'OK')}/{len(status['modules'])}")
                print(f"文件状态: {sum(1 for v in status['files'].values() if v == 'OK')}/{len(status['files'])}")
                print(f"依赖状态: {sum(1 for v in status['dependencies'].values() if v == 'OK')}/{len(status['dependencies'])}")
                
                # 检查是否有问题
                issues = []
                for module, status_val in status['modules'].items():
                    if status_val != 'OK':
                        issues.append(f"模块 {module}: {status_val}")
                
                if issues:
                    self.log_message("⚠️ 发现问题:", "WARNING")
                    for issue in issues:
                        self.log_message(f"  - {issue}", "WARNING")
                
                time.sleep(monitor_interval)
                
        except KeyboardInterrupt:
            self.log_message("🛑 监控已停止")
    
    def show_help(self):
        """显示帮助信息"""
        help_text = """
🚀 DriveMind项目快速管理工具

📋 可用命令:
  status      - 检查项目状态 (快速概览)
  health      - 运行完整健康检查 (详细诊断)
  benchmark   - 运行性能基准测试 (验证性能)
  demo        - 启动可视化演示系统
  clean       - 清理临时文件和缓存
  backup      - 创建项目备份
  monitor     - 启动实时性能监控
  help        - 显示此帮助信息

💡 使用示例:
  python quick_manager.py status     # 快速状态检查
  python quick_manager.py health     # 完整健康检查
  python quick_manager.py benchmark  # 性能测试
  python quick_manager.py demo       # 启动演示
  python quick_manager.py clean      # 清理项目
  python quick_manager.py backup     # 创建备份
  python quick_manager.py monitor    # 启动监控

📊 状态指标说明:
  EXCELLENT  - 健康度 ≥ 90% (优秀)
  GOOD       - 健康度 ≥ 70% (良好)
  FAIR       - 健康度 ≥ 50% (一般)
  POOR       - 健康度 < 50%  (需要修复)

🔧 维护建议:
  - 每周运行一次 health 命令
  - 每月运行一次 clean 命令
  - 重要更改前运行 backup 命令
  - 性能问题时运行 benchmark 命令

📁 备份位置: ./backups/
📝 日志位置: ./logs/
"""
        print(help_text)
    
    def run(self, command: str):
        """运行指定命令"""
        commands = {
            'status': self.check_status,
            'health': self.run_health_check,
            'benchmark': self.run_benchmark,
            'demo': self.start_demo,
            'clean': self.clean_project,
            'backup': self.create_backup,
            'monitor': self.start_monitor,
            'help': self.show_help
        }
        
        if command in commands:
            if command == 'status':
                status = commands[command]()
                # 格式化输出状态
                print(f"\n🔍 DriveMind项目状态报告")
                print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"整体健康度: {status['overall_health']}")
                print(f"\n📦 模块状态:")
                for module, stat in status['modules'].items():
                    icon = "✅" if stat == "OK" else "❌"
                    print(f"  {icon} {module}: {stat}")
                print(f"\n📁 文件状态:")
                for file_name, stat in status['files'].items():
                    icon = "✅" if stat == "OK" else "❌"
                    print(f"  {icon} {file_name}: {stat}")
                print(f"\n📦 依赖状态:")
                for dep, stat in status['dependencies'].items():
                    icon = "✅" if stat == "OK" else "❌"
                    print(f"  {icon} {dep}: {stat}")
            else:
                commands[command]()
        else:
            print(f"❌ 未知命令: {command}")
            print("使用 'python quick_manager.py help' 查看可用命令")
            sys.exit(1)

def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("请指定命令。使用 'help' 查看可用命令。")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    manager = DriveMindManager()
    manager.run(command)

if __name__ == "__main__":
    main()
