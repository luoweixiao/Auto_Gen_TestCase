#!/bin/bash

################################################################################
# AI TestGen 脚本使用示例
#
# 本文件展示了如何使用 scripts 目录下的各种脚本
################################################################################

echo "=== AI TestGen 脚本使用示例 ==="
echo ""

# =============================================================================
# 1. deploy.sh 部署脚本使用示例
# =============================================================================

echo "1. deploy.sh 部署脚本使用示例"
echo "-----------------------------------"

# 示例1: 查看帮助信息
echo "示例1: 查看帮助信息"
echo "命令: bash scripts/deploy.sh --help"
echo ""

# 示例2: 开发环境部署
echo "示例2: 开发环境部署"
echo "命令: bash scripts/deploy.sh -e dev"
echo ""

# 示例3: 生产环境部署（后台运行）
echo "示例3: 生产环境部署（后台运行）"
echo "命令: bash scripts/deploy.sh -e prod -d"
echo ""

# 示例4: 快速部署（跳过依赖安装）
echo "示例4: 快速部署（跳过依赖安装）"
echo "命令: bash scripts/deploy.sh -s -d"
echo ""

# 示例5: 详细输出模式
echo "示例5: 详细输出模式"
echo "命令: bash scripts/deploy.sh -e dev -v"
echo ""


# =============================================================================
# 2. cost_report.py 成本分析脚本使用示例
# =============================================================================

echo "2. cost_report.py 成本分析脚本使用示例"
echo "-----------------------------------"

# 示例1: 查看帮助信息
echo "示例1: 查看帮助信息"
echo "命令: python scripts/cost_report.py --help"
echo ""

# 示例2: 生成当前月份的文本报告
echo "示例2: 生成当前月份的文本报告"
echo "命令: python scripts/cost_report.py"
echo ""

# 示例3: 生成指定月份的报告
echo "示例3: 生成指定月份的报告"
echo "命令: python scripts/cost_report.py --month 2024-01"
echo ""

# 示例4: 生成JSON格式报告
echo "示例4: 生成JSON格式报告"
echo "命令: python scripts/cost_report.py --format json --output report.json"
echo ""

# 示例5: 生成Excel格式报告
echo "示例5: 生成Excel格式报告"
echo "命令: python scripts/cost_report.py --format excel --output report.xlsx"
echo ""

# 示例6: 生成带图表的HTML报告
echo "示例6: 生成带图表的HTML报告"
echo "命令: python scripts/cost_report.py --format html --with-charts --output report.html"
echo ""

# 示例7: 指定数据目录
echo "示例7: 指定数据目录"
echo "命令: python scripts/cost_report.py --data-dir ./data/costs --month 2024-01"
echo ""

# 示例8: 显示详细输出
echo "示例8: 显示详细输出"
echo "命令: python scripts/cost_report.py -v --month 2024-01"
echo ""


# =============================================================================
# 3. 实际工作流示例
# =============================================================================

echo "3. 实际工作流示例"
echo "-----------------------------------"

# 工作流1: 首次部署
echo "工作流1: 首次部署"
echo "步骤1: 部署开发环境"
echo "  bash scripts/deploy.sh -e dev"
echo ""
echo "步骤2: 测试应用"
echo "  curl http://localhost:8000/health"
echo ""

# 工作流2: 定期生成成本报告
echo "工作流2: 定期生成成本报告"
echo "步骤1: 生成当前月份的Excel报告"
echo "  python scripts/cost_report.py --format excel --output reports/cost_$(date +'%Y%m').xlsx"
echo ""
echo "步骤2: 生成带图表的HTML报告"
echo "  python scripts/cost_report.py --format html --with-charts --output reports/cost_report.html"
echo ""

# 工作流3: 生产环境部署
echo "工作流3: 生产环境部署"
echo "步骤1: 检查环境"
echo "  bash scripts/deploy.sh -e prod -v"
echo ""
echo "步骤2: 后台部署"
echo "  bash scripts/deploy.sh -e prod -d"
echo ""
echo "步骤3: 查看日志"
echo "  tail -f logs/app.out.log"
echo ""


# =============================================================================
# 4. 自动化脚本示例
# =============================================================================

echo "4. 自动化脚本示例"
echo "-----------------------------------"

# 示例1: 每月自动生成成本报告（cron）
echo "示例1: 每月自动生成成本报告（cron）"
echo '0 0 1 * * cd /path/to/project && python scripts/cost_report.py --month $(date -d "last month" +"%Y-%m") --format excel --output reports/cost_$(date -d "last month" +"%Y%m").xlsx'
echo ""

# 示例2: 每周生成成本趋势报告
echo "示例2: 每周生成成本趋势报告"
echo '0 0 * * 0 cd /path/to/project && python scripts/cost_report.py --format html --with-charts --output reports/weekly_report.html'
echo ""

# 示例3: 每日备份和重启
echo "示例3: 每日备份和重启"
echo '0 2 * * * cd /path/to/project && kill $(cat app.pid) && bash scripts/deploy.sh -s -d'
echo ""


echo "=== 示例结束 ==="
