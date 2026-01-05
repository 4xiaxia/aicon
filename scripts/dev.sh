#!/bin/bash

# AICG平台 - 一键启动完整开发环境
# 包含: Docker基础设施 + 后端API + 前端 + Celery Worker

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# 项目根目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[✓]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[!]${NC} $1"; }
log_error() { echo -e "${RED}[✗]${NC} $1"; }

# 检查依赖
check_dependencies() {
    log_info "检查依赖..."
    
    command -v docker &> /dev/null || { log_error "Docker 未安装"; exit 1; }
    command -v node &> /dev/null || { log_error "Node.js 未安装"; exit 1; }
    command -v python3 &> /dev/null || { log_error "Python 未安装"; exit 1; }
    
    log_success "依赖检查通过"
}

# 创建 .env 文件
setup_env() {
    if [ ! -f "$PROJECT_ROOT/.env" ]; then
        log_info "创建 .env 文件..."
        cp "$PROJECT_ROOT/.env.example" "$PROJECT_ROOT/.env"
        log_warning "已创建 .env 文件，请根据需要修改配置"
    fi
}

# 启动 Docker 基础设施
start_docker() {
    log_info "启动 Docker 基础设施..."
    cd "$PROJECT_ROOT"
    docker-compose up -d
    sleep 3
    log_success "Docker 服务已启动 (PostgreSQL, Redis, MinIO)"
}

# 初始化 MinIO 存储桶
init_minio() {
    log_info "初始化 MinIO 存储桶..."
    docker exec aicg-minio mc alias set local http://localhost:9000 minioadmin minioadmin123 2>/dev/null || true
    docker exec aicg-minio mc mb local/aicg-files --ignore-existing 2>/dev/null || true
    docker exec aicg-minio mc mb local/aicg-avatars --ignore-existing 2>/dev/null || true
    docker exec aicg-minio mc anonymous set public local/aicg-files 2>/dev/null || true
    docker exec aicg-minio mc anonymous set public local/aicg-avatars 2>/dev/null || true
    log_success "MinIO 存储桶已初始化"
}

# 启动后端
start_backend() {
    log_info "启动后端服务..."
    cd "$PROJECT_ROOT/backend"
    
    # 激活虚拟环境并启动
    if [ -d ".venv" ]; then
        source .venv/bin/activate
    fi
    
    # 运行数据库迁移
    alembic upgrade head 2>/dev/null || log_warning "数据库迁移跳过"
    
    # 后台启动 uvicorn
    nohup uvicorn src.main:app --reload --host 0.0.0.0 --port 8000 > /tmp/aicg-backend.log 2>&1 &
    echo $! > /tmp/aicg-backend.pid
    
    sleep 2
    log_success "后端已启动 (http://localhost:8000)"
}

# 启动 Celery Worker
start_celery() {
    log_info "启动 Celery Worker..."
    cd "$PROJECT_ROOT/backend"
    
    if [ -d ".venv" ]; then
        source .venv/bin/activate
    fi
    
    nohup celery -A src.tasks.app worker --loglevel=info > /tmp/aicg-celery.log 2>&1 &
    echo $! > /tmp/aicg-celery.pid
    
    sleep 2
    log_success "Celery Worker 已启动"
}

# 启动前端
start_frontend() {
    log_info "启动前端服务..."
    cd "$PROJECT_ROOT/frontend"
    
    nohup npm run dev > /tmp/aicg-frontend.log 2>&1 &
    echo $! > /tmp/aicg-frontend.pid
    
    sleep 3
    log_success "前端已启动 (http://localhost:3000)"
}

# 显示状态
show_status() {
    echo ""
    echo -e "${CYAN}╔══════════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║${NC}  ${GREEN}🎉 AICG 开发环境启动成功!${NC}                          ${CYAN}║${NC}"
    echo -e "${CYAN}╠══════════════════════════════════════════════════════╣${NC}"
    echo -e "${CYAN}║${NC}  📦 Docker:     PostgreSQL | Redis | MinIO           ${CYAN}║${NC}"
    echo -e "${CYAN}║${NC}  🚀 后端 API:   http://localhost:8000                ${CYAN}║${NC}"
    echo -e "${CYAN}║${NC}  📖 API 文档:   http://localhost:8000/docs           ${CYAN}║${NC}"
    echo -e "${CYAN}║${NC}  🎨 前端:       http://localhost:3000                ${CYAN}║${NC}"
    echo -e "${CYAN}║${NC}  ⚙️  Celery:     后台任务处理器                        ${CYAN}║${NC}"
    echo -e "${CYAN}╠══════════════════════════════════════════════════════╣${NC}"
    echo -e "${CYAN}║${NC}  停止服务: ${YELLOW}./scripts/dev.sh stop${NC}                    ${CYAN}║${NC}"
    echo -e "${CYAN}║${NC}  查看日志: ${YELLOW}tail -f /tmp/aicg-*.log${NC}                  ${CYAN}║${NC}"
    echo -e "${CYAN}╚══════════════════════════════════════════════════════╝${NC}"
    echo ""
}

# 停止所有服务
stop_all() {
    log_info "停止所有服务..."
    
    # 停止进程
    [ -f /tmp/aicg-backend.pid ] && kill $(cat /tmp/aicg-backend.pid) 2>/dev/null && rm /tmp/aicg-backend.pid
    [ -f /tmp/aicg-celery.pid ] && kill $(cat /tmp/aicg-celery.pid) 2>/dev/null && rm /tmp/aicg-celery.pid
    [ -f /tmp/aicg-frontend.pid ] && kill $(cat /tmp/aicg-frontend.pid) 2>/dev/null && rm /tmp/aicg-frontend.pid
    
    # 清理残留进程
    pkill -f "uvicorn src.main:app" 2>/dev/null || true
    pkill -f "celery -A src.tasks.app" 2>/dev/null || true
    pkill -f "vite" 2>/dev/null || true
    
    log_success "应用服务已停止"
    
    read -p "是否也停止 Docker 服务? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        cd "$PROJECT_ROOT"
        docker-compose down
        log_success "Docker 服务已停止"
    fi
}

# 主函数
main() {
    echo ""
    echo -e "${CYAN}🐳 AICG 开发环境启动器${NC}"
    echo "========================"
    
    case "${1:-start}" in
        start)
            check_dependencies
            setup_env
            start_docker
            init_minio
            start_backend
            start_celery
            start_frontend
            show_status
            ;;
        stop)
            stop_all
            ;;
        restart)
            stop_all
            sleep 2
            main start
            ;;
        *)
            echo "用法: $0 {start|stop|restart}"
            exit 1
            ;;
    esac
}

main "$@"
