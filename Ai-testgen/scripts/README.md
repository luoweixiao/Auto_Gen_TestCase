# AI TestGen 脚本目录

本目录包含 AI TestGen 项目的自动化脚本，用于部署和成本分析。

## 文件说明

### 1. deploy.sh - 一键部署脚本

用于自动化部署应用的 Bash 脚本，支持多环境部署。

#### 功能特性
- 自动检查依赖环境（Python、pip等）
- 自动安装项目依赖
- 初始化配置文件（.env、.gitignore等）
- 创建必要的目录结构
- 运行单元测试（可选）
- 启动应用服务
- 健康检查
- 支持守护进程模式

#### 使用方法

```bash
# 显示帮助信息
bash scripts/deploy.sh --help

# 生产环境部署
bash scripts/deploy.sh

# 开发环境部署
bash scripts/deploy.sh -e dev

# 开发环境，后台运行，详细输出
bash scripts/deploy.sh -e dev -d -v

# 跳过依赖安装，快速部署
bash scripts/deploy.sh -s

# 预发布环境部署
bash scripts/deploy.sh -e staging
```

#### 命令行选项

| 选项 | 说明 |
|------|------|
| `-h, --help` | 显示帮助信息 |
| `-e, --env ENV` | 指定部署环境 |
| `-s, --skip-deps` | 跳过依赖安装 |
| `-d, --daemon` | 后台运行服务 |
| `-v, --verbose` | 显示详细输出 |

#### 环境变量

| 变量名 | 说明 |
|--------|------|
| `AI_TESTGEN_ENV` | 强制指定环境（覆盖 -e 参数） |
| `PYTHON_CMD` | Python命令路径（默认：python3） |
| `PIP_CMD` | Pip命令路径（默认：pip3） |

#### 生成的文件

脚本会自动创建以下文件（如果不存在）：
- `requirements.txt` - 项目依赖列表
- `.env.{environment}` - 环境配置文件
- `.env` - 默认环境配置
- `.gitignore` - Git忽略文件
- `main.py` - 示例主程序文件

#### 目录结构

脚本会创建以下目录：
- `logs/` - 日志文件目录
- `data/` - 数据存储目录
- `.cache/` - 缓存目录
- `venv/` - 虚拟环境目录

---

### 2. cost_report.py - 月度成本分析脚本

用于生成月度成本报告的 Python 脚本，支持多种报告格式。

#### 功能特性
- 读取成本数据并按月聚合
- 分析各模型的使用情况和成本分布
- 生成成本趋势图表
- 导出多种格式的报告（Text、JSON、CSV、Excel、HTML）
- 支持自定义查询参数
- 详细的类型注解和文档字符串

#### 使用方法

```bash
# 生成当前月份的文本报告
python scripts/cost_report.py

# 生成指定月份的报告
python scripts/cost_report.py --month 2024-01

# 导出JSON格式的报告
python scripts/cost_report.py --format json --output report.json

# 导出Excel格式的报告
python scripts/cost_report.py --format excel --output report.xlsx

# 导出CSV格式的报告
python scripts/cost_report.py --format csv --output report.csv

# 生成带图表的HTML报告
python scripts/cost_report.py --format html --with-charts --output report.html

# 指定数据目录
python scripts/cost_report.py --data-dir ./data/costs

# 显示详细输出
python scripts/cost_report.py -v

# 自定义趋势分析天数
python scripts/cost_report.py --trend-days 60
```

#### 命令行选项

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `--month YYYY-MM` | 指定月份 | 当前月份 |
| `--data-dir PATH` | 成本数据目录 | `./data/costs` |
| `--format FORMAT` | 报告格式 | `text` |
| `--output PATH` | 输出文件路径 | 标准输出 |
| `--with-charts` | HTML报告包含图表 | False |
| `--trend-days N` | 趋势分析天数 | 30 |
| `-v, --verbose` | 显示详细输出 | False |

#### 支持的报告格式

1. **Text** - 纯文本格式，适合终端查看
2. **JSON** - JSON格式，适合程序处理
3. **CSV** - CSV格式，适合Excel导入
4. **Excel** - Excel格式，多工作表，包含详细数据
5. **HTML** - HTML格式，美观的可视化报告（可选包含图表）

#### 数据格式

脚本支持以下数据格式：

**JSON格式示例：**
```json
[
  {
    "timestamp": "2024-01-15T10:30:00",
    "model": "qwen-plus",
    "prompt_tokens": 1000,
    "completion_tokens": 500,
    "total_tokens": 1500,
    "cost": 0.01,
    "request_id": "req-001",
    "user_id": "user-001"
  }
]
```

**CSV格式示例：**
```csv
timestamp,model,prompt_tokens,completion_tokens,total_tokens,cost,request_id,user_id
2024-01-15T10:30:00,qwen-plus,1000,500,1500,0.01,req-001,user-001
```

#### 报告内容

生成的报告包含以下内容：

1. **总体统计**
   - 总成本
   - 总Token数
   - 总请求数
   - 平均每次请求成本
   - 平均每次请求Token数

2. **模型成本明细**
   - 各模型的成本、请求数、Token数
   - 平均成本
   - 成本占比

3. **每日成本趋势**
   - 每日的成本、请求数、平均成本

4. **用户成本明细**（如果有用户ID）
   - 各用户的成本、请求数、Token数
   - 平均成本

5. **成本趋势分析**
   - 分析周期的成本变化
   - 增长率
   - 月度预测成本

#### 依赖项

脚本的核心功能不需要额外依赖，但某些功能需要安装以下包：

```bash
# CSV和Excel格式支持
pip install pandas openpyxl

# HTML图表支持
pip install plotly
```

完整依赖列表请参考项目根目录的 `requirements.txt` 文件。

---

## 最佳实践

### 部署脚本

1. **首次部署**
   ```bash
   bash scripts/deploy.sh -e dev
   ```
   这会创建虚拟环境、安装所有依赖、初始化配置文件。

2. **生产部署**
   ```bash
   bash scripts/deploy.sh -e prod -d
   ```
   使用守护进程模式运行，适合生产环境。

3. **快速更新**
   ```bash
   bash scripts/deploy.sh -s -d
   ```
   跳过依赖安装，快速重启服务。

### 成本分析

1. **定期生成报告**
   ```bash
   # 每月生成一次报告
   python scripts/cost_report.py --month $(date +'%Y-%m') --format excel --output reports/cost_$(date +'%Y%m').xlsx
   ```

2. **自动化报告**
   可以使用 cron 或其他任务调度工具自动生成报告：
   ```bash
   # 每月1号生成上个月的报告
   0 0 1 * * cd /path/to/project && python scripts/cost_report.py --month $(date -d 'last month' +'%Y-%m') --format excel --output reports/cost_$(date -d 'last month' +'%Y%m').xlsx
   ```

3. **监控成本趋势**
   ```bash
   # 生成带图表的HTML报告
   python scripts/cost_report.py --format html --with-charts --output reports/cost_report.html
   ```

---

## 故障排除

### deploy.sh 常见问题

**问题：Python版本过低**
```
错误：Python版本过低，需要Python 3.8或更高版本
```
解决方案：安装Python 3.8或更高版本，或设置 `PYTHON_CMD` 环境变量指向正确的Python路径。

**问题：虚拟环境激活失败**
```
错误：虚拟环境激活失败
```
解决方案：删除 `venv` 目录后重新运行部署脚本。

**问题：依赖安装失败**
```
错误：依赖安装失败
```
解决方案：检查网络连接，或手动运行 `pip install -r requirements.txt`。

### cost_report.py 常见问题

**问题：未找到成本数据**
```
警告：未找到 2024-01 的成本数据
```
解决方案：检查数据目录路径是否正确，确保数据文件存在且格式正确。

**问题：需要安装pandas**
```
ImportError: 需要安装pandas库: pip install pandas
```
解决方案：安装所需的依赖包：
```bash
pip install pandas openpyxl plotly
```

**问题：Excel导出失败**
```
错误：需要安装pandas和openpyxl库
```
解��方案：安装Excel导出所需的依赖：
```bash
pip install pandas openpyxl
```

---

## 贡献指南

如果您想改进这些脚本，请遵循以下原则：

1. 保持代码风格一致（遵循PEP 8）
2. 添加完整的文档字符串和类型注解
3. 确保脚本在多个平台上都能正常运行
4. 添加适当的错误处理
5. 更新此README文档

---

## 许可证

这些脚本是 AI TestGen 项目的一部分，遵循项目的许可证。

---

## 联系方式

如有问题或建议，请联系 AI TestGen Team。
