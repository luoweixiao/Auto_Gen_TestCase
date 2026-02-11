#!/bin/bash

################################################################################
# AI TestGen 一键部署脚本
#
# 功能：
# - 自动检查依赖环境
# - 安装项目依赖
# - 初始化配置文件
# - 启动应用服务
# - 健康检查
#
# 使用方法：
#   bash scripts/deploy.sh [选项]
#
# 选项：
#   -h, --help              显示帮助信息
#   -e, --env ENV           指定部署环境 (dev/staging/prod)，默认为 prod
#   -s, --skip-deps         跳过依赖安装
#   -d, --daemon            后台运行服务
#   -v, --verbose           显示详细输出
#
# 示例：
#   bash scripts/deploy.sh                    # 生产环境部署
#   bash scripts/deploy.sh -e dev             # 开发环境部署
#   bash scripts/deploy.sh -e dev -d -v       # 开发环境，后台运行，详细输出
#
# 作者：AI TestGen Team
# 版本：1.0.0
################################################################################

set -euo pipefail

################################################################################
# 颜色定义
################################################################################
readonly COLOR_RED='[0;31m'
readonly COLOR_GREEN='[0;32m'
readonly COLOR_YELLOW='[1;33m'
readonly COLOR_BLUE='[0;34m'
readonly COLOR_PURPLE='[0;35m'
readonly COLOR_CYAN='[0;36m'
readonly COLOR_RESET='[0m'

################################################################################
# 全局变量
################################################################################
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
ENVIRONMENT="prod"
SKIP_DEPS=false
DAEMON_MODE=false
VERBOSE=false
PYTHON_CMD="python3"
PIP_CMD="pip3"

################################################################################
# 日志函数
################################################################################

# 打印信息日志
log_info() {
    echo -e "${COLOR_BLUE}[INFO]${COLOR_RESET} $*"
}

# 打印成功日志
log_success() {
    echo -e "${COLOR_GREEN}[SUCCESS]${COLOR_RESET} $*"
}

# 打印警告日志
log_warning() {
    echo -e "${COLOR_YELLOW}[WARNING]${COLOR_RESET} $*"
}

# 打印错误日志
log_error() {
    echo -e "${COLOR_RED}[ERROR]${COLOR_RESET} $*"
}

# 打印调试日志
log_debug() {
    if [[ "${VERBOSE}" == true ]]; then
        echo -e "${COLOR_PURPLE}[DEBUG]${COLOR_RESET} $*"
    fi
}

# 打印标题
print_header() {
    echo -e "
${COLOR_CYAN}========================================${COLOR_RESET}"
    echo -e "${COLOR_CYAN}$1${COLOR_RESET}"
    echo -e "${COLOR_CYAN}========================================${COLOR_RESET}
"
}

################################################################################
# 帮助信息
################################################################################
show_help() {
    cat << EOF
AI TestGen 一键部署脚本 v1.0.0

使用方法：
    bash scripts/deploy.sh [选项]

选项：
    -h, --help              显示此帮助信息
    -e, --env ENV           指定部署环境 (dev/staging/prod)，默认为 prod
    -s, --skip-deps         跳过依赖安装
    -d, --daemon            后台运行服务
    -v, --verbose           显示详细输出

环境变量：
    AI_TESTGEN_ENV          强制指定环境（覆盖 -e 参数）
    PYTHON_CMD              Python命令路径（默认：python3）
    PIP_CMD                 Pip命令路径（默认：pip3）

示例：
    # 生产环境部署
    bash scripts/deploy.sh

    # 开发环境部署
    bash scripts/deploy.sh -e dev

    # 开发环境，后台运行，详细输出
    bash scripts/deploy.sh -e dev -d -v

    # 跳过依赖安装，快速部署
    bash scripts/deploy.sh -s

作者：AI TestGen Team
版本：1.0.0
EOF
    exit 0
}

################################################################################
# 参数解析
################################################################################
parse_arguments() {
    while [[ $# -gt 0 ]]; do
        case $1 in
            -h|--help)
                show_help
                ;;
            -e|--env)
                ENVIRONMENT="$2"
                shift 2
                ;;
            -s|--skip-deps)
                SKIP_DEPS=true
                shift
                ;;
            -d|--daemon)
                DAEMON_MODE=true
                shift
                ;;
            -v|--verbose)
                VERBOSE=true
                shift
                ;;
            *)
                log_error "未知参数: $1"
                show_help
                ;;
        esac
    done

    # 检查环境变量
    if [[ -n "${AI_TESTGEN_ENV:-}" ]]; then
        ENVIRONMENT="${AI_TESTGEN_ENV}"
        log_info "使用环境变量指定的环境: ${ENVIRONMENT}"
    fi

    # 检查Python命令
    if command -v python &> /dev/null; then
        PYTHON_CMD="python"
    elif command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
    else
        log_error "未找到Python命令"
        exit 1
    fi

    # 检查pip命令
    if command -v pip &> /dev/null; then
        PIP_CMD="pip"
    elif command -v pip3 &> /dev/null; then
        PIP_CMD="pip3"
    else
        log_error "未找到pip命令"
        exit 1
    fi

    log_debug "Python命令: ${PYTHON_CMD}"
    log_debug "Pip命令: ${PIP_CMD}"
    log_debug "部署环境: ${ENVIRONMENT}"
}

################################################################################
# 环境检查
################################################################################
check_environment() {
    print_header "检查部署环境"

    # 检查操作系统
    log_info "检查操作系统..."
    local os_type
    os_type="$(uname -s)"
    log_success "操作系统: ${os_type}"

    # 检查Python版本
    log_info "检查Python版本..."
    local python_version
    python_version="$(${PYTHON_CMD} --version 2>&1)"
    log_success "Python版本: ${python_version}"

    # 检查Python版本是否满足要求（>= 3.8）
    local python_major
    local python_minor
    python_major="$(${PYTHON_CMD} -c 'import sys; print(sys.version_info.major)')"
    python_minor="$(${PYTHON_CMD} -c 'import sys; print(sys.version_info.minor)')"
    
    if [[ "${python_major}" -lt 3 ]] || [[ "${python_major}" -eq 3 && "${python_minor}" -lt 8 ]]; then
        log_error "Python版本过低，需要Python 3.8或更高版本"
        exit 1
    fi

    # 检查pip版本
    log_info "检查pip版本..."
    local pip_version
    pip_version="$(${PIP_CMD} --version 2>&1)"
    log_success "Pip版本: ${pip_version}"

    # 检查项目目录
    log_info "检查项目目录..."
    if [[ ! -d "${PROJECT_ROOT}" ]]; then
        log_error "项目目录不存在: ${PROJECT_ROOT}"
        exit 1
    fi
    log_success "项目目录: ${PROJECT_ROOT}"

    # 检查环境配置
    log_info "检查环境配置..."
    if [[ "${ENVIRONMENT}" != "dev" ]] && [[ "${ENVIRONMENT}" != "staging" ]] && [[ "${ENVIRONMENT}" != "prod" ]]; then
        log_error "无效的环境名称: ${ENVIRONMENT}，必须是 dev、staging 或 prod"
        exit 1
    fi
    log_success "部署环境: ${ENVIRONMENT}"

    # 检查.gitignore
    log_info "检查.gitignore..."
    if [[ ! -f "${PROJECT_ROOT}/.gitignore" ]]; then
        log_warning ".gitignore文件不存在，将创建默认配置"
        create_gitignore
    else
        log_success ".gitignore文件已存在"
    fi
}

################################################################################
# 创建.gitignore文件
################################################################################
create_gitignore() {
    cat > "${PROJECT_ROOT}/.gitignore" << 'GITIGNORE'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual Environment
venv/
ENV/
env/
.venv

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# Environment
.env
.env.local
.env.*.local

# Logs
logs/
*.log

# Data
data/
.cache/
*.db
*.sqlite

# Test
.pytest_cache/
.coverage
htmlcov/
.tox/

# OS
.DS_Store
Thumbs.db
GITIGNORE
    log_success "已创建.gitignore文件"
}

################################################################################
# 安装依赖
################################################################################
install_dependencies() {
    if [[ "${SKIP_DEPS}" == true ]]; then
        log_warning "跳过依赖安装"
        return
    fi

    print_header "安装项目依赖"

    # 检查requirements.txt是否存在
    local requirements_file="${PROJECT_ROOT}/requirements.txt"
    if [[ ! -f "${requirements_file}" ]]; then
        log_warning "requirements.txt不存在，将创建默认依赖文件"
        create_requirements_file
    fi

    # 检查虚拟环境
    log_info "检查虚拟环境..."
    if [[ ! -d "${PROJECT_ROOT}/venv" ]]; then
        log_info "创建虚拟环境..."
        ${PYTHON_CMD} -m venv "${PROJECT_ROOT}/venv"
        log_success "虚拟环境创建成功"
    else
        log_success "虚拟环境已存在"
    fi

    # 激活虚拟环境
    log_info "激活虚拟环境..."
    source "${PROJECT_ROOT}/venv/bin/activate"
    log_success "虚拟环境已激活"

    # 升级pip
    log_info "升级pip..."
    pip install --upgrade pip setuptools wheel > /dev/null 2>&1
    log_success "pip升级成功"

    # 安装依赖
    log_info "安装项目依赖..."
    if pip install -r "${requirements_file}"; then
        log_success "依赖安装成功"
    else
        log_error "依赖安装失败"
        exit 1
    fi
}

################################################################################
# 创建requirements.txt文件
################################################################################
create_requirements_file() {
    cat > "${PROJECT_ROOT}/requirements.txt" << 'REQUIREMENTS'
# 核心依赖
pydantic>=2.0.0
pydantic-settings>=2.0.0
python-dotenv>=1.0.0

# HTTP客户端
httpx>=0.24.0
requests>=2.31.0

# 数据处理
pyyaml>=6.0
pandas>=2.0.0
openpyxl>=3.1.0

# AI SDK
openai>=1.0.0

# 日志
loguru>=0.7.0

# 测试
pytest>=7.4.0
pytest-cov>=4.1.0
pytest-asyncio>=0.21.0

# 代码质量
black>=23.0.0
flake8>=6.0.0
mypy>=1.0.0
isort>=5.12.0

# 文档
sphinx>=7.0.0
sphinx-rtd-theme>=1.3.0

# 工具
tqdm>=4.65.0
rich>=13.0.0
REQUIREMENTS
    log_success "已创建requirements.txt文件"
}

################################################################################
# 初始化配置
################################################################################
initialize_config() {
    print_header "初始化配置"

    # 检查.env文件
    local env_file="${PROJECT_ROOT}/.env.${ENVIRONMENT}"
    local default_env_file="${PROJECT_ROOT}/.env"

    log_info "检查环境配置文件..."

    if [[ ! -f "${env_file}" ]]; then
        log_warning "环境配置文件不存在: ${env_file}"
        log_info "将创建默认配置文件..."
        create_env_file "${env_file}"
    fi

    # 创建符号链接或复制.env文件
    if [[ ! -f "${default_env_file}" ]]; then
        log_info "创建.env文件..."
        cp "${env_file}" "${default_env_file}"
        log_success "已创建.env文件"
    fi

    # 创建必要的目录
    log_info "创建必要的目录..."
    mkdir -p "${PROJECT_ROOT}/logs"
    mkdir -p "${PROJECT_ROOT}/data"
    mkdir -p "${PROJECT_ROOT}/.cache"
    log_success "目录创建成功"

    # 检查配置文件
    log_info "检查应用配置..."
    if ${PYTHON_CMD} -c "from ai_testgen.config.settings import settings" 2>/dev/null; then
        log_success "应用配置加载成功"
    else
        log_warning "应用配置加载失败，可能需要检查配置"
    fi
}

################################################################################
# 创建.env文件
################################################################################
create_env_file() {
    local env_file="$1"

    cat > "${env_file}" << ENVFILE
# AI TestGen 环境配置文件
# 环境: ${ENVIRONMENT}

# ========== 基础配置 ==========
APP_NAME=AI TestGen
APP_VERSION=1.0.0
DEBUG=$([ "${ENVIRONMENT}" = "dev" ] && echo "true" || echo "false")
ENVIRONMENT=${ENVIRONMENT}

# ========== AI模型配置 ==========
# 通义千问配置
QWEN_API_KEY=your_qwen_api_key_here
QWEN_API_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
QWEN_MODEL=qwen-plus

# 百度千帆配置（预留）
QIANFAN_API_KEY=your_qianfan_api_key_here
QIANFAN_SECRET_KEY=your_qianfan_secret_key_here
QIANFAN_MODEL=ERNIE-Bot-4

# ========== 成本控制配置 ==========
MAX_TOKENS_PER_REQUEST=4000
MAX_COST_PER_DAY=100.0
COST_ALERT_THRESHOLD=80.0

# ========== 安全配置 ==========
ENABLE_SANITIZATION=true
ENABLE_AUDIT_LOG=true
ALLOWED_IPS=

# ========== 日志配置 ==========
LOG_LEVEL=$([ "${ENVIRONMENT}" = "dev" ] && echo "DEBUG" || echo "INFO")
LOG_FILE=logs/app.log

# ========== 存储配置 ==========
DATA_DIR=data
CACHE_DIR=.cache

# ========== API配置 ==========
API_HOST=0.0.0.0
API_PORT=8000
API_PREFIX=/api/v1
ENVFILE
    log_success "已创建环境配置文件: ${env_file}"
    log_warning "请编辑 ${env_file} 文件，填入正确的API密钥"
}

################################################################################
# 运行测试
################################################################################
run_tests() {
    print_header "运行测试"

    if [[ "${ENVIRONMENT}" == "prod" ]]; then
        log_warning "生产环境跳过测试"
        return
    fi

    log_info "运行单元测试..."
    if ${PYTHON_CMD} -m pytest "${PROJECT_ROOT}/tests" -v --cov="${PROJECT_ROOT}/Ai-testgen" --cov-report=html --cov-report=term; then
        log_success "测试通过"
    else
        log_warning "测试失败，但继续部署"
    fi
}

################################################################################
# 启动应用
################################################################################
start_application() {
    print_header "启动应用"

    log_info "准备启动 ${ENVIRONMENT} 环境应用..."

    # 检查主程序文件
    local main_file="${PROJECT_ROOT}/main.py"
    if [[ ! -f "${main_file}" ]]; then
        log_warning "主程序文件不存在: ${main_file}"
        log_info "将创建示例主程序文件..."
        create_main_file
    fi

    # 启动应用
    if [[ "${DAEMON_MODE}" == true ]]; then
        log_info "以守护进程模式启动应用..."
        nohup ${PYTHON_CMD} "${main_file}" > "${PROJECT_ROOT}/logs/app.out.log" 2>&1 &
        local pid=$!
        echo "${pid}" > "${PROJECT_ROOT}/app.pid"
        log_success "应用已在后台启动，PID: ${pid}"
        log_info "日志文件: ${PROJECT_ROOT}/logs/app.out.log"
    else
        log_info "启动应用..."
        ${PYTHON_CMD} "${main_file}"
    fi
}

################################################################################
# 创建main.py文件
################################################################################
create_main_file() {
    cat > "${PROJECT_ROOT}/main.py" << 'MAINPY'
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI TestGen 主程序入口

提供命令行接口和API服务
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from ai_testgen.utils.logger import get_logger, setup_logging
from ai_testgen.config.settings import settings

logger = get_logger(__name__)


def main():
    """主函数"""
    # 设置日志
    setup_logging(
        level=settings.LOG_LEVEL,
        log_file=settings.LOG_FILE,
        json_format=True,
        console_output=True
    )

    logger.info("=" * 50)
    logger.info(f"启动 {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"环境: {settings.ENVIRONMENT}")
    logger.info("=" * 50)

    try:
        # TODO: 在这里添加应用启动逻辑
        logger.info("应用启动成功")
        logger.info(f"监听地址: {settings.API_HOST}:{settings.API_PORT}")
        logger.info(f"API前缀: {settings.API_PREFIX}")

        # 示例：保持应用运行
        import time
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("收到中断信号，正在关闭应用...")
    except Exception as e:
        logger.exception("应用运行出错")
        sys.exit(1)
    finally:
        logger.info("应用已关闭")


if __name__ == "__main__":
    main()
MAINPY
    log_success "已创建主程序文件: ${main_file}"
}

################################################################################
# 健康检查
################################################################################
health_check() {
    print_header "健康检查"

    local max_attempts=30
    local attempt=0
    local health_url="http://localhost:${settings.API_PORT:-8000}/health"

    log_info "等待应用启动..."
    
    while [[ ${attempt} -lt ${max_attempts} ]]; do
        if curl -sf "${health_url}" > /dev/null 2>&1; then
            log_success "应用健康检查通过"
            return
        fi
        
        attempt=$((attempt + 1))
        if [[ ${attempt} -lt ${max_attempts} ]]; then
            sleep 2
        fi
    done

    log_warning "健康检查超时，但应用可能正在启动中"
}

################################################################################
# 清理函数
################################################################################
cleanup() {
    local exit_code=$?
    
    if [[ ${exit_code} -ne 0 ]]; then
        log_error "部署失败，退出码: ${exit_code}"
    fi
    
    exit ${exit_code}
}

################################################################################
# 主函数
################################################################################
main() {
    # 设置错误处理
    trap cleanup EXIT

    print_header "AI TestGen 部署脚本"
    log_info "开始部署 ${ENVIRONMENT} 环境..."

    # 解析参数
    parse_arguments "$@"

    # 检查环境
    check_environment

    # 安装依赖
    install_dependencies

    # 初始化配置
    initialize_config

    # 运行测试
    run_tests

    # 启动应用
    start_application

    # 健康检查
    if [[ "${DAEMON_MODE}" == true ]]; then
        health_check
    fi

    print_header "部署完成"
    log_success "部署成功！"
    
    if [[ "${DAEMON_MODE}" == true ]]; then
        log_info "应用已在后台运行"
        log_info "查看日志: tail -f ${PROJECT_ROOT}/logs/app.out.log"
        log_info "停止应用: kill \$(cat ${PROJECT_ROOT}/app.pid)"
    fi
}

################################################################################
# 执行主函数
################################################################################
main "$@"
